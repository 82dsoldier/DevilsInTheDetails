"""The recruiting drive, part one (the author, 2026-12-10): Brannock asks for bodies, "Recruit" on ordinary
people, and one recruit's trip to Hanscom. DevilsDrive.psc has the rules and the trip.

  - Quest DevilsDrive (priority 62, over the leak's 61, so he gets to ask): stages 5 (declined), 10 (asked),
    20 (the first one's on the way), 30 (he's in the line). Brannock asks once the leak's been asked about,
    and not while Kessler's fate is open; declined, he asks again once the leak's over.
  - Perk DevilsDrivePerk: a second activate button, "Recruit", as vanilla's HC_FillWaterBottlePerk. Its
    conditions: a settler who can be moved, or a Goodneighbor drifter; alive; none of the unique people who'd
    pass that. The script checks the rest and says why not.
  - Aliases 1 to 5 (Leaving: a package to the Commonwealth side of the road in) and 6 to 10 (InLine: a
    package to a spot each, behind the four in Brannock's line). All five now, so saves have them.
  - The gate marker is on the road just inside, at the south edge of the navmesh the line's on: the row of
    cells with the gate itself isn't joined to it.

Writes out/voice/lines_drive.json (then make_silent_voice.py) and adds the quest to the SEQ file. Run once,
after esp_leak_hints.py; then esp_group_order.py (PERK is a new group).

    python esp_drive.py in.esp out.esp
"""
import json, math, struct, sys
from pathlib import Path
from esplib import *
from esmscan import records
from landh import load_heights, height_at
from navpieces import Nav, HANSCOM
import vmadlib

XMARKER_HEADING = 0x00000034
STAY = 0x00003641                               # DefaultStayAtEditorLocation
WORKSHOP_PARENT = 0x0002058E
ALLOW_MOVE, TROUBLE = 0x00128190, 0x0003E0C7     # WorkshopAllowMove, WorkshopRE01NPCs
SETTLERS, DRIFTERS = 0x000337F3, 0x00023325      # WorkshopNPCFaction, GoodneighborGenericNPCFaction
BUSY = [0x0003E0C8, 0x00058610, 0x001ABC41]      # CaptiveFaction, BoundCaptiveFaction, MinRadiantDialogueWorried
PRESTONS = [0x19FD8, 0x19FD9, 0x19FDA, 0x19FDB, 0x19FDC]   # Mama Murphy, Preston, Sturges, Jun, Marcy
NEUTRAL, IRRITATED, AMUSED = 0x000D755D, 0x000C8670, 0x000FA84D
GET_DEAD, GET_STAGE_DONE, GET_IN_FACTION, GET_IS_ID, GET_GLOBAL, HAS_KEYWORD, GET_IS_ALIAS_REF = 46, 59, 71, 72, 74, 560, 566
REQUIRES_ACTIVATION, PRIORITY, N = 0x0008, 62, 5
FIRST, SPACING = 260.0 + 4 * 120.0, 120.0        # behind the four (esp_leak.py)
GATE_AT = (16950.0, -40600.0)
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_drive.json")
SEQ = Path("C:/source/repos/BraggMap/out/voice/mod/SEQ/DevilsInTheDetails.seq")
P, B = "player", "brannock"
VOICES = {B: ["MaleRough"], P: ["PlayerVoiceMale01", "PlayerVoiceFemale01"]}
STAGES = [(5, "Declined", None),
          (10, "Asked", "SSG Brannock needs bodies for his line. Ordinary people: settlers from my settlements, or "
                        "drifters from Goodneighbor."),
          (20, "On the way", "I found Brannock a recruit. It's about a day's walk to Hanscom."),
          (30, "In the line", "My recruit made it to Hanscom and got in Brannock's line.")]
OBJECTIVES = [(10, "Find Brannock a recruit"), (20, "Wait for your recruit to reach Hanscom")]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
by_edid = {dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1"): r for r in recs.values()}
assert "DevilsDrive" not in by_edid, "already done"
added, lines = 0, []
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]
ws = vmadlib.pws
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
prop_arr = lambda name, fids: [name, 11, 1, vmadlib.obj_array(fids)]
leak, brannock, rank = by_edid["DevilsLeak"], by_edid["DevilsBrannock"], by_edid["DevilsNateRank"]


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def new_fid():
    global nxt
    f = 0x01000000 | nxt
    nxt += 1
    return f


def new_rec(typ, fid, subs_, flags=0):
    global added
    body = pack_subs(subs_)
    hdr = bytearray(leak.raw[:24])
    hdr[0:4] = typ.encode()
    struct.pack_into("<III", hdr, 4, len(body), flags, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def new_group(label, gtype):
    global added
    hdr = bytearray(24)
    hdr[0:4] = b"GRUP"
    hdr[8:12] = label if isinstance(label, bytes) else fid4(label)
    struct.pack_into("<i", hdr, 12, gtype)
    added += 1
    return Group(bytes(hdr), [])


def group(label):
    for n in top:
        if isinstance(n, Group) and n.gtype == 0 and n.label == label:
            return n
    top.append(new_group(label, 0))
    return top[-1]


quest_fid, perk_fid = new_fid(), new_fid()

# --- The markers ------------------------------------------------------------------------------------
hs, nav = load_heights(top, HANSCOM), Nav(top)
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and u32(n.label) == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and u32(k.label) == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
bref = [r for r in g8.kids if r.type == "ACHR" and u32(dict(sublist(r.body()))[b"NAME"]) == brannock.fid][0]
bx, by, _, _, _, brz = struct.unpack("<6f", dict(sublist(bref.body()))[b"DATA"])
main = nav.at(bx, by)[0][0]


def marker(x, y, rz):
    assert main in [p[0] for p in nav.at(x, y)], f"{x:.0f}, {y:.0f} isn't on Brannock's navmesh"
    r = new_rec("REFR", new_fid(), [(b"NAME", fid4(XMARKER_HEADING)),
                                    (b"DATA", struct.pack("<6f", x, y, height_at(hs, x, y) + 10, 0, 0, rz))], 0x400)
    g8.kids.append(r)
    return r


gate = marker(*GATE_AT, 0.0)
back = (brz + math.pi) % (2 * math.pi)           # facing Brannock
spots = [marker(bx + (FIRST + SPACING * k) * math.sin(brz), by + (FIRST + SPACING * k) * math.cos(brz), back)
         for k in range(N)]
road_in, = [r for r in recs.values() if r.type == "REFR"
            and u32(dict(sublist(r.body()))[b"NAME"]) == by_edid["DevilsRoadBarricade"].fid and r.flags & 0x400]

# --- The packages -----------------------------------------------------------------------------------
stay = sublist(next(b for f, _, b in records("PACK") if f == STAY))


def package(name, ref, radius):
    s = [(t, z(name) if t == b"EDID" else struct.pack("<IIiI", 0, ref, radius, 0) if t == b"PLDT" else v) for t, v in stay]
    r = new_rec("PACK", new_fid(), s)
    group(b"PACK").kids.append(r)
    return r


leave = package("DevilsDriveLeave", road_in.fid, 500)
line = [package(f"DevilsDriveLine{k + 1}", m.fid, 40) for k, m in enumerate(spots)]

# --- The message and the perk -----------------------------------------------------------------------
confirm = new_rec("MESG", new_fid(), [
    (b"EDID", z("DevilsDriveConfirm")),
    (b"DESC", z("This settler will leave the settlement for good and join the Devils at Hanscom.")),
    (b"INAM", fid4(0)), (b"DNAM", fid4(1)), (b"ITXT", z("Send them")), (b"ITXT", z("Not now"))])
group(b"MESG").kids.append(confirm)


def lookalikes():
    """Unique people who'd pass the button's conditions: settlers who can be moved, and drifters."""
    out = list(PRESTONS)
    for f, _, b in records("NPC_"):
        s = sublist(b)
        d = dict(s)
        facs = {u32(v) for t, v in s if t == b"SNAM"}
        if u32(d[b"ACBS"]) & 0x20 and f not in out and (DRIFTERS in facs or SETTLERS in facs and b"bAllowMove" in d.get(b"VMAD", b"")):
            out.append(f)
    return out


blocked = lookalikes()
script = ws("DevilsDrivePerk")
props = vmadlib.build(6, 2, [["DevilsDrivePerk", 0, [prop_obj("Drive", quest_fid)]]], b"")[6:]
vm = struct.pack("<hhHB", 6, 2, 0, 3) + props + struct.pack("<HHHB", 1, 0, 0, 1) + script + ws("Fragment_Entry_00")
perk = new_rec("PERK", perk_fid, [
    (b"EDID", z("DevilsDrivePerk")), (b"VMAD", vm), (b"DESC", b"\0"), (b"DATA", bytes([0, 0, 1, 0, 1])),
    (b"PRKE", bytes([2, 0, 0])), (b"DATA", bytes([0x0E, 9, 2])), (b"PRKC", b"\x01"),
    ctda(HAS_KEYWORD, ALLOW_MOVE, op=0x01), ctda(GET_IN_FACTION, DRIFTERS),       # op 01: or the next
    ctda(GET_IN_FACTION, SETTLERS, op=0x01), ctda(GET_IN_FACTION, DRIFTERS),
    ctda(GET_DEAD, value=0.0)] + [ctda(GET_IS_ID, f, 0.0) for f in blocked] + [
    (b"EPFT", b"\x04"), (b"EPFB", bytes(2)), (b"EPF2", z("Recruit")), (b"EPF3", bytes(2)), (b"PRKF", b"")])
group(b"PERK").kids.append(perk)

# --- Brannock ---------------------------------------------------------------------------------------
children = new_group(quest_fid, 10)


def info(responses, emotion, voice, conds=(), prompt=None, scene=None, script=None, flags=0):
    fid = new_fid()
    s = [(b"VMAD", script)] if script else []
    s.append((b"ENAM", struct.pack("<HH", flags, 0)))
    for n, text in enumerate(responses, 1):
        s += [(b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff")),
              (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    if prompt:
        s.append((b"RNAM", z(prompt)))
    s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s)


def topic(infos, snam=b"SCEN", data="00021000"):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest_fid)),
                                 (b"DATA", bytes.fromhex(data)), (b"SNAM", snam), (b"TIFC", fid4(len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    children.kids += [dial, g]
    return fid


def stage(n, objective=-1):
    return vmadlib.build(6, 2, [["DevilsTopicStage", 0, [
        prop_obj("MyQuest", quest_fid), prop_int("StageToSet", n), prop_int("XP", 0),
        prop_int("ObjectiveToShow", objective)]]], b"")


player = lambda text: topic([info([text], NEUTRAL, P, prompt=text)])
him = [ctda(GET_IS_ALIAS_REF, 0)]
ask = new_fid()
says = lambda texts, emotion, **k: topic([info(texts, emotion, B, him, **k)])
choices = {
    "P": (player("I'll find you somebody."),
          says(["Good. Settlers. Drifters. Anybody nobody's gonna come looking for.",
                "Tell 'em chow, boots and a rack. Don't tell 'em about me."], AMUSED, script=stage(10, 10))),
    "N": (player("Not my problem."), says(["Then the line stays short. So does the guard on that gate."], IRRITATED,
                                          script=stage(5))),
    "Ne": (player("What's in it for them?"),
           says(["Chow. Boots. Somebody to yell at 'em. It's more than they got now."], NEUTRAL, scene=ask)),
    "Q": (player("Where do I look?"),
          says(["Those settlements of yours are full of 'em. Goodneighbor, if you can stand the smell.",
                "Stay out of Diamond City. They count their people."], NEUTRAL, scene=ask)),
}
t = lambda k, i: fid4(choices[k][i])
children.kids.append(new_rec("SCEN", ask, [
    (b"EDID", z("DevilsDriveAsk")), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
    (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(0)), (b"LNAM", fid4(0)),
    (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(0)),
    (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
    (b"PTOP", t("P", 0)), (b"NTOP", t("N", 0)), (b"NETO", t("Ne", 0)), (b"QTOP", t("Q", 0)),
    (b"NPOT", t("P", 1)), (b"NNGT", t("N", 1)), (b"NNUT", t("Ne", 1)), (b"NQUT", t("Q", 1)),
    (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest_fid)), (b"INAM", fid4(1)),
    (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]))
is_b = ctda(GET_IS_ID, brannock.fid)
signed = ctda(GET_GLOBAL, rank.fid, 1.0, op=0x60)
done = lambda q, n, v=1.0, op=0x00: ctda(GET_STAGE_DONE, q, v, n, op)
over = [done(leak.fid, 60, op=0x01), done(leak.fid, 90)]
topic([
    info(["Hold up. Look at that line.", "That's not a line, that's a bus stop. I need bodies. Go find me some."],
         IRRITATED, B,
         [is_b, signed, done(quest_fid, 5, 0.0), done(quest_fid, 10, 0.0),
          done(leak.fid, 5, op=0x01), done(leak.fid, 10),                          # the leak's been asked about
          done(leak.fid, 50, 0.0, op=0x01)] + over,                                # and Kessler's not waiting
         scene=ask, flags=REQUIRES_ACTIVATION),
    info(["Line's still short. You gonna help me or not?"], NEUTRAL, B,
         [is_b, done(quest_fid, 5), done(quest_fid, 10, 0.0), done(leak.fid, 10, 0.0, op=0x01)] + over,
         scene=ask, flags=REQUIRES_ACTIVATION),
], snam=b"GREE", data="00077400")

# --- The quest --------------------------------------------------------------------------------------
alias_arr = lambda name, ids: [name, 11, 1, struct.pack("<I", len(ids)) + b"".join(struct.pack("<HhI", 0, a, quest_fid) for a in ids)]
dnam = bytearray(dict(sublist(leak.body()))[b"DNAM"])
dnam[2] = PRIORITY
s = [(b"EDID", z("DevilsDrive")),
     (b"VMAD", vmadlib.build(6, 2, [["DevilsDrive", 0, [
         prop_obj("RecruitPerk", perk_fid), prop_obj("ConfirmSettler", confirm.fid),
         prop_obj("WorkshopParent", WORKSHOP_PARENT), prop_obj("WorkshopAllowMove", ALLOW_MOVE),
         prop_obj("WorkshopTrouble", TROUBLE), prop_obj("WorkshopNPCFaction", SETTLERS),
         prop_obj("GoodneighborFaction", DRIFTERS), prop_arr("BusyFactions", BUSY),
         alias_arr("Leaving", range(1, N + 1)), alias_arr("InLine", range(N + 1, 2 * N + 1)),
         prop_arr("Spots", [m.fid for m in spots]), prop_obj("GateMarker", gate.fid)]]], b"")),
     (b"FULL", z("Warm Bodies")), (b"DNAM", bytes(dnam)), (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b"")]
for n, note, log in STAGES:
    s += [(b"INDX", struct.pack("<HBB", n, 0, 0)), (b"QSDT", b"\0"), (b"NAM2", z(note))]
    if log:
        s.append((b"CNAM", z(log)))
for n, text in OBJECTIVES:
    s += [(b"QOBJ", struct.pack("<H", n)), (b"FNAM", fid4(0)), (b"NNAM", z(text))]
s += [(b"ANAM", fid4(2 * N + 1)), (b"ALST", fid4(0)), (b"ALID", z("Brannock")), (b"FNAM", fid4(0x200)),
      (b"ALUA", fid4(brannock.fid)), (b"VTCK", fid4(0)), (b"ALED", b"")]
for k in range(2 * N):
    name, pack = (f"Leaving{k + 1}", leave) if k < N else (f"InLine{k - N + 1}", line[k - N])
    s += [(b"ALST", fid4(k + 1)), (b"ALID", z(name)), (b"FNAM", fid4(2)),            # optional: the script fills it
          (b"ALPC", fid4(pack.fid)), (b"VTCK", fid4(0)), (b"ALED", b"")]
group(b"QUST").kids += [new_rec("QUST", quest_fid, s), children]

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": VOICES, "lines": lines}, indent=1))
seq = SEQ.read_bytes()
if fid4(quest_fid) not in [seq[i:i + 4] for i in range(0, len(seq), 4)]:
    SEQ.write_bytes(seq + fid4(quest_fid))
print(f"DevilsDrive {quest_fid:08X}, perk {perk_fid:08X} ({len(blocked)} unique people kept off it), road in {road_in.fid:08X}, "
      f"gate marker {gate.fid:08X}; {len(lines)} lines, {added} records and groups")
