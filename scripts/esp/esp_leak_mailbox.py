"""Kessler's dead drop moved (the author, 2026-12-08: "I think it would be better for the mailbox to
be on the front corner of one of the buildings rather than in the middle of an alley between
buildings."): to the jump school's front north-east corner, on the ramp side by the alley's mouth,
facing the ramp. The corner is OSM's footprint (East Coast Aero Club, in game units, as
make_hanscom_buildings.py builds it): the front edge runs from (37265, -22492) to (32141, -21725).

The mailbox is persistent, so it gets a fresh form ID (a save keeps a persistent reference where
it was); Kessler's drop package and his script's Mailbox follow.

    python esp_leak_mailbox.py in.esp out.esp
"""
import math, struct, sys
from esplib import *
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
CORNER, ALONG_TO = (37265.0, -22492.0), (32141.0, -21725.0)
IN_ALONG, OUT = 90.0, 80.0              # along the front from the corner; out from the wall

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]

box = by_edid["DevilsDropMailbox"]
ref = [r for r in recs.values() if r.type == "REFR" and u32(dict(sublist(r.body()))[b"NAME"]) == box.fid][0]
L = math.dist(CORNER, ALONG_TO)
a = ((ALONG_TO[0] - CORNER[0]) / L, (ALONG_TO[1] - CORNER[1]) / L)
out = (-a[1], a[0])                                  # the front's outward side: north, to the ramp
if out[1] < 0:
    out = (a[1], -a[0])
x, y = CORNER[0] + IN_ALONG * a[0] + OUT * out[0], CORNER[1] + IN_ALONG * a[1] + OUT * out[1]
# Its front to the ramp. Prewar_Mailbox's front (the door) is on its -Y side, not +Y: the first
# placement faced its back to the ramp (the author, 2026-12-09: "The mailbox is backward").
rz = math.atan2(out[0], out[1]) + math.pi
hs = load_heights(top, HANSCOM)
d = list(struct.unpack("<6f", dict(sublist(ref.body()))[b"DATA"]))
ref.set_body(pack_subs([(t, struct.pack("<6f", x, y, height_at(hs, x, y), d[3], d[4], rz) if t == b"DATA" else v)
                        for t, v in sublist(ref.body())]))
old, new = ref.fid, 0x01000000 | nxt
nxt += 1
struct.pack_into("<I", ref.raw, 12, new)

# Whatever pointed at it: the drop package's location, Kessler's script.
for n, *_ in walk(top):
    if isinstance(n, Rec) and n is not ref and fid4(old) in n.body():
        if n.type not in ("PACK", "NPC_"):
            raise SystemExit(f"{n.type} {n.fid:08X} {edid(n)} points at the mailbox too")
        n.set_body(n.body().replace(fid4(old), fid4(new)))
        print(f"  {edid(n)} follows")

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"mailbox {old:08X} -> {new:08X} at {x:.0f}, {y:.0f}, facing {math.degrees(rz):.0f}")
