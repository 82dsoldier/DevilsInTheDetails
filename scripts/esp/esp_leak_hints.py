"""The leak's proof, made plainer (the author, 2026-12-10: "Am I supposed to steal the caravan schedule
and flare? Brannock keeps telling me 'give me something I can hang a man on'").

  - The flare in Kessler's footlocker counts as the footlocker's clue, like the schedule (stage 30):
    DevilsLeakLocker on the footlocker, and DevilsLeak's Locker and Flare for one taken early.
  - Naming Kessler with one clue, Brannock says what he thinks of it and where else to look; with none,
    he says what would do.

Writes out/voice/lines_leak_hints.json (then make_silent_voice.py). Run once, after esp_leak_raiders.py.

    python esp_leak_hints.py in.esp out.esp
"""
import json, struct, sys
from pathlib import Path
from esplib import *
import vmadlib

FLARE = 0x001025AE                              # AmmoFlareGun
NEUTRAL = 0x000D755D
GET_STAGE_DONE, GET_IS_ALIAS_REF = 59, 566
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_leak_hints.json")
LOG_30 = "Kessler's footlocker had a raider's signal flare in it, and a caravan schedule in his handwriting."
HINTS = [  # the one clue Nate has, what Brannock says
    (20, ["So he knows the caravan days. Maybe he listens good. That's one thing. I want two.",
          "Look in his footlocker. See where he goes at night."]),
    (30, ["A flare and a schedule. He'll say somebody stuck 'em in there. That's one thing. I want two.",
          "Ask him why he joined up, and listen. See where he goes at night."]),
    (40, ["A note in a mailbox. He'll say it ain't his. That's one thing. I want two.",
          "Ask him why he joined up, and listen. Look in his footlocker."]),
]
NO_CLUES = "Two things. What he says, what's in his footlocker, where he goes at night. Any two."

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
by_edid = {dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1"): r for r in recs.values()}
z = lambda s: s.encode("cp1252") + b"\0"
u32 = lambda b: struct.unpack("<I", b[:4])[0]
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
ctda = lambda func, p1=0, p2=0: (b"CTDA", struct.pack("<B3xfHHIIIIi", 0, 1.0, func, 0, p1, p2, 0, 0, -1))
leak, locker = by_edid["DevilsLeak"], by_edid["DevilsLockerKessler"]
assert b"VMAD" not in dict(sublist(locker.body())), "already done"
lines, added = [], 0


def response(fid, n, text):
    lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": "brannock"})
    return [(b"TRDA", struct.pack("<II", NEUTRAL, n) + bytes.fromhex("00010000ffffffffffffffff")),
            (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]


# The footlocker.
s = sublist(locker.body())
assert s[0][0] == b"EDID" and any(t == b"CNTO" and u32(v) == FLARE for t, v in s)
s.insert(1, (b"VMAD", vmadlib.build(6, 2, [["DevilsLeakLocker", 0, [prop_obj("Leak", leak.fid), prop_obj("Flare", FLARE)]]], b"")))
locker.set_body(pack_subs(s))
ref, = [r for r in recs.values() if r.type == "REFR" and u32(dict(sublist(r.body()))[b"NAME"]) == locker.fid]

# The quest: the two properties, and stage 30's journal.
s = sublist(leak.body())
v, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
script, = [x for x in scripts if x[0] == "DevilsLeak"]
script[2] += [prop_obj("Locker", ref.fid), prop_obj("Flare", FLARE)]
out, stage, logs = [], None, 0
for t, b in s:
    if t == b"INDX":
        stage = struct.unpack_from("<H", b)[0]
    elif t == b"VMAD":
        b = vmadlib.build(v, fmt, scripts, rest)
    elif t == b"CNAM" and stage == 30:
        b, logs = z(LOG_30), logs + 1
    out.append((t, b))
assert logs == 1
leak.set_body(pack_subs(out))

# Brannock, when Nate names Kessler too soon.
children, = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 10 and u32(n.label) == leak.fid]
for k, g in enumerate(children.kids):
    if isinstance(g, Group) and g.gtype == 7 and any(b"Kessler? Quiet one." in i.body() for i in g.kids):
        dial = children.kids[k - 1]
        break
at, = [i for i, r in enumerate(g.kids) if b"Kessler? Quiet one." in r.body()]
assert at == 1 and b"That'll do." in g.kids[0].body()      # proof first, then these, then no clues
last = g.kids[at]
s = sublist(last.body())
k = [i for i, (t, _) in enumerate(s) if t == b"NAM4"][-1] + 1
assert sum(t == b"TRDA" for t, _ in s) == 2
s[k:k] = response(last.fid, 3, NO_CLUES)
last.set_body(pack_subs(s))
new = []
for stage, texts in HINTS:
    fid = 0x01000000 | nxt
    nxt += 1
    s = [(b"ENAM", bytes(4))]
    for n, text in enumerate(texts, 1):
        s += response(fid, n, text)
    s += [ctda(GET_IS_ALIAS_REF, 0), ctda(GET_STAGE_DONE, leak.fid, stage), (b"NAM0", b"\0"), (b"INAM", struct.pack("<I", 1))]
    body = pack_subs(s)
    hdr = bytearray(leak.raw[:24])
    hdr[0:4] = b"INFO"
    struct.pack_into("<III", hdr, 4, len(body), 0, fid)
    new.append(Rec(bytes(hdr) + body))
    added += 1
g.kids[at:at] = new
dial.set_body(pack_subs([(t, struct.pack("<I", len(g.kids)) if t == b"TIFC" else b) for t, b in sublist(dial.body())]))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else b) for t, b in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": {"brannock": ["MaleRough"]}, "lines": lines}, indent=1))
print(f"footlocker {ref.fid:08X}; {added} INFOs, {len(lines)} lines")
