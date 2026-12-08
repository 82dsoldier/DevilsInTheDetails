"""Skeeter's Jet run, findable (the author, 2026-12-08: "Skeeter's dealer shows up now, but there's no
way to find out what he is. He's too far away from the fence to see his label or talk to him and
Skeeter still has the same responses as before.").

  - A gap in the north fence where they meet: one panel out (the one Skeeter's cut), posts left.
    The dealer stands just outside it, Skeeter just inside. Both persistent, so fresh form IDs (a
    save keeps a persistent reference where it was); Skeeter's package and script follow.
  - The dealer talks (a greeting, on activation): what he is. Once the quest's on, that, or seeing
    the two of them at the gap (DevilsJetRun.psc), is stage 35: "Skeeter's fence".
  - After 35, Skeeter's greeting the first time is a confession (stage 36), then his usual talk.
  - After 36, Brannock, if Nate names Skeeter, already knows about the Jet.
None of it is proof: the red herring, cleared. Writes out/voice/lines_leak_jet.json (then
make_silent_voice.py).

    python esp_leak_jet.py in.esp out.esp
"""
import json, struct, sys
from pathlib import Path
from esplib import *
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
OLD_PANEL = 0x0101233F                  # the fence panel from 27738 to 27479 along y -16512
FENCE_Y, GAP_X = -16512.0, 27608.0
DEALER_OUT, SKEETER_IN = 70.0, 90.0
NEUTRAL, IRRITATED, AMUSED = 0x000D755D, 0x000C8670, 0x000FA84D
GET_IS_ID, GET_STAGE_DONE = 72, 59
REQUIRES_ACTIVATION = 0x0008
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_leak_jet.json")
VOICES = {"skeeter": ["MaleBoston"], "dealer": ["MaleRough"], "brannock": ["MaleRough"]}
LOG = {35: "Skeeter slips out to the north fence at night, to a gap in it. A man waits on the other side: "
           "he sells Jet.",
       36: "Skeeter admits it: he buys Jet through the fence. That's all it is, he says."}

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert OLD_PANEL in recs, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
vmad = lambda script, props: vmadlib.build(6, 2, [[script, 0, props]], b"")


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


def new_fid():
    global nxt
    f = 0x01000000 | nxt
    nxt += 1
    return f


def renumber(r):
    new = new_fid()
    struct.pack_into("<I", r.raw, 12, new)
    return new


def move(r, x, y, z_, rz):
    d = list(struct.unpack("<6f", dict(sublist(r.body()))[b"DATA"]))
    r.set_body(pack_subs([(t, struct.pack("<6f", x, y, z_, d[3], d[4], rz) if t == b"DATA" else v)
                          for t, v in sublist(r.body())]))


leak = by_edid["DevilsLeak"]
skeeter, dealer = by_edid["DevilsRecruitSkeeter"], by_edid["DevilsJetDealer"]
fence_pack = by_edid["DevilsSkeeterFence"]
hs = load_heights(top, HANSCOM)

# The gap: the panel out.
for n, sib, idx, parents in walk(top):
    if isinstance(n, Rec) and n.fid == OLD_PANEL:
        parents[-1].kids.remove(n)
        added -= 1
        break

# The dealer and Skeeter's spot, at the gap, renumbered.
spot = recs[u32(dict(sublist(fence_pack.body()))[b"PLDT"][4:8])]
dealer_ref = [r for r in recs.values() if r.type == "ACHR" and u32(dict(sublist(r.body()))[b"NAME"]) == dealer.fid][0]
old_spot, old_dealer = spot.fid, dealer_ref.fid
move(spot, GAP_X, FENCE_Y - SKEETER_IN, height_at(hs, GAP_X, FENCE_Y - SKEETER_IN), 0.0)
move(dealer_ref, GAP_X, FENCE_Y + DEALER_OUT, height_at(hs, GAP_X, FENCE_Y + DEALER_OUT), 3.14159)  # facing in
new_spot, new_dealer = renumber(spot), renumber(dealer_ref)

s = sublist(fence_pack.body())
s = [(t, struct.pack("<IIiI", 0, new_spot, 60, 0) if t == b"PLDT" else v) for t, v in s]
fence_pack.set_body(pack_subs(s))

# Skeeter's script: the new dealer, and the quest to set stage 35.
s = sublist(skeeter.body())
vver, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
for sc in scripts:
    if sc[0] == "DevilsJetRun":
        sc[2] = [prop_obj("FencePackage", fence_pack.fid), prop_obj("Dealer", new_dealer),
                 prop_obj("Leak", leak.fid)]
skeeter.set_body(pack_subs([(t, vmadlib.build(vver, fmt, scripts, rest) if t == b"VMAD" else v) for t, v in s]))

# --- Dialogue ------------------------------------------------------------------------------------
lines = []
children = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 10 and u32(n.label) == leak.fid][0]


def info(responses, emotion, voice, conds=(), scene=None, script=None, flags=0):
    global added
    fid = new_fid()
    s = [(b"VMAD", script)] if script else []
    s.append((b"ENAM", struct.pack("<HH", flags, 0)))
    for n, text in enumerate(responses, 1):
        s += [trda(emotion, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s.append((b"INAM", fid4(1)))
    body = pack_subs(s)
    hdr = bytearray(leak.raw[:24])
    hdr[0:4] = b"INFO"
    struct.pack_into("<III", hdr, 4, len(body), 0, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def stage(n):
    return vmad("DevilsTopicStage", [prop_obj("MyQuest", leak.fid), prop_int("StageToSet", n), prop_int("XP", 0)])


def topic_holding(pred):
    """The DIAL and its info group, for the topic one of whose INFOs matches pred."""
    kids = children.kids
    for k, g in enumerate(kids):
        if isinstance(g, Group) and g.gtype == 7 and any(isinstance(i, Rec) and pred(i) for i in g.kids):
            return kids[k - 1], g
    raise KeyError("no such topic")


def add_before(pred, new):
    dial, g = topic_holding(pred)
    k = [i for i, r in enumerate(g.kids) if isinstance(r, Rec) and pred(r)][0]
    g.kids.insert(k, new)
    s = sublist(dial.body())
    dial.set_body(pack_subs([(t, struct.pack("<I", u32(v) + 1) if t == b"TIFC" else v) for t, v in s]))


says = lambda text: lambda r: text.encode("cp1252") in r.body()
done = lambda n, v=1.0: ctda(GET_STAGE_DONE, leak.fid, v, n)
started = done(10)

# The dealer's greeting: the stage once the quest's on, the same words otherwise.
DEALER = ["You ain't Skeeter.",
          "Jet. Ten caps a hit, and you never saw me. Your buddy in there's my best customer."]
skeeter_hello = "Oh hey. Hey. You're... yeah. Hey."
is_dealer = ctda(GET_IS_ID, dealer.fid, 1.0)
add_before(says(skeeter_hello), info(DEALER, IRRITATED, "dealer", [is_dealer, started, done(35, 0.0)],
                                     script=stage(35), flags=REQUIRES_ACTIVATION))
add_before(says(skeeter_hello), info(DEALER, IRRITATED, "dealer", [is_dealer], flags=REQUIRES_ACTIVATION))

# Skeeter's confession, once.
talk = by_edid["DevilsLeakTalkSkeeter"]
add_before(says(skeeter_hello),
           info(["Oh. Oh no. You saw, right? At the fence. You saw.",
                 "It's Jet, okay? Just Jet. Guy comes up the road, I give him caps, he gives me Jet. That's all "
                 "it is, I swear.",
                 "Don't tell Sarge. He'll take my Jet. He'll take my wall."], AMUSED, "skeeter",
                [ctda(GET_IS_ID, skeeter.fid, 1.0), done(35), done(36, 0.0)], scene=talk.fid,
                script=stage(36), flags=REQUIRES_ACTIVATION))

# Brannock, when Nate names Skeeter after that.
skeeter_named = "Skeeter couldn't keep a schedule"
add_before(says(skeeter_named),
           info(["Skeeter buys Jet through the fence. I know. Half the line knows. Doesn't make him a spy.",
                 "Bring me something I can hang a man on."], IRRITATED, "brannock",
                [ctda(GET_IS_ID, by_edid["DevilsBrannock"].fid, 1.0), done(36)]))

# The stages, between 30 and 40.
s = sublist(leak.body())
k = [i for i, (t, v) in enumerate(s) if t == b"INDX" and struct.unpack("<H", v[:2])[0] == 40][0]
s[k:k] = [(b"INDX", struct.pack("<HBB", 35, 0, 0)), (b"QSDT", b"\0"), (b"NAM2", z("Skeeter's fence")),
          (b"CNAM", z(LOG[35])),
          (b"INDX", struct.pack("<HBB", 36, 0, 0)), (b"QSDT", b"\0"), (b"NAM2", z("Skeeter's Jet")),
          (b"CNAM", z(LOG[36]))]
leak.set_body(pack_subs(s))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": VOICES, "lines": lines}, indent=1))
print(f"gap at {GAP_X:.0f}; spot {old_spot:08X} -> {new_spot:08X}, dealer {old_dealer:08X} -> {new_dealer:08X}; "
      f"{len(lines)} lines")
