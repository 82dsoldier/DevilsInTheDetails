"""The recruits' bunks in Hangar 1715 (the author, 2026-12-04: "there should be a bed section in
the hangar and their footlockers should be stowed there. It'd be kind of odd to rifle through
someone's footlocker with them standing right there.").

  - DevilsRecruitCot: vanilla's military cot (WorkshopNpcBedMilitaryCottLay01NoEdit's model and
    markers) without its workshop script, named "Cot".
  - Four in a row along the inside of the hangar's west wall, toward the back (south), heads to
    the wall, one owned by each recruit (XOWN); the night walks (part two) sleep them here.
  - Each recruit's footlocker (esp_leak.py's, still his) moved from the line to the foot of his cot.

The wall: OSM's footprint of Hangar 1715, south-west corner to north-west (make_hanscom_buildings.py
builds the hangar on it, floor at FLOOR_Z). Run once, after esp_leak.py.

    python esp_leak_bunks.py in.esp out.esp
"""
import math, re, struct, sys, zlib
from esplib import *

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
COT = 0x002472CD                        # WorkshopNpcBedMilitaryCottLay01NoEdit
SW, NW = (2965.0, -26079.0), (4143.0, -18262.0)   # the hangar's west wall (OSM footprint, game units)
FLOOR_Z = 346.5                         # out/hanscom/buildings.json: Bldg_DevilsHangar's floor
FROM_BACK = 1200.0                      # the first cot, this far along the wall from the back corner
SPACING = 110.0                         # cot to cot (a cot is 68 wide)
COT_IN = 115.0                          # the cot's middle, this far in from the wall line (it's 134 long)
LOCKER_IN = 215.0                       # the footlocker's, at the cot's foot
RECRUITS = ["Kessler", "Vic", "Dunbar", "Skeeter"]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsRecruitCot" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)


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


# The cot: vanilla's, no workshop script, a plain name.
s = [(t, z("Cot") if t == b"FULL" else v) for t, v in sublist(master(COT, "FURN")) if t != b"VMAD"]
s[0] = (b"EDID", z("DevilsRecruitCot"))
cot = new_rec("FURN", new_fid(), s)
[n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == b"FURN"][0].kids.append(cot)

# Along the wall, and in from it.
L = math.hypot(NW[0] - SW[0], NW[1] - SW[1])
along = ((NW[0] - SW[0]) / L, (NW[1] - SW[1]) / L)
inward = (along[1], -along[0])                  # east: into the hangar
rz = math.atan2(inward[0], inward[1])           # the cot's length (its Y) runs in from the wall
at = lambda s_, d: (SW[0] + s_ * along[0] + d * inward[0], SW[1] + s_ * along[1] + d * inward[1])

g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
placed = []
for k, name in enumerate(RECRUITS):
    npc = by_edid[f"DevilsRecruit{name}"]
    base = by_edid[f"DevilsLocker{name}"]
    s_ = FROM_BACK + SPACING * k
    cx, cy = at(s_, COT_IN)
    ref = new_rec("REFR", new_fid(), [(b"NAME", fid4(cot.fid)), (b"XOWN", fid4(npc.fid) + bytes(8)),
                                      (b"DATA", struct.pack("<6f", cx, cy, FLOOR_Z, 0, 0, rz))], flags=0x400)
    g8.kids.append(ref)
    locker = [r for r in recs.values() if r.type == "REFR" and dict(sublist(r.body()))[b"NAME"] == fid4(base.fid)][0]
    lx, ly = at(s_, LOCKER_IN)
    ls = [(t, struct.pack("<6f", lx, ly, FLOOR_Z, 0, 0, rz) if t == b"DATA" else v) for t, v in sublist(locker.body())]
    locker.set_body(pack_subs(ls))
    placed.append(f"{name}: cot {ref.fid:08X} at {cx:.0f}, {cy:.0f}; footlocker {locker.fid:08X} at {lx:.0f}, {ly:.0f}")

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"DevilsRecruitCot {cot.fid:08X}, facing {math.degrees(rz):.1f}")
print("\n".join(placed))
