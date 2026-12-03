"""Close the cracks between terrain cells (the author, 2026-12-03: a "crack" in the map at
30539, -32470, sky showing through along the cell edge at y -32768).

Each LAND record keeps its own copy of the vertices on its edges, as heights in steps of 8 units
(VHGT: an offset and 1089 deltas). Tools that regraded cells one at a time rounded neighbours'
copies of the same edge differently, a step (8 units) apart, and the ground split there. This sets
every copy of a shared vertex (two along an edge, four at a corner) to the highest of them and
re-encodes the cells it changed. Normals (VNML) are left alone: a step of 8 doesn't show.

Safe to run again, and worth it after any tool that changes terrain heights.

    python esp_land_seams.py in.esp out.esp [world_fid, default Hanscom]
"""
import struct, sys
from collections import defaultdict
from esplib import *

HANSCOM = 0x0100A22E

src, dst = sys.argv[1:3]
world_fid = int(sys.argv[3], 16) if len(sys.argv) > 3 else HANSCOM
top = parse(open(src, "rb").read())

# The world's LAND records, by cell.
lands, cells = {}, {}


def visit(nodes, world, cell):
    for n in nodes:
        if isinstance(n, Rec):
            if n.type == "CELL" and world == world_fid:
                d = dict(sublist(n.body()))
                if b"XCLC" in d:
                    cells[n.fid] = struct.unpack_from("<ii", d[b"XCLC"])
            elif n.type == "LAND" and world == world_fid and cell in cells and b"VHGT" in dict(sublist(n.body())):
                lands[cells[cell]] = n
        else:
            w = struct.unpack_from("<I", n.hdr, 8)[0] if n.gtype == 1 else world
            c = struct.unpack_from("<I", n.hdr, 8)[0] if n.gtype in (6, 8, 9) else cell
            visit(n.kids, w, c)


visit(top, None, None)


def decode(v):
    off = struct.unpack_from("<f", v)[0]
    d = struct.unpack_from("<1089b", v, 4)
    u, row = [[0.0] * 33 for _ in range(33)], off
    for r in range(33):
        row += d[r * 33]
        acc = row
        u[r][0] = acc
        for c in range(1, 33):
            acc += d[r * 33 + c]
            u[r][c] = acc
    return off, u                       # u in steps of 8 units


def encode(off, u, tail):
    d = []
    for r in range(33):
        d.append(round(u[r][0] - (u[r - 1][0] if r else off)))
        d += [round(u[r][c] - u[r][c - 1]) for c in range(1, 33)]
    assert all(-128 <= x <= 127 for x in d), "a delta out of range"
    return struct.pack("<f", off) + struct.pack("<1089b", *d) + tail


grids = {}
for xy, n in lands.items():
    v = dict(sublist(n.body()))[b"VHGT"]
    grids[xy] = decode(v) + (v[4 + 1089:],)

# Every world vertex (in 128-unit steps) and its copies.
copies = defaultdict(list)
for (cx, cy), (off, u, _) in grids.items():
    for r in (0, 32):
        for c in range(33):
            copies[(cx * 32 + c, cy * 32 + r)].append(((cx, cy), r, c))
    for c in (0, 32):
        for r in range(1, 32):
            copies[(cx * 32 + c, cy * 32 + r)].append(((cx, cy), r, c))

changed, moved, worst, fractional = set(), 0, 0.0, 0
for vx, cs in copies.items():
    if len(cs) < 2:
        continue
    vals = [grids[xy][1][r][c] for xy, r, c in cs]
    hi = max(vals)
    for (xy, r, c), val in zip(cs, vals):
        if hi - val > 1e-4:
            step = hi - val
            if abs(step - round(step)) > 1e-3:
                fractional += 1            # offsets not a whole step apart: can't match exactly
            grids[xy][1][r][c] = val + round(step)
            worst = max(worst, step * 8)
            moved += 1
            changed.add(xy)

for xy in changed:
    n = lands[xy]
    off, u, tail = grids[xy]
    vhgt = encode(off, u, tail)
    n.set_body(pack_subs([(t, vhgt if t == b"VHGT" else v) for t, v in sublist(n.body())]))

open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"{len(lands)} cells; {moved} edge vertices raised (at most {worst:.0f} units) in {len(changed)} cells"
      + (f"; {fractional} couldn't match exactly" if fractional else ""))
