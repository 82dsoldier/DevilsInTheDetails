"""Top-down picture of an interior built from kit pieces, to check a layout before the game sees it.

Walls (steep triangles crossing waist height) are drawn dark, floors light, everything else faint.
Pieces come from a plugin's interior cell, or from one of Fallout4.esm's:

    python scripts/vault_preview.py out.png --esp plugin.esp --cell DevilsHanscomVault
    python scripts/vault_preview.py out.png --esm-cell 000428E4 --around 736,6768,-1400 --radius 1800

Models are read out of "Fallout4 - Meshes.ba2" (and the mod's own Data\\Meshes) with PyNifly.
"""
import argparse
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "esp"))
import ba2                                                                   # noqa: E402
from make_photo_overlay import load_pynifly                                  # noqa: E402
from esplib import parse, sublist, walk, Rec, Group                         # noqa: E402
from esmscan import records                                                  # noqa: E402

DATA = Path("C:/Steam/steamapps/common/Fallout 4/Data")
ARCHIVES = [DATA / "Fallout4 - Meshes.ba2", DATA / "Fallout4 - MeshesExtra.ba2"]
CACHE = Path(__file__).resolve().parent.parent / "out" / "nifcache"
TYPES = ("STAT", "SCOL", "ACTI", "DOOR", "MSTT", "FURN", "CONT", "TERM", "LIGH", "MISC", "FLOR")
_models, _geo = None, {}


def models():
    """base form id -> (type, editor id, model path), for the master's kit types."""
    global _models
    if _models is None:
        _models = {}
        for typ in TYPES:
            for fid, _, b in records(typ):
                d = dict(sublist(b))
                m = d.get(b"MODL", b"").rstrip(b"\0").decode("latin1")
                _models[fid] = (typ, d.get(b"EDID", b"").rstrip(b"\0").decode("latin1"), m)
    return _models


def geometry(model):
    """[(verts Nx3, tris Mx3)] of a model, in its own frame."""
    if model in _geo:
        return _geo[model]
    NifFile = load_pynifly()[0]
    rel = "Meshes\\" + model
    local = CACHE / rel.replace("\\", "/")
    if not local.exists():
        mod = DATA / rel.replace("\\", "/")
        data = mod.read_bytes() if mod.exists() else None
        for a in ARCHIVES:
            if data is None and a.exists():
                try:
                    data = ba2.read(a, rel)
                except KeyError:
                    pass
        if data is None:
            _geo[model] = []
            return []
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(data)
    out = []
    try:
        for s in NifFile(str(local)).shapes:
            t = s.global_transform if hasattr(s, "global_transform") else s.transform
            v = np.array(s.verts, float)
            if not len(v) or not len(s.tris):
                continue
            r = np.array([list(row) for row in t.rotation], float) if hasattr(t, "rotation") else np.eye(3)
            v = v @ r.T * t.scale + np.array(list(t.translation), float)
            out.append((v, np.array(s.tris, int)))
    except Exception as e:                                       # noqa: BLE001
        print("can't read", model, e)
    _geo[model] = out
    return out


def place(v, pos, rot, scale=1.0):
    """The game's rotation: world = Rx(-rx) Ry(-ry) Rz(-rz) local."""
    rx, ry, rz = rot
    def R(axis, a):
        c, s = math.cos(a), math.sin(a)
        return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
                "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
                "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]
    m = R("x", -rx) @ R("y", -ry) @ R("z", -rz)
    return v * scale @ m.T + np.array(pos)


def draw(pieces, out, floor=None, px_per_unit=0.25, labels=False):
    """pieces: [(model, (x, y, z), (rx, ry, rz), scale, label)]."""
    tris = []
    for model, pos, rot, scale, label in pieces:
        for v, t in geometry(model):
            w = place(v, pos, rot, scale)
            tris.append((w[t], label))
    if not tris:
        raise SystemExit("nothing to draw")
    allv = np.concatenate([t.reshape(-1, 3) for t, _ in tris])
    if floor is None:
        floor = float(np.percentile(allv[:, 2], 5))
    x0, y0 = allv[:, 0].min() - 64, allv[:, 1].min() - 64
    x1, y1 = allv[:, 0].max() + 64, allv[:, 1].max() + 64
    W, H = int((x1 - x0) * px_per_unit) + 1, int((y1 - y0) * px_per_unit) + 1
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    P = lambda p: ((p[0] - x0) * px_per_unit, (y1 - p[1]) * px_per_unit)
    lo, hi = floor + 40, floor + 160
    layers = {0: [], 1: [], 2: []}
    for t, _ in tris:
        zmin, zmax = t[:, :, 2].min(1), t[:, :, 2].max(1)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        steep = np.abs(n[:, 2]) < 0.3 * np.linalg.norm(n, axis=1) + 1e-9
        flat_floor = (~steep) & (np.abs(zmax - floor) < 24) & (np.abs(zmin - floor) < 24)
        wall = steep & (zmin < hi) & (zmax > lo)
        for k in range(len(t)):
            layers[2 if wall[k] else 1 if flat_floor[k] else 0].append(t[k])
    for k, colour in ((0, None), (1, "#d8d4c8"), (2, "#202020")):
        for tri in layers[k]:
            pts = [P(p) for p in tri]
            if colour is None:
                continue
            d.polygon(pts, fill=colour, outline=colour)
    # grid every 256
    gx = math.floor(x0 / 256) * 256
    while gx < x1:
        d.line([P((gx, y0)), P((gx, y1))], fill="#9ec5e8", width=1); gx += 256
    gy = math.floor(y0 / 256) * 256
    while gy < y1:
        d.line([P((x0, gy)), P((x1, gy))], fill="#9ec5e8", width=1); gy += 256
    if labels:
        for model, pos, rot, scale, label in pieces:
            if label:
                d.text(P(pos), label, fill="#c00000")
    d.text((4, 4), f"x {x0:.0f}..{x1:.0f}  y {y0:.0f}..{y1:.0f}  floor {floor:.0f}  grid 256", fill="#000")
    im.save(out)
    print(f"{out}: {W}x{H}, {len(pieces)} pieces")


def esp_pieces(path, cell_edid):
    top = parse(open(path, "rb").read())
    cell_fid = None
    for n, *_ in walk(top):
        if isinstance(n, Rec) and n.type == "CELL" and dict(sublist(n.body())).get(b"EDID", b"").rstrip(b"\0").decode() == cell_edid:
            cell_fid = n.fid
    own = {n.fid: dict(sublist(n.body())) for n, *_ in walk(top) if isinstance(n, Rec)}
    out = []
    for n, sib, i, par in walk(top):
        if isinstance(n, Rec) and n.type == "REFR" and any(
                p.gtype in (8, 9) and struct.unpack("<I", p.label)[0] == cell_fid for p in par):
            d = dict(sublist(n.body()))
            base = struct.unpack("<I", d[b"NAME"])[0]
            if base in own:
                m = own[base].get(b"MODL", b"").rstrip(b"\0").decode("latin1"); ed = own[base].get(b"EDID", b"").rstrip(b"\0").decode()
            else:
                _, ed, m = models().get(base, ("", "", ""))
            if not m or b"DATA" not in d:
                continue
            x, y, z, rx, ry, rz = struct.unpack_from("<6f", d[b"DATA"])
            sc = struct.unpack("<f", d[b"XSCL"])[0] if b"XSCL" in d else 1.0
            out.append((m, (x, y, z), (rx, ry, rz), sc, ed))
    return out


def esm_pieces(cell, around, radius):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "esp"))
    from esmcells import interior
    out = []
    for c, _, t, f, b in interior():
        if c != cell or t != "REFR":
            continue
        d = dict(sublist(b))
        if b"DATA" not in d:
            continue
        x, y, z, rx, ry, rz = struct.unpack_from("<6f", d[b"DATA"])
        if around and (abs(x - around[0]) > radius or abs(y - around[1]) > radius or abs(z - around[2]) > 400):
            continue
        typ, ed, m = models().get(struct.unpack("<I", d[b"NAME"])[0], ("", "", ""))
        if m and typ in ("STAT", "SCOL", "DOOR", "ACTI", "MSTT"):
            sc = struct.unpack("<f", d[b"XSCL"])[0] if b"XSCL" in d else 1.0
            out.append((m, (x, y, z), (rx, ry, rz), sc, ed))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--esp"); ap.add_argument("--cell")
    ap.add_argument("--esm-cell"); ap.add_argument("--around"); ap.add_argument("--radius", type=float, default=1500)
    ap.add_argument("--floor", type=float); ap.add_argument("--scale", type=float, default=0.25)
    ap.add_argument("--labels", action="store_true")
    a = ap.parse_args()
    if a.esp:
        ps = esp_pieces(a.esp, a.cell)
    else:
        ps = esm_pieces(int(a.esm_cell, 16), tuple(map(float, a.around.split(","))) if a.around else None, a.radius)
    draw(ps, a.out, a.floor, a.scale, a.labels)
