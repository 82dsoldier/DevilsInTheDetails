"""Hanscom's navmesh as connected pieces: which piece a point stands on, so a tool can check that
actors can walk between its spots (an unjoined strip leaves them stuck: Brannock's cot, 2026-12-09).

    python navpieces.py plugin.esp X,Y [X,Y ...]
"""
import struct, sys
from collections import Counter, deque
from esplib import *

HANSCOM = 0x0100A22E


class Nav:
    def __init__(self, top, world=HANSCOM):
        self.meshes = {}
        for n, *_ in walk(top):
            if not (isinstance(n, Rec) and n.type == "NAVM"):
                continue
            d = dict(sublist(n.body())).get(b"NVNM")
            if not d or struct.unpack_from("<I", d, 8)[0] != world:
                continue
            o = 16
            nv, = struct.unpack_from("<I", d, o); o += 4
            verts = [struct.unpack_from("<3f", d, o + 12 * i) for i in range(nv)]; o += 12 * nv
            nt, = struct.unpack_from("<I", d, o); o += 4
            tris = []
            for i in range(nt):
                t = struct.unpack_from("<3H3hfBHH", d, o); o += 21
                tris.append((t[:3], t[3:6], t[8]))
            ne, = struct.unpack_from("<I", d, o); o += 4
            links = [struct.unpack_from("<IIhB", d, o + 11 * i)[1:3] for i in range(ne)]
            self.meshes[n.fid] = (verts, tris, links)
        adj = {(f, t): set() for f, (_, tris, _) in self.meshes.items() for t in range(len(tris))}
        for f, (_, tris, links) in self.meshes.items():
            for t, (_, nb, fl) in enumerate(tris):
                for e in range(3):
                    if fl & (1 << e):
                        if 0 <= nb[e] < len(links) and links[nb[e]] in adj:
                            adj[f, t].add(links[nb[e]]); adj[links[nb[e]]].add((f, t))
                    elif nb[e] >= 0:
                        adj[f, t].add((f, nb[e]))
        self.comp = {}
        for k, n in enumerate(adj):
            if n in self.comp:
                continue
            self.comp[n], q = k, deque([n])
            while q:
                for y in adj[q.popleft()]:
                    if y not in self.comp:
                        self.comp[y] = k; q.append(y)
        self.sizes = Counter(self.comp.values())

    def at(self, x, y):
        """Every (piece, its triangle count, height, navmesh) under a point."""
        out = []
        for f, (verts, tris, _) in self.meshes.items():
            for t, (vs, _, _) in enumerate(tris):
                a, b, c = (verts[k] for k in vs)
                s = [(x - q[0]) * (p[1] - q[1]) - (p[0] - q[0]) * (y - q[1]) for p, q in ((a, b), (b, c), (c, a))]
                if not (min(s) < 0 < max(s)):
                    k = self.comp[f, t]
                    out.append((k, self.sizes[k], (a[2] + b[2] + c[2]) / 3, f))
        return out


if __name__ == "__main__":
    nav = Nav(parse(open(sys.argv[1], "rb").read()))
    print(len(nav.meshes), "navmeshes,", len(nav.sizes), "pieces; largest", nav.sizes.most_common(5))
    for a in sys.argv[2:]:
        x, y = map(float, a.split(","))
        print(a, [(k, n, round(zz), f"{f:08X}") for k, n, zz, f in nav.at(x, y)])
