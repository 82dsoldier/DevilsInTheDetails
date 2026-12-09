"""Join a navmesh's loose seams: two open edges (no neighbour, no edge link) in the same NAVM whose
ends lie within TOL of each other, end to end, become each other's neighbours, so actors walk across.
The CK leaves these when triangles are drawn up to an edge without snapping to its vertices: they
touch, but nothing crosses. Found in the jump school's doorway (2026-12-09): the floor inside and
the strip outside met along the whole hangar door in NAVM 01014580, their ends 2 units apart, so
the floor stayed an island.

Vertices aren't merged (that collapsed a sliver triangle beside the seam); only neighbour indices
change, so the vertex list, lookup grid, door triangles and cover all still hold. Only within one
NAVM record: joins across records are edge links, which the CK's finalize makes.

    python esp_nav_weld.py in.esp out.esp NAVM_FID [NAVM_FID ...]
"""
import math, struct, sys
from esplib import *

TOL_XY, TOL_Z = 6.0, 16.0

src, dst, *fids = sys.argv[1:]
top = parse(open(src, "rb").read())
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}


def near(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= TOL_XY and abs(p[2] - q[2]) <= TOL_Z


for fs in fids:
    nav = recs[int(fs, 16)]
    d = bytearray(dict(sublist(nav.body()))[b"NVNM"])
    o = 16
    nv, = struct.unpack_from("<I", d, o); o += 4
    verts = [struct.unpack_from("<3f", d, o + 12 * i) for i in range(nv)]; o += 12 * nv
    nt, = struct.unpack_from("<I", d, o); o += 4
    t0 = o
    tris = [list(struct.unpack_from("<3H3hfBHH", d, t0 + 21 * i)) for i in range(nt)]
    open_edges = [(i, e) for i, t in enumerate(tris) for e in range(3)
                  if t[3 + e] == -1 and not t[8] & (1 << e)]
    ends = lambda i, e: (verts[tris[i][e]], verts[tris[i][(e + 1) % 3]])
    joined = []
    for n, (a, ea) in enumerate(open_edges):
        if tris[a][3 + ea] != -1:
            continue
        p0, p1 = ends(a, ea)
        if math.dist(p0[:2], p1[:2]) <= 2 * TOL_XY:
            continue                                   # a sliver's stub, not a seam
        for b, eb in open_edges[n + 1:]:
            if b == a or tris[b][3 + eb] != -1:
                continue
            q0, q1 = ends(b, eb)
            if near(p0, q1) and near(p1, q0):          # end to end, opposite ways round
                tris[a][3 + ea], tris[b][3 + eb] = b, a
                joined.append((a, b, round(math.dist(p0[:2], p1[:2]))))
                break
    for i, t in enumerate(tris):
        struct.pack_into("<3H3hfBHH", d, t0 + 21 * i, *t)
    nav.set_body(pack_subs([(t, bytes(d) if t == b"NVNM" else v) for t, v in sublist(nav.body())]))
    print(f"NAVM {fs}: {len(joined)} seams joined " + ", ".join(f"tri {a}-{b} ({L} long)" for a, b, L in joined))

open(dst, "wb").write(b"".join(n.bytes() for n in top))
