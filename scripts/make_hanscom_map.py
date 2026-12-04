"""Hanscom's Pip-Boy world map, in vanilla's style (the author, 2026-12-03).

Vanilla's maps (Textures\\Interface\\Pip-Boy\\WorldMap_d.DDS, Far Harbor's, Nuka-World's) are
2048 x 2048 and grey; the Pip-Boy tints them. Land is a dark grey, lighter in soft bands with
height; streets lighter lines; water near black with a black edge and a dark glow; a faint line
on every cell's edge; a dashed line round the playable area. A worldspace points at its map with
ICON (under Textures\\) and says what the image covers with MNAM: its north-west and south-east
cells, inclusive (the Commonwealth's: -33, 25 to 28, -36, 62 cells each way, square).
scripts/esp/esp_world_map.py writes those.

Hanscom's covers cells x -4 to 15, y 2 down to -17: 20 cells square (40 units a pixel), round the
fenced map (x -1 to 12, y -11 to -5). Drawn from:
  - the terrain: the plugin's own heights (LAND), so the filler ring and the graded ground show
    as they are in the game (cells with no land: flat, dark);
  - OpenStreetMap (© OpenStreetMap contributors, ODbL), already fetched by the paving and
    building scripts: the runways, taxiways and aprons, the streets, the buildings and the
    water, kept to the cells the crop kept (x -4 to 15, y -14 to -2);
  - the fence: esp_perimeter.py's line, 128 units inside the map's edge.

    python scripts/make_hanscom_map.py [--install "<Fallout 4>/Data"]

Writes out/hanscom/mod/Textures/Interface/Pip-Boy/DevilsHanscomMap.dds and a preview,
out/hanscom/pipboy_map.png.

And LODSettings\\DevilsHanscomWorld.LOD, without which the Pip-Boy ignores the map. Found in
Fallout4.exe (2026-12-04): the Pip-Boy takes the player's root worldspace, but falls back to the
default one (the Commonwealth, map and name) unless that worldspace's terrain LOD came up, and it
comes up only from LODSettings\\<editor ID>.LOD. 16 bytes: the south-west cell (two int16), the
size in cells, the lowest and highest LOD level (int32s), as vanilla's (Nuka-World's: -32, -32,
64, 4, 32). Hanscom has no LOD meshes, so the file says where they'd be and nothing is drawn.
A Creation Kit LOD run writes its own; let it.
"""
import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFilter
from pyproj import Transformer
from scipy import ndimage
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "esp"))
from make_heightmap import CELL_UNITS, UNIT_M, out_dir                         # noqa: E402
import make_hanscom_paving as paving                                           # noqa: E402
from esplib import parse                                                       # noqa: E402
from landh import load_heights                                                 # noqa: E402

HANSCOM = 0x0100A22E
PLUGIN = HERE.parent / "plugin" / "DevilsInTheDetails.esp"
SIZE = 2048
NW, SE = (-4, 2), (15, -17)                     # cells, inclusive (WRLD MNAM)
KEPT = (-4, 15, -14, -2)                        # the real Hanscom the crop kept: x0, x1, y0, y1
FENCE = (-1 * CELL_UNITS + 128, 13 * CELL_UNITS - 128, -11 * CELL_UNITS + 128, -4 * CELL_UNITS - 128)
TEX = "Interface/Pip-Boy/DevilsHanscomMap.dds"          # beside vanilla's WorldMap_d
LOD = "LODSettings/DevilsHanscomWorld.LOD"
LOD_SETTINGS = (-16, -32, 64, 4, 32)            # covers cells -16..47, -32..31; Hanscom's are inside

# Vanilla's greys (sampled from WorldMap_d).
LAND_LOW, LAND_HIGH, BANDS = 50, 74, 7
PAVED = 66
STREET = 80
BUILDING, BUILDING_EDGE = 42, 30
WATER, WATER_EDGE = (32, 28, 32), (6, 5, 6)
VOID = (40, 39, 40)
GRID = (84, 83, 84)
FENCE_C = (88, 86, 88)

X0, Y1 = NW[0] * CELL_UNITS, (NW[1] + 1) * CELL_UNITS
SPAN = (SE[0] - NW[0] + 1) * CELL_UNITS
assert SPAN == (NW[1] - SE[1] + 1) * CELL_UNITS, "the map must be square"
PX = SPAN / SIZE                                # game units a pixel


def to_px(x, y):
    return (x - X0) / PX, (Y1 - y) / PX


def poly_px(geom):
    """Pixel rings (exterior, holes) of every polygon in a geometry."""
    polys = getattr(geom, "geoms", [geom])
    for p in polys:
        if p.is_empty or p.geom_type != "Polygon":
            continue
        ext = [to_px(x, y) for x, y in p.exterior.coords]
        holes = [[to_px(x, y) for x, y in r.coords] for r in p.interiors]
        yield ext, holes


def fill(img, geom, color, outline=None, width=1):
    """img with geom painted on it, holes and all."""
    img = Image.composite(Image.new("RGB", img.size, color), img, mask_of(geom))
    if outline is not None:
        d = ImageDraw.Draw(img)
        for ext, holes in poly_px(geom):
            for ring in [ext] + holes:
                d.line(ring + ring[:1], fill=outline, width=width)
    return img


def mask_of(geom):
    m = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(m)
    for ext, holes in poly_px(geom):
        d.polygon(ext, fill=255)
        for h in holes:
            d.polygon(h, fill=0)
    return m


def terrain_layer():
    """Grey land in soft height bands, from the plugin's LAND."""
    hs = load_heights(parse(PLUGIN.read_bytes()), HANSCOM)
    ncell = SE[0] - NW[0] + 1
    n = ncell * 32 + 1
    z = np.full((n, n), np.nan)
    for (cx, cy), g in hs.items():
        if NW[0] <= cx <= SE[0] and SE[1] <= cy <= NW[1]:
            c0, r0 = (cx - NW[0]) * 32, (NW[1] - cy) * 32
            # g: row 0 is the cell's south edge; the image runs north to south.
            z[r0:r0 + 33, c0:c0 + 33] = np.asarray(g)[::-1]
    have = ~np.isnan(z)
    lo, hi = np.nanpercentile(z, 2), np.nanpercentile(z, 99.5)
    t = np.clip((np.where(have, z, lo) - lo) / (hi - lo), 0, 1)
    t = ndimage.gaussian_filter(t, 1.5)
    bands = np.floor(t * BANDS) / (BANDS - 1)
    bands = ndimage.zoom(bands, SIZE / n, order=1)[:SIZE, :SIZE]
    soft = ndimage.gaussian_filter(bands, 6)
    v = LAND_LOW + (LAND_HIGH - LAND_LOW) * soft
    rgb = np.stack([v, v + 2, v], -1)          # vanilla's land leans a hair green
    void = ndimage.zoom(have.astype(float), SIZE / n, order=0)[:SIZE, :SIZE] < 0.5
    rgb[void] = VOID
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def osm_layers(out):
    meta = json.loads((out / "heightmap.json").read_text())
    to_utm = Transformer.from_crs("EPSG:4326", meta["utm_crs"], always_xy=True)
    terrain = paving.Terrain(out)
    kept = box(KEPT[0] * CELL_UNITS, KEPT[2] * CELL_UNITS, (KEPT[1] + 1) * CELL_UNITS, (KEPT[3] + 1) * CELL_UNITS)
    game = lambda g: shapely.transform(g, lambda p: np.column_stack(terrain.game(p[:, 0], p[:, 1])))
    areas = {k: game(v).intersection(kept) for k, v in
             paving.paved_areas(json.loads((out / "osm.json").read_text()), to_utm).items()}
    streets = paving.streets(out, terrain, to_utm, areas, kept)

    def polys(path, keep):
        out_ = []
        for el in json.loads(path.read_text())["elements"]:
            tags, geom = el.get("tags", {}), el.get("geometry")
            if not keep(tags) or not geom or len(geom) < 4:
                continue
            e, n = np.array([to_utm.transform(p["lon"], p["lat"]) for p in geom]).T
            p = Polygon(np.column_stack(terrain.game(e, n))).buffer(0)
            if p.area * UNIT_M ** 2 >= 8:
                out_.append(p)
        return unary_union(out_).intersection(kept) if out_ else Polygon()

    buildings = polys(out / "osm_buildings.json", lambda t: "building" in t)
    water = polys(out / "osm_landcover.json", lambda t: t.get("natural") == "water" or t.get("water"))
    return unary_union(list(areas.values())), streets, buildings, water


def save_map_dds(img, path):
    """A BC1 DDS with one level and a true linear size, as Far Harbor's map is. ddsutil's mip
    chain (fine for models) leaves Pillow's linear size wrong (8,204 for 2,097,152); the Pip-Boy
    loads its map through the interface, not the renderer, so it gets what vanilla's has."""
    img.save(path, format="DDS", pixel_format="DXT1")
    d = bytearray(path.read_bytes())
    flags = struct.unpack_from("<I", d, 8)[0]
    struct.pack_into("<I", d, 8, (flags | 0x80000) & ~0x8 & ~0x20000)    # LINEARSIZE, no PITCH, no MIPMAPCOUNT
    struct.pack_into("<I", d, 20, (img.width // 4) * (img.height // 4) * 8)
    struct.pack_into("<I", d, 28, 1)
    assert len(d) == 128 + (img.width // 4) * (img.height // 4) * 8, "not a plain BC1"
    path.write_bytes(bytes(d))


def dashed(draw, a, b, color, width, dash=26, gap=14):
    (x0, y0), (x1, y1) = a, b
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    s = 0.0
    while s < length:
        e = min(s + dash, length)
        draw.line([(x0 + (x1 - x0) * s / length, y0 + (y1 - y0) * s / length),
                   (x0 + (x1 - x0) * e / length, y0 + (y1 - y0) * e / length)], fill=color, width=width)
        s = e + gap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", help="the game's Data folder, to copy the map into")
    args = ap.parse_args()
    out = out_dir(paving.AREA)

    img = terrain_layer()
    paved, streets, buildings, water = osm_layers(out)
    img = fill(img, paved, (PAVED, PAVED + 1, PAVED))
    img = fill(img, streets, (STREET, STREET + 1, STREET))

    # Water as vanilla's: a dark glow round it, then the water, then a black edge.
    if not water.is_empty:
        glow = mask_of(water.buffer(6 * PX)).filter(ImageFilter.GaussianBlur(10))
        img = Image.composite(Image.new("RGB", img.size, (24, 22, 24)), img,
                              glow.point(lambda v: v * 0.6))
        img = fill(img, water, WATER, WATER_EDGE, 3)
    img = fill(img, buildings, (BUILDING,) * 3, (BUILDING_EDGE,) * 3, 2)

    # A faint line on every cell's edge.
    grid = Image.new("RGB", img.size, GRID)
    gm = Image.new("L", img.size, 0)
    gd = ImageDraw.Draw(gm)
    for k in range(SE[0] - NW[0] + 2):
        p = round(k * CELL_UNITS / PX)
        gd.line([(p, 0), (p, SIZE)], fill=110, width=2)
        gd.line([(0, p), (SIZE, p)], fill=110, width=2)
    img = Image.composite(grid, img, gm)

    # The fence, dashed.
    draw = ImageDraw.Draw(img)
    x0, x1, y0, y1 = FENCE
    corners = [to_px(x0, y1), to_px(x1, y1), to_px(x1, y0), to_px(x0, y0)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        dashed(draw, a, b, FENCE_C, 4)

    dds = out / "mod" / "Textures" / Path(TEX)
    dds.parent.mkdir(parents=True, exist_ok=True)
    save_map_dds(img, dds)
    img.save(out / "pipboy_map.png")
    print(f"{dds} ({SIZE} x {SIZE}, {PX:.0f} units a pixel); cells {NW} to {SE}")
    lod = out / "mod" / Path(LOD)
    lod.parent.mkdir(parents=True, exist_ok=True)
    lod.write_bytes(struct.pack("<hhIII", *LOD_SETTINGS))
    print(f"{lod} {LOD_SETTINGS}")
    if args.install:
        for src, rel in [(dds, Path("Textures") / TEX), (lod, Path(LOD))]:
            dest = Path(args.install) / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            print(f"  installed {dest}")


if __name__ == "__main__":
    main()
