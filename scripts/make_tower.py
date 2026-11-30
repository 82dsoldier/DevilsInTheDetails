"""Jump school's 34-foot tower at Hanscom, true scale (DESIGN.md, "The 34-foot tower"; the author,
2026-11-27): a timber tower with a deck 34 ft up and a plywood door shed on it, stairs up its
side, and the cable from over the door down to an earth berm. On the East Ramp, past the mock
door's pit; the cable runs along the ramp, parallel to jump school's wall.

    python scripts/make_tower.py [--length 60] [--install "<Fallout 4>/Data"]

--length is the cable's run, tower to the post at the berm, in metres.

The model, in its own coordinates (metres; origin at the tower's foot, its middle, on the
ground; +y along the cable, away from the tower; z up):
  tower      timber legs and braces, footprint TOWER_X x TOWER_Y, the deck on top at DECK_Z
             (34 ft), rails round it
  shed       on the deck: a plywood box like the mock door's, open at the back (the stairs'
             side), its door in the front, facing the cable. The door is DOOR_W x DOOR_H, bigger
             than the real one, so a man in power armor can stand in it and be carried out
  stairs     four switchback flights in a column on the tower's -y side, with landings and
             rails; a ramp under each flight to walk on (steps alone stop the player)
  cable      from its anchor over the door down to the post at the berm, CABLE_END up (the
             rider, HARNESS under it, drops DROP out of the door and ends on the berm's top)
  berm       an earth mound under the cable's end, where the rider comes down
Everything has collision but the steps (ramps instead) and the cable.

Also writes TowerRide.nif: the invisible platform that carries the rider out of the door and
down the cable (its script moves it; its body is keyframed, so it slides and carries him), and out/hanscom/tower.json: where to place the tower, and
the ride's path (the platform's positions, model coordinates in game units).

Writes:
  out/hanscom/mod/Meshes/DevilsInTheDetails/Hanscom/Tower34.nif, TowerRide.nif, TowerDoor.nif,
  TowerTrolley.nif (the trolley on the cable), TowerRisers.nif (the risers from it to the rider)
  out/hanscom/mod/Textures/DevilsInTheDetails/Hanscom/mock_{steel,earth}{,_n,_s}.dds (the
  other materials are the mock door's, make_mock_door.py)
  out/hanscom/tower.json
"""
import argparse
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_heightmap import UNIT_M, out_dir                                    # noqa: E402
from make_photo_overlay import load_pynifly                                   # noqa: E402
from ddsutil import save_dds                                                  # noqa: E402
import make_c130_blockout as c130                                             # noqa: E402
import make_mock_door as md                                                   # noqa: E402

AREA = "hanscom"
MOD_PATH = md.MOD_PATH

DECK_Z = 34 * 0.3048            # 10.36 m: the door's sill
TOWER_X, TOWER_Y = 5.7, 4.0     # the tower's footprint (x across, y along the cable)
LEG = 0.25
DECK_T = 0.15
SINK = 0.3                      # legs and posts run this far into the ground
SHED_W, SHED_L, SHED_H = 3.12, 3.0, 2.7
DOOR_W, DOOR_H = 1.2, 2.4       # room for power armor (the mock door's is the real 36 x 72 in)
RAIL_H, RAIL_T = 1.05, 0.06
# The stairs: a column on the -y side, two bands of STAIR_W, flights along x.
STAIR_W = 1.2
FLIGHTS = 4
LANDING = 1.0
CABLE_UP = 0.4                  # the anchor over the door's top
# The rider hangs his feet HARNESS under the cable: he drops DROP out of the door before it
# catches him, and comes down on the berm's top at the end, so the cable's end is that high.
BERM_L, BERM_W, BERM_H = 8.0, 6.0, 1.8
DROP = 3.0                      # the fall out of the door before the harness catches him
HARNESS = DOOR_H + 0.4 + DROP    # anchor over the sill, plus the drop
CABLE_END = 1.8 + HARNESS - 0.1  # the berm's top (BERM_H) plus the harness

TEX = 256


def tex_steel():
    """Galvanised steel cable and fittings: grey, a little mottled."""
    rng = np.random.default_rng(34)
    shade = 0.85 + 0.05 * md._soft(35, 40) + 0.02 * rng.normal(0, 1, (TEX, TEX))
    return np.array([150, 152, 150])[None, None, :] * shade[..., None], md._soft(36, 20) * 0.2


def tex_earth():
    """The berm: packed brown earth, trodden, a few stones."""
    rng = np.random.default_rng(1993)
    stones = (md._blur((rng.random((TEX, TEX)) > 0.992).astype(float), 1) > 0.2).astype(float)
    shade = 0.85 + 0.08 * md._soft(37, 50) + 0.04 * rng.normal(0, 1, (TEX, TEX)) + 0.2 * stones
    rgb = np.array([112, 92, 68])[None, None, :] * shade[..., None]
    return rgb, md._soft(38, 30) + 0.5 * stones


OWN = {"steel": (tex_steel, {}), "earth": (tex_earth, {})}
OWN_SPEC = {"steel": (0.4, 0.4), "earth": (0.02, 0.05)}
OWN_BUMP = {"steel": 3.0, "earth": 12.0}
MATERIALS = {**md.MATERIALS, **OWN}


def write_textures(tex_dir):
    files = []
    for name, (make, _) in OWN.items():
        img, h = make()
        f = tex_dir / f"mock_{name}.dds"
        save_dds(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), f)
        fn = tex_dir / f"mock_{name}_n.dds"
        save_dds(Image.fromarray(np.clip(c130.normal_map(md.gentle(h, OWN_BUMP[name])), 0, 255)
                                 .astype(np.uint8), "RGB"), fn)
        shine, smooth = OWN_SPEC[name]
        fs = tex_dir / f"mock_{name}_s.dds"
        Image.new("RGB", (64, 64), (round(shine * 255), round(smooth * 255), 0)).save(fs, pixel_format="DXT1")
        files += [f, fn, fs]
    return files


def rail(m, x0, y0, x1, y1, z):
    """A rail from (x0, y0) to (x1, y1) at floor height z: posts, a top rail and a mid rail, as
    thin boxes (they collide, so nobody walks off)."""
    if abs(x1 - x0) > abs(y1 - y0):
        a, b = sorted((x0, x1))
        m.box(a, y0 - RAIL_T / 2, z + RAIL_H - RAIL_T, b, y0 + RAIL_T / 2, z + RAIL_H, "tbnsew")
        m.box(a, y0 - RAIL_T / 4, z + RAIL_H / 2 - RAIL_T / 2, b, y0 + RAIL_T / 4, z + RAIL_H / 2, "tbnsew")
        n = max(1, round((b - a) / 1.5))
        for k in range(n + 1):
            x = a + (b - a) * k / n
            m.box(x - RAIL_T / 2, y0 - RAIL_T / 2, z, x + RAIL_T / 2, y0 + RAIL_T / 2, z + RAIL_H, "nsew")
    else:
        a, b = sorted((y0, y1))
        m.box(x0 - RAIL_T / 2, a, z + RAIL_H - RAIL_T, x0 + RAIL_T / 2, b, z + RAIL_H, "tbnsew")
        m.box(x0 - RAIL_T / 4, a, z + RAIL_H / 2 - RAIL_T / 2, x0 + RAIL_T / 4, b, z + RAIL_H / 2, "tbnsew")
        n = max(1, round((b - a) / 1.5))
        for k in range(n + 1):
            y = a + (b - a) * k / n
            m.box(x0 - RAIL_T / 2, y - RAIL_T / 2, z, x0 + RAIL_T / 2, y + RAIL_T / 2, z + RAIL_H, "nsew")


def sloped_rail(m, coll, x_from, x_to, y, z0, z1):
    """A rail up a flight at y: a top rail and posts to look at, and a wall to bump into
    (collision only, floor to rail height)."""
    m.tube((x_from, y, z0 + RAIL_H), (x_to, y, z1 + RAIL_H), RAIL_T / 2, steps=5)
    for t in (0.0, 0.5, 1.0):
        x, z = x_from + (x_to - x_from) * t, z0 + (z1 - z0) * t
        m.box(x - RAIL_T / 2, y - RAIL_T / 2, z, x + RAIL_T / 2, y + RAIL_T / 2, z + RAIL_H, "nsew")
    v = [coll.vert(p, (0, 1, 0)) for p in ((x_from, y, z0), (x_to, y, z1), (x_to, y, z1 + RAIL_H),
                                            (x_from, y, z0 + RAIL_H))]
    coll.quad(*v)


def flight(steps, ramp, x_from, x_to, y0, y1, z0, z1):
    """One flight from (x_from, z0) to (x_to, z1) across the band y0..y1: treads for looks, a
    ramp to walk on."""
    rise = z1 - z0
    k = max(2, round(rise / 0.19))
    run = (x_to - x_from) / k
    for i in range(k):
        xa, xb = sorted((x_from + i * run, x_from + (i + 1) * run))
        zt = z0 + rise * (i + 1) / k
        steps.box(xa, y0, zt - 0.05, xb, y1, zt, "tbnsew")
    # stringers each side
    for y in (y0, y1 - 0.06):
        dx, dz = x_to - x_from, z1 - z0
        steps.tube((x_from, y + 0.03, z0 + 0.1), (x_to, y + 0.03, z1 + 0.1), 0.06, steps=4)
    v = [ramp.vert(p, (0, 0, 1)) for p in ((x_from, y0, z0), (x_from, y1, z0), (x_to, y1, z1), (x_to, y0, z1))]
    ramp.quad(*v)


def parts(length):
    M = c130.Mesh
    timber, ply, deck, steps, ramp, steel, earth = M(), M(), M(), M(), M(), M(), M()
    hx, hy = TOWER_X / 2, TOWER_Y / 2
    # Legs and braces.
    for x in (-hx, 0.0, hx):
        for y in (-hy, hy):
            timber.box(x - LEG / 2 + (LEG / 2 if x < 0 else -LEG / 2 if x > 0 else 0), y - LEG / 2,
                       -SINK, x + LEG / 2 + (LEG / 2 if x < 0 else -LEG / 2 if x > 0 else 0), y + LEG / 2,
                       DECK_Z - DECK_T, "nsew")
    for z0, z1 in ((0.3, DECK_Z / 2), (DECK_Z / 2, DECK_Z - DECK_T)):
        for y in (-hy, hy):
            timber.tube((-hx + LEG / 2, y, z0), (0, y, z1), 0.07, steps=5)
            timber.tube((hx - LEG / 2, y, z0), (0, y, z1), 0.07, steps=5)
        for x in (-hx + LEG / 2, hx - LEG / 2):
            timber.tube((x, -hy, z0), (x, hy, z1), 0.07, steps=5)
    deck.box(-hx, -hy, DECK_Z - DECK_T, hx, hy, DECK_Z, "tbnsew", tile=1.22)
    # The shed, toward the deck's front (+y), its door in the front wall, open at the back.
    sy1 = hy - 0.3
    sy0 = sy1 - SHED_L
    sx = SHED_W / 2
    top = DECK_Z + SHED_H
    ply.box(-sx, sy0, DECK_Z, -sx + md.PLY, sy1, top, "tbnsew", tile=1.22)
    ply.box(sx - md.PLY, sy0, DECK_Z, sx, sy1, top, "tbnsew", tile=1.22)
    ply.box(-sx, sy0, top, sx, sy1, top + md.PLY, "tbnsew", tile=1.22)
    ply.box(-sx, sy1 - md.PLY, DECK_Z, -DOOR_W / 2, sy1, top, "tbnsew", tile=1.22)
    ply.box(DOOR_W / 2, sy1 - md.PLY, DECK_Z, sx, sy1, top, "tbnsew", tile=1.22)
    ply.box(-DOOR_W / 2, sy1 - md.PLY, DECK_Z + DOOR_H, DOOR_W / 2, sy1, top, "tbnsew", tile=1.22)
    # Rails round the deck: the front (beside the shed), the sides, the back but for the stairs'
    # arrival (band A, at x -hx .. -hx + LANDING).
    rail(timber, -hx, hy, -sx, hy, DECK_Z)
    rail(timber, sx, hy, hx, hy, DECK_Z)
    rail(timber, -hx, -hy, -hx, hy, DECK_Z)
    rail(timber, hx, -hy, hx, hy, DECK_Z)
    rail(timber, -hx + LANDING, -hy, hx, -hy, DECK_Z)
    # The stairs: bands A (next to the tower) and B (outside it), flights along x between
    # landings at each end; flight 1 in B going +x from the ground, then A -x, B +x, A -x.
    ya1, ya0 = -hy, -hy - STAIR_W
    yb1, yb0 = ya0, ya0 - STAIR_W
    rise = DECK_Z / FLIGHTS
    xl, xr = -hx + LANDING, hx - LANDING
    for f in range(FLIGHTS):
        z0, z1 = f * rise, (f + 1) * rise
        band = (yb0, yb1) if f % 2 == 0 else (ya0, ya1)
        x_from, x_to = (xl, xr) if f % 2 == 0 else (xr, xl)
        flight(steps, ramp, x_from, x_to, band[0], band[1], z0, z1)
        if f < FLIGHTS - 1:                                   # the landing at its top
            lx0, lx1 = (xr, hx) if f % 2 == 0 else (-hx, xl)
            deck.box(lx0, yb0, z1 - 0.12, lx1, ya1, z1, "tbnsew", tile=1.22)
            for x in (lx0 + LEG / 2, lx1 - LEG / 2):          # its posts
                timber.box(x - 0.08, yb0 + 0.02, -SINK, x + 0.08, yb0 + 0.18, z1 - 0.12, "nsew")
            rail(timber, lx0, yb0, lx1, yb0, z1)              # outside
            rail(timber, hx if f % 2 == 0 else -hx, yb0, hx if f % 2 == 0 else -hx, ya1, z1)   # end
            rail(timber, lx0, ya1, lx1, ya1, z1)              # against the tower
        # Rails along the flight, sloping with it: outside (band B's outer edge) and between
        # the bands.
        for y in ((yb0, ya0) if band[0] == yb0 else (ya0,)):
            sloped_rail(timber, ramp, x_from, x_to, y, z0, z1)
    deck.box(-hx, ya0, DECK_Z - 0.12, -hx + LANDING, ya1, DECK_Z, "tbnsew", tile=1.22)   # top landing
    rail(timber, -hx, ya0, -hx, ya1, DECK_Z)
    rail(timber, -hx, ya0, -hx + LANDING, ya0, DECK_Z)
    # The cable: from over the door to the post at the berm.
    a = (0.0, sy1 + 0.1, DECK_Z + DOOR_H + CABLE_UP)
    b = (0.0, length, CABLE_END)
    steel.tube(a, b, 0.015, steps=6)
    steel.box(-0.25, sy1, a[2] - 0.05, 0.25, sy1 + 0.2, a[2] + 0.05, "tbnsew")       # its anchor
    timber.box(-0.18, length, -SINK, 0.18, length + 0.36, CABLE_END + 0.4, "tbnsew")  # the post
    # The berm: a mound under the cable's last stretch, its top toward the post.
    n = 16
    yc = length - BERM_L / 2 - 0.5
    grid = {}
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = -1 + 2 * i / n, -1 + 2 * j / n
            r = min(1.0, math.hypot(u, v))
            zz = BERM_H * (math.cos(r * math.pi / 2) ** 1.5) - 0.1
            grid[i, j] = earth.vert((u * BERM_W / 2 * 1.3, yc + v * BERM_L / 2 * 1.3, zz), (0, 0, 1),
                                    (u * BERM_W / 4, v * BERM_L / 4))
    for i in range(n):
        for j in range(n):
            earth.quad(grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1])
    built = {"timber": ("timber", True, timber), "fuselage": ("plywood", True, ply),
             "deck": ("deck", True, deck), "steps": ("timber", False, steps), "ramps": (None, True, ramp),
             "cable": ("steel", False, steel), "berm": ("earth", True, earth)}
    # The ride: the platform's path. It starts as the floor of the doorway, inside the shed;
    # the rider drops DROP as he goes out, then the harness has him, his feet HARNESS under the
    # cable, down to the berm's top.
    cz = lambda y: a[2] + (b[2] - a[2]) * (y - a[1]) / (b[1] - a[1])
    start = (0.0, sy1 - 0.6, DECK_Z + RIDE_RAISE)          # just over the deck, so he stands on it
    out_y = sy1 + 1.2
    caught = (0.0, out_y, cz(out_y) - HARNESS)
    end_y = yc + BERM_L / 2 - 1.0
    berm_top = BERM_H * (math.cos(min(1, abs(end_y - yc) / (BERM_L / 2 * 1.3)) * math.pi / 2) ** 1.5) - 0.1
    end = (0.0, end_y, max(berm_top, cz(end_y) - HARNESS))
    # edge: the deck's edge outside the door, ahead of the start (the platform slides him past it
    # before it drops).
    return built, {"start": start, "caught": caught, "end": end, "berm": (0.0, yc, BERM_H),
                   "edge": (0.0, hy, DECK_Z)}


# The ride's platform round its origin (its top, at the path's start): the doorway's width, from
# the door back RIDE_BACK into the shed, so where he stands to use the door he's on it.
RIDE_X, RIDE_BACK, RIDE_FRONT = 0.55, 1.4, 0.6
RIDE_RAISE = 0.05


RIDE_WALL = 1.0                 # walls at its front and sides, so he can't slide off on the ride


def ride_platform():
    """The floor, and walls RIDE_WALL high at its front (in the doorway) and sides (inside the
    door's jambs), all invisible; he steps on from the back, inside the shed (the author fell off
    halfway down, 2026-11-30)."""
    m = c130.Mesh()
    m.box(-RIDE_X, -RIDE_BACK, -0.1, RIDE_X, RIDE_FRONT, 0.0, "tbnsew")
    w = 0.04
    m.box(-RIDE_X, RIDE_FRONT - w, 0.0, RIDE_X, RIDE_FRONT, RIDE_WALL, "tbnsew")
    for sx in (-RIDE_X, RIDE_X - w):
        m.box(sx, -RIDE_BACK, 0.0, sx + w, RIDE_FRONT, RIDE_WALL, "tbnsew")
    return {"platform": (None, True, m)}


SHOULDER = 1.85                 # his shoulders over his feet, in power armor: where the risers end
TROLLEY_PARK = 0.45             # the trolley waits on the cable this far past the anchor's start


def cable_ends(length):
    """The cable's two ends (make the same as parts())."""
    sy1 = TOWER_Y / 2 - 0.3
    return (0.0, sy1 + 0.1, DECK_Z + DOOR_H + CABLE_UP), (0.0, length, CABLE_END)


def obox(m, f, x0, x1, a0, a1, u0, u1):
    """A box in a tilted frame: f(x, along, up) gives a point; faces' normals from the corners."""
    c = {(i, j, k): f((x0, x1)[i], (a0, a1)[j], (u0, u1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    mid = [sum(p[n] for p in c.values()) / 8 for n in range(3)]
    for quad in (((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
                 ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
                 ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))):
        pts = [c[q] for q in quad]
        fc = [sum(p[n] for p in pts) / 4 for n in range(3)]
        nv = [fc[n] - mid[n] for n in range(3)]
        ln = math.sqrt(sum(v * v for v in nv)) or 1.0
        nv = tuple(v / ln for v in nv)
        m.quad(*[m.vert(p, nv, (p[1] / 0.2, p[2] / 0.2)) for p in pts])


def trolley(length):
    """The trolley that rides the cable (the author, 2026-11-30: next after the ride), round its
    origin on the cable: two grooved wheels on top of the cable between steel side plates, their
    axles through them, and a shackle under it all for the risers. Tilted with the cable, so the
    script slides it along without turning it. No collision. Returns (parts, the shackle's bottom,
    in the model's frame, where the risers hang from)."""
    a, b = cable_ends(length)
    dy, dz = b[1] - a[1], b[2] - a[2]
    ln = math.hypot(dy, dz)
    t = (dy / ln, dz / ln)                       # along the cable, down it
    n = (-t[1], t[0])                            # square to it, up
    f = lambda x, al, up: (x, al * t[0] + up * n[0], al * t[1] + up * n[1])
    m = c130.Mesh()
    R = 0.055                                    # wheel radius; the cable's is 0.015
    for al in (-0.1, 0.1):
        m.tube(f(-0.02, al, 0.015 + R), f(0.02, al, 0.015 + R), R, steps=14, caps=True)       # wheel
        m.tube(f(-0.045, al, 0.015 + R), f(0.045, al, 0.015 + R), 0.012, steps=8, caps=True)   # axle
    for x0, x1 in ((-0.033, -0.025), (0.025, 0.033)):
        obox(m, f, x0, x1, -0.18, 0.18, -0.13, 0.11)                                         # plates
    m.tube(f(-0.045, 0.0, -0.1), f(0.045, 0.0, -0.1), 0.014, steps=8, caps=True)              # the bolt
    obox(m, f, -0.018, 0.018, -0.03, 0.03, -0.21, -0.09)                                     # shackle
    return {"trolley": ("steel", False, m)}, f(0.0, 0.0, -0.21)


def risers(top):
    """The risers, round the same origin as the trolley (on the cable), hanging straight down
    from its shackle (top) to his shoulders, SHOULDER over his feet, which hang HARNESS under the
    cable; a little behind his middle, either side. Olive drab webbing (the C-130 harness's), one
    flat strap each, double-sided. No collision. Shown only once the harness has caught him."""
    m = c130.Mesh()
    W = 0.044
    for side in (-1, 1):
        p0 = top
        p1 = (side * 0.25, -0.12, -(HARNESS - SHOULDER))
        d = [p1[i] - p0[i] for i in range(3)]
        ln = math.sqrt(sum(v * v for v in d))
        d = [v / ln for v in d]
        w = (-d[2], 0.0, d[0])                   # across the strap, square to it
        wl = math.hypot(w[0], w[2])
        w = (w[0] / wl * W / 2, 0.0, w[2] / wl * W / 2)
        nrm = (0.0, 1.0, 0.0)
        q = [m.vert((p[0] + s * w[0], p[1], p[2] + s * w[2]), nrm, (u, (s + 1) / 2))
             for p, u in ((p0, 0.0), (p1, ln / 0.25)) for s in (-1, 1)]
        m.quad(q[0], q[1], q[3], q[2])
    return {"risers": ("harness", False, m)}


def door_slab():
    """The tower door's activator: an invisible slab across the doorway, just inside it, in the
    tower's frame (placed as the tower is). Its script disables it while the platform carries
    the rider out through it."""
    sy1 = TOWER_Y / 2 - 0.3
    m = c130.Mesh()
    m.box(-DOOR_W / 2, sy1 - md.PLY - 0.12, DECK_Z, DOOR_W / 2, sy1 - md.PLY - 0.02, DECK_Z + DOOR_H, "tbnsew")
    return {"activation": (None, True, m)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--length", type=float, default=60.0, help="the cable's run, metres")
    ap.add_argument("--install", help="the game's Data folder, to copy the files into")
    args = ap.parse_args()
    NifFile, NiShapeBuf, PynBufferTypes, _ = load_pynifly()
    from pyn.pynifly import BSXFlags, bhkPhysicsSystem
    from pyn.bhk_autounpack import CollisionShape, PhysicsProps
    from pyn.bhk_autopack import pack_shapes
    from pyn.nifconstants import HAVOC_SCALE_FACTOR, ShaderFlags1FO4, ShaderFlags2FO4
    pyn = (NifFile, NiShapeBuf, PynBufferTypes, BSXFlags, bhkPhysicsSystem, CollisionShape,
           PhysicsProps, pack_shapes, HAVOC_SCALE_FACTOR, ShaderFlags1FO4, ShaderFlags2FO4)
    out = out_dir(AREA)
    mod = out / "mod"
    mesh_dir, tex_dir = mod / "Meshes" / MOD_PATH, mod / "Textures" / MOD_PATH
    mesh_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)
    files = write_textures(tex_dir)
    tex = "textures\\" + MOD_PATH.replace("/", "\\")
    s = 1 / UNIT_M
    built, path = parts(args.length)
    nif = mesh_dir / "Tower34.nif"
    c130.write_nif(nif, "Tower34", built, s, tex, pyn, prefix="mock", materials=MATERIALS)
    ride = mesh_dir / "TowerRide.nif"
    c130.write_nif(ride, "TowerRide", ride_platform(), s, tex, pyn, prefix="mock", materials=MATERIALS,
                   keyframed=True)
    door = mesh_dir / "TowerDoor.nif"
    slab = door_slab()
    c130.write_nif(door, "TowerDoor", slab, s, tex, pyn, prefix="mock", materials=MATERIALS)
    tparts, shackle = trolley(args.length)
    tnif = mesh_dir / "TowerTrolley.nif"
    c130.write_nif(tnif, "TowerTrolley", tparts, s, tex, pyn, prefix="mock", materials=MATERIALS)
    rparts = risers(shackle)
    rnif = mesh_dir / "TowerRisers.nif"
    ctex = "textures\\" + c130.MOD_PATH.replace("/", "\\")            # the C-130's harness webbing
    c130.write_nif(rnif, "TowerRisers", rparts, s, ctex, pyn)
    files += [nif, ride, door, tnif, rnif]
    ca, cb = cable_ends(args.length)
    park_y = ca[1] + TROLLEY_PARK
    park = (0.0, park_y, ca[2] + (cb[2] - ca[2]) * (park_y - ca[1]) / (cb[1] - ca[1]))

    def mbounds(parts_):
        v = np.array([p for _, _, m in parts_.values() for p in m.verts]) * s
        return [int(math.floor(c)) for c in v.min(axis=0)] + [int(math.ceil(c)) for c in v.max(axis=0)]
    dv = np.array(slab["activation"][2].verts) * s
    door_bounds = [int(math.floor(v)) for v in dv.min(axis=0)] + [int(math.ceil(v)) for v in dv.max(axis=0)]
    allv = np.array([v for _, _, m in built.values() for v in m.verts]) * s
    bounds = [int(math.floor(v)) for v in allv.min(axis=0)] + [int(math.ceil(v)) for v in allv.max(axis=0)]
    info = {"note": "Tower34.nif at the ground, heading as given; the ride's points are model "
                    "coordinates in game units (TowerRide.nif's origin is its top)",
            "nif": f"{MOD_PATH}/Tower34.nif".replace("/", "\\"), "bounds": bounds,
            "ride_nif": f"{MOD_PATH}/TowerRide.nif".replace("/", "\\"),
            "ride_bounds": [round(-RIDE_X * s), round(-RIDE_BACK * s), -8, round(RIDE_X * s), round(RIDE_FRONT * s), round(RIDE_WALL * s)],
            "ride_area": [RIDE_X * s, RIDE_BACK * s, RIDE_FRONT * s], "length_m": args.length,
            "door_nif": f"{MOD_PATH}/TowerDoor.nif".replace("/", "\\"), "door_bounds": door_bounds,
            "trolley_nif": f"{MOD_PATH}/TowerTrolley.nif".replace("/", "\\"), "trolley_bounds": mbounds(tparts),
            "risers_nif": f"{MOD_PATH}/TowerRisers.nif".replace("/", "\\"), "risers_bounds": mbounds(rparts),
            "trolley_park": [round(c * s, 1) for c in park], "harness": round(HARNESS * s, 1),
            "path": {k: [round(c * s, 1) for c in v] for k, v in path.items()}}
    (out / "tower.json").write_text(json.dumps(info, indent=1))
    tris = sum(len(m.tris) for _, _, m in built.values())
    print(f"Tower34.nif: {tris} triangles, bounds {bounds}; deck {DECK_Z:.2f} m; cable {args.length} m")
    print(f"  ride: start {path['start']}, caught {tuple(round(c, 2) for c in path['caught'])}, "
          f"end {tuple(round(c, 2) for c in path['end'])}")
    if args.install:
        data = Path(args.install)
        for f in files:
            dest = data / f.relative_to(mod)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
        print(f"  installed {len(files)} files under {data}")


if __name__ == "__main__":
    main()
