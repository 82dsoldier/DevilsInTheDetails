"""The cots further apart (the author, 2026-12-08: "Vic and Dunbar went to the beds, but never went
to bed."). esp_leak_bunks.py set them 110 apart, and a cot is 68 wide: 42 between, too tight to get
in from the side. Only Skeeter's, at the end of the row, worked. Now 180 apart (112 between), and
Brannock's moved along to keep its distance.

The cots and footlockers are persistent and a save keeps a persistent reference where it last was
(esp_fresh_refs.py), so they get new form IDs, and the sleep packages that point at them (near Vic's
cot, near Brannock's) are pointed at the new ones.

    python esp_leak_spread.py in.esp out.esp
"""
import math, struct, sys
from esplib import *

SW, NW = (24965.0, -23875.0), (25420.0, -20777.0)   # esp_leak_bunks.py's wall
FLOOR_Z = 327.1
FROM_BACK, SPACING = 500.0, 180.0
BRANNOCK_ALONG = 1300.0
COT_IN, LOCKER_IN = 115.0, 215.0
RECRUITS = ["Kessler", "Vic", "Dunbar", "Skeeter"]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
fid4 = lambda f: struct.pack("<I", f)
refs_of = lambda base: [r for r in recs.values() if r.type == "REFR" and dict(sublist(r.body()))[b"NAME"] == fid4(base)]
owner = lambda r: dict(sublist(r.body())).get(b"XOWN", b"\0\0\0\0")[:4]

L = math.hypot(NW[0] - SW[0], NW[1] - SW[1])
along = ((NW[0] - SW[0]) / L, (NW[1] - SW[1]) / L)
inward = (along[1], -along[0])
at = lambda s_, d: (SW[0] + s_ * along[0] + d * inward[0], SW[1] + s_ * along[1] + d * inward[1])
cot = by_edid["DevilsRecruitCot"]
cots = refs_of(cot.fid)

moves = []                                          # (reference, along, in)
for k, name in enumerate(RECRUITS):
    npc = by_edid[f"DevilsRecruit{name}"]
    s_ = FROM_BACK + SPACING * k
    moves.append(([c for c in cots if owner(c) == fid4(npc.fid)][0], s_, COT_IN))
    moves.append((refs_of(by_edid[f"DevilsLocker{name}"].fid)[0], s_, LOCKER_IN))
moves.append(([c for c in cots if owner(c) == fid4(by_edid["DevilsBrannock"].fid)][0], BRANNOCK_ALONG, COT_IN))
assert len({id(r) for r, *_ in moves}) == 9

remap = {}
for r, s_, d in moves:
    x, y = at(s_, d)
    old = list(struct.unpack("<6f", dict(sublist(r.body()))[b"DATA"]))
    r.set_body(pack_subs([(t, struct.pack("<6f", x, y, FLOOR_Z, *old[3:]) if t == b"DATA" else v)
                          for t, v in sublist(r.body())]))
    new = 0x01000000 | nxt
    nxt += 1
    remap[r.fid] = new
    struct.pack_into("<I", r.raw, 12, new)
    r.__init__(bytes(r.raw))

# Whatever pointed at the old IDs: the sleep packages' locations, and anything else is reported.
for n, *_ in walk(top):
    if not isinstance(n, Rec) or n.fid in remap.values():
        continue
    body, hit = n.body(), False
    for o, nw in remap.items():
        if fid4(o) in body:
            if n.type != "PACK":
                print(f"  note: {n.type} {n.fid:08X} {edid(n)} mentions {o:08X}")
                continue
            body, hit = body.replace(fid4(o), fid4(nw)), True
    if hit:
        n.set_body(body)
        print(f"  {edid(n)} now points at the new cot")

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
for r, s_, d in moves:
    print(f"{edid(recs[struct.unpack('<I', dict(sublist(r.body()))[b'NAME'])[0]])} -> {r.fid:08X} at {s_:.0f} along")
