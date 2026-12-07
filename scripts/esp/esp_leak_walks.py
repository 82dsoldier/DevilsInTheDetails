"""The night walks ("The Leak"; the author, 2026-12-07: "I thought they were supposed to wander at
night. At least a couple of them? That's how you finally determine who the scout is, isn't it?").

  - Kessler, 02:00 for 90 minutes: out of his cot to his dead drop, a mailbox in the alley between
    the jump school and the derelict east of it (DevilsDropMailbox: vanilla's Prewar_Mailbox,
    empty). Once the quest's on, the first time he gets there he leaves a note naming the next
    caravan (DevilsLeakDrop.psc on his base); taking or reading it is stage 40, the third clue
    (DevilsLeakNote.psc, as the schedule, with StageSchedule 40).
  - Skeeter, 23:00 for 90 minutes: out to the north fence, straight up from the station, where a
    Jet dealer waits on the other side, there only while Skeeter is (DevilsJetRun.psc on his base;
    the dealer's reference starts disabled). The red herring: it looks like signalling.
  - Both packages are esp_leak_night.py's evening sandbox, near a reference with a small radius:
    they mill about the spot until the time's up, then go back to bed. Ahead of the sleep.
  - The quest's stage 40 gets its journal entry.

Spots: the alley, between the two buildings' bounds (out/hanscom/buildings.json), x 37286 to
38284; the fence is esp_perimeter.py's, INSET in from the map's north edge (y -16384). Ground from
the heightmap. Run once, after esp_leak_night.py.

    python esp_leak_walks.py in.esp out.esp
"""
import math, re, struct, sys, zlib
from esplib import *
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
MAILBOX, XMARKER, SANDBOX = 0x000222CF, 0x0000003B, 0x00107AEA
FACE, OUTFIT = 0x0024A034, 0x001C269A        # M03b (MaleRough); WastelanderOutfit
DROP_AT = (38150.0, -23000.0, -math.pi / 2)  # by the derelict's west wall, its front to the alley
FENCE_Y = -16384.0 - 128.0
FENCE_X = 27700.0
SKEETER_AT = (FENCE_X, FENCE_Y - 180.0)
DEALER_AT = (FENCE_X + 40.0, FENCE_Y + 200.0, math.pi)  # outside, facing in
NOTE_TEXT = ("Next one in 4 days. Hanscom Dr.\n"
             "3 brahmin, 2 guards, one with a shotgun.\n"
             "Gate by noon, like always.\n\n"
             "Same place for the next one.\n"
             "-- T.")
LOG_40 = ("Tom Kessler slipped out at night to a mailbox in the alley past the jump school. He left a "
          "note in it naming the next caravan.")

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsDropMailbox" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
vmad = lambda script, props: vmadlib.build(6, 2, [[script, 0, props]], b"")


def master(fid, typ):
    d = open("C:/Steam/steamapps/common/Fallout 4/Data/Fallout4.esm", "rb").read()
    for m in re.finditer(re.escape(typ.encode()), d):
        p = m.start()
        if struct.unpack_from("<I", d, p + 12)[0] == fid:
            sz, fl = struct.unpack_from("<II", d, p + 4)
            b = d[p + 24:p + 24 + sz]
            return zlib.decompress(b[4:]) if fl & 0x40000 else b
    raise KeyError(f"{typ} {fid:08X}")


def new_fid():
    global nxt
    f = 0x01000000 | nxt
    nxt += 1
    return f


def new_rec(typ, fid, subs_, flags=0):
    global added
    body = pack_subs(subs_)
    hdr = bytearray(recs[TEMPLATE].raw[:24])
    hdr[0:4] = typ.encode()
    struct.pack_into("<III", hdr, 4, len(body), flags, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def group(label):
    return [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label][0]


def with_vmad(s, v):
    """VMAD goes right after EDID."""
    s = [(t, x) for t, x in s if t != b"VMAD"]
    return s[:1] + [(b"VMAD", v)] + s[1:]


hs = load_heights(top, HANSCOM)
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and u32(n.label) == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and u32(k.label) == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]


def place(base, x, y, rz=0.0, flags=0x400):
    r = new_rec("REFR", new_fid(), [(b"NAME", fid4(base)),
                                    (b"DATA", struct.pack("<6f", x, y, height_at(hs, x, y), 0, 0, rz))], flags)
    g8.kids.append(r)
    return r


leak = by_edid["DevilsLeak"]
kessler, skeeter = by_edid["DevilsRecruitKessler"], by_edid["DevilsRecruitSkeeter"]
sleep = by_edid["DevilsRecruitSleep"]

# The drop: an empty mailbox, and the note Kessler leaves in it.
s = [(t, v) for t, v in sublist(master(MAILBOX, "CONT")) if t not in (b"VMAD", b"COCT", b"CNTO")]
s = [(b"EDID", z("DevilsDropMailbox")) if t == b"EDID" else (b"FULL", z("Mailbox")) if t == b"FULL" else (t, v)
     for t, v in s]
box = new_rec("CONT", new_fid(), s)
group(b"CONT").kids.append(box)
box_ref = place(box.fid, *DROP_AT)

sched = by_edid["DevilsLeakSchedule"]
s = []
for t, v in sublist(sched.body()):
    if t == b"EDID":
        v = z("DevilsLeakDropNote")
    elif t == b"VMAD":
        v = vmad("DevilsLeakNote", [prop_obj("Leak", leak.fid), prop_int("StageSchedule", 40)])
    elif t == b"FULL":
        v = z("Folded Note")
    elif t == b"DESC":
        v = z(NOTE_TEXT)
    s.append((t, v))
note = new_rec("BOOK", new_fid(), s)
group(b"BOOK").kids.append(note)

# The fence: where Skeeter waits, and the dealer outside.
spot = place(XMARKER, *SKEETER_AT)
s = []
for t, v in sublist(skeeter.body()):
    if t == b"EDID":
        v = z("DevilsJetDealer")
    elif t == b"FULL":
        v = z("Jet Dealer")
    elif t in (b"TPLT",):
        v = fid4(FACE)
    elif t == b"TPTA":
        v = fid4(FACE) + v[4:]
    elif t == b"DOFT":
        v = fid4(OUTFIT)
    elif t == b"PKID" and u32(v) != 0x00003641:          # only the stay-put
        continue
    s.append((t, v))
dealer = new_rec("NPC_", new_fid(), s)
group(b"NPC_").kids.append(dealer)
dealer_ref = new_rec("ACHR", new_fid(), [(b"NAME", fid4(dealer.fid)),
                                         (b"DATA", struct.pack("<6f", DEALER_AT[0], DEALER_AT[1],
                                                               height_at(hs, *DEALER_AT[:2]), 0, 0, DEALER_AT[2]))],
                     flags=0x400 | 0x800)                 # persistent, initially disabled
g8.kids.append(dealer_ref)


# The packages.
def package(name, hour, minutes, near, radius):
    out = []
    for t, v in sublist(master(SANDBOX, "PACK")):
        if t == b"EDID":
            v = z(name)
        elif t == b"PSDT":
            v = bytearray(v)
            v[0], v[3] = 0, hour                    # month byte 0: with FF it never runs (tested)
            struct.pack_into("<i", v, 8, minutes)
            v = bytes(v)
        elif t == b"PLDT" and u32(v) == 3:
            v = struct.pack("<IIiI", 0, near, radius, 0)
        out.append((t, v))
    r = new_rec("PACK", new_fid(), out)
    group(b"PACK").kids.append(r)
    return r


drop = package("DevilsKesslerDrop", 2, 90, box_ref.fid, 150)
fence = package("DevilsSkeeterFence", 23, 90, spot.fid, 120)


def first(npc, pack, script):
    s = with_vmad(sublist(npc.body()), script)
    k = [i for i, (t, v) in enumerate(s) if t == b"PKID" and u32(v) == sleep.fid][0]
    s.insert(k, (b"PKID", fid4(pack.fid)))
    npc.set_body(pack_subs(s))


first(kessler, drop, vmad("DevilsLeakDrop", [prop_obj("DropPackage", drop.fid), prop_obj("Mailbox", box_ref.fid),
                                             prop_obj("DropNote", note.fid), prop_obj("Leak", leak.fid)]))
first(skeeter, fence, vmad("DevilsJetRun", [prop_obj("FencePackage", fence.fid), prop_obj("Dealer", dealer_ref.fid)]))

# Stage 40's journal entry.
s = sublist(leak.body())
k = [i for i, (t, v) in enumerate(s) if t == b"INDX" and struct.unpack("<H", v[:2])[0] == 40][0]
assert s[k + 2][0] == b"NAM2" and s[k + 3][0] != b"CNAM"
s[k + 2] = (b"NAM2", z("The drop"))
s.insert(k + 3, (b"CNAM", z(LOG_40)))
leak.set_body(pack_subs(s))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
for r, what in [(box_ref, "mailbox"), (spot, "Skeeter's spot"), (dealer_ref, "dealer")]:
    print(f"{what} {r.fid:08X} at", ", ".join(f"{c:.0f}" for c in struct.unpack("<6f", dict(sublist(r.body()))[b"DATA"])[:3]))
print(f"note {note.fid:08X}, packages {drop.fid:08X} {fence.fid:08X}, dealer {dealer.fid:08X}")
