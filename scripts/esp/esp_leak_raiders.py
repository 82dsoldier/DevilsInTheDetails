"""The ambush's raiders start in the open (the author, 2026-12-10: "The raiders got stuck behind a
building and I had to go out and kill them."). esp_leak_turn.py started them behind the building
south-west of the caravan, out of sight of everyone, and in combat with nobody in sight they never
came round it. The breach's raiders start in view of Nate and come.

The five markers (DevilsLeak's RaiderMarkers) move to the gate road south of the caravan, with a clear
line to it and to at least three of the four Devils. They're persistent and a save keeps those where they
were, so they get fresh form IDs. DevilsLeak.psc also puts a raider nobody's seen for a while back on
his marker. Run once, after esp_leak_turn.py.

    python esp_leak_raiders.py in.esp out.esp
"""
import math, struct, sys
from esplib import *
from landh import load_heights, height_at
from navpieces import Nav, HANSCOM
import vmadlib

CENTRE = (17100.0, -36850.0)
SPOTS = [(16800, -39950), (17000, -40080), (17200, -39950), (17400, -40080), (17600, -39950)]
EYE = 100.0

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
by_edid = {dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1"): r for r in recs.values()}
u32 = lambda b: struct.unpack("<I", b[:4])[0]
pos = lambda r: struct.unpack_from("<3f", dict(sublist(r.body()))[b"DATA"])
leak = by_edid["DevilsLeak"]
body = sublist(leak.body())
v, fmt, scripts, rest = vmadlib.parse(dict(body)[b"VMAD"])
prop = [p for s in scripts if s[0] == "DevilsLeak" for p in s[2] if p[0] == "RaiderMarkers"][0]
old = [struct.unpack_from("<I", prop[3], 4 + 8 * i + 4)[0] for i in range(u32(prop[3]))]
assert len(old) == len(SPOTS) and pos(recs[old[0]])[0] < 15000, "already done"

hs = load_heights(top, HANSCOM)
nav = Nav(top)
brannock = [r for r in recs.values() if r.type == "ACHR"
            and u32(dict(sublist(r.body()))[b"NAME"]) == by_edid["DevilsBrannock"].fid][0]
main = nav.at(*pos(brannock)[:2])[0][0]
# The main piece's triangles round the fight: off them is a building (or a sliver).
tris = []
for (f, t), c in nav.comp.items():
    verts, ts, _ = nav.meshes[f]
    p = [verts[k][:2] for k in ts[t][0]]
    if c == main and max(q[0] for q in p) > 16000 and min(q[0] for q in p) < 18500 \
            and max(q[1] for q in p) > -41000 and min(q[1] for q in p) < -36000:
        tris.append(p)


def on_main(x, y):
    for a, b, c in tris:
        s = [(x - q[0]) * (p[1] - q[1]) - (p[0] - q[0]) * (y - q[1]) for p, q in ((a, b), (b, c), (c, a))]
        if not (min(s) < 0 < max(s)):
            return True
    return False


targets = [CENTRE] + [pos(r)[:2] for r in recs.values() if r.type == "ACHR"
                      and u32(dict(sublist(r.body()))[b"NAME"]) == by_edid["DevilsAmbushTrooper"].fid]
assert len(targets) == 5
for x, y in SPOTS:
    assert on_main(x, y), f"{x}, {y} is off the main navmesh"
    z0, clear = height_at(hs, x, y) + EYE, []
    for tx, ty in targets:
        z1, off, low = height_at(hs, tx, ty) + EYE, 0, 1e9
        for k in range(1, 200):
            g = k / 200
            px, py = x + (tx - x) * g, y + (ty - y) * g
            off += not on_main(px, py)
            low = min(low, z0 + (z1 - z0) * g - height_at(hs, px, py))
        print(f"{x}, {y} -> {tx:.0f}, {ty:.0f}: {off} of 199 samples off the mesh, {low:.0f} over the ground")
        clear.append(off <= 4 and low > 40)
    assert clear[0] and sum(clear) >= 4, f"{x}, {y}: not enough in sight"

new = []
for fid, (x, y) in zip(old, SPOTS):
    r = recs[fid]
    heading = math.atan2(CENTRE[0] - x, CENTRE[1] - y)
    r.set_body(pack_subs([(t, struct.pack("<6f", x, y, height_at(hs, x, y) + 10, 0, 0, heading) if t == b"DATA" else b)
                          for t, b in sublist(r.body())]))
    raw = bytearray(r.raw)
    struct.pack_into("<I", raw, 12, 0x01000000 | nxt)
    r.__init__(bytes(raw))
    new.append(0x01000000 | nxt)
    nxt += 1
    print(f"marker {fid:08X} -> {new[-1]:08X}, {math.dist((x, y), CENTRE):.0f} from the caravan")
prop[3] = vmadlib.obj_array(new)
leak.set_body(pack_subs([(t, vmadlib.build(v, fmt, scripts, rest) if t == b"VMAD" else b) for t, b in body]))
tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec, nxt) if t == b"HEDR" else b) for t, b in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
