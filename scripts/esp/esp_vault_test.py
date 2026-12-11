"""The Hanscom vault, first test build (VAULT_HANSCOM.md, "The room plan"): the gear door, the entry
hall and Corporal Snuffy, to try out what the plan says to try first: opening the gear door with the
Pip-Boy, and an interior the size of a vault for navmesh.

  - a new interior cell DevilsHanscomVault ("Command Post Vault"), lit as Vault 114, laid out in
    Vault 114's own frame so its pieces can be copied as they stand
  - from Vault 114 (Park Street), unchanged: the gear door room, the gear door, its stairs and gate,
    the outer frame, the collision across the closed door, the Pip-Boy console and the furniture the
    player stands in to plug in, the inner console, the klaxons and the room's lights
  - the console its own base (DevilsVaultConsole, vanilla's model) with our script (DevilsVaultConsole:
    plug in, press, the door rolls; open for good)
  - outside the door, a bare concrete passage (vanilla's BldConc kit, as Vault 75's basement), the
    stairs down to it, and a door at its far end: the way out to Hanscom
  - inside, the entry hall from the vault kit (VltRmRes): one row four tiles wide across the gear
    room's opening, then two wide for three more, closed at the far end (the common room comes next)
  - a load door on the command post's east face (the five-storey block southwest of the recruiting
    station), linked to the passage's
  - Corporal Snuffy (DevilsSnuffy, a vanilla Mr. Handy, unaggressive, essential), in the entry hall
    facing the gear door, and his talk (DevilsVaultTalk): a greeting and four choices, placeholders

Writes his lines' silent voice list (out/voice/lines_vault.json) and adds the quest to the SEQ file.
Then make_silent_voice.py --install. Add his base to esp_restore_npcs.py's BASES. The navmesh is the
author's, in the Creation Kit (then esp_take_navmesh.py).

    python esp_vault_test.py in.esp out.esp
"""
import json, math, struct, sys
from pathlib import Path
from esplib import *
import vmadlib
from esmcells import interior
from esmrec import esm_body
from esmscan import records
from landh import load_heights, height_at

HANSCOM = 0x0100A22E
V114 = 0x000428E4
ROOM_REF = 0x000B1BB0                   # Vault 114's VltGearDoorRoom01: our frame
COPY = {0x000B1BB0: "room", 0x000B25D1: "door", 0x000BA406: "stairs", 0x000B32C7: "frame",
        0x000BA40C: "gate", 0x00145DA1: "console", 0x00145DA2: "plugin", 0x00178F07: "collision",
        0x000634E5: "inner console", 0x0013B74C: "klaxon", 0x0013B74D: "klaxon", 0x0013B74E: "klaxon",
        0x0013B74F: "klaxon"}
LIGHT_BOX = (-40, 1300, -1100, 600, -200, 700)      # Vault 114's lights in this, in our frame: copied
CONSOLE_BASE = 0x00145D93               # VaultDoorConsole01
COOL_LIGHT_REF = 0x001A8439             # a Vault 114 defaultLightCool01NS, for the hall's lights
WARM_LIGHT_REF = 0x000B6E1E             # a Vault 114 defaultLightWarm01NS, for the passage's
KLAXON_SOUND = 0x00038A0E               # OBJKlaxon2DLP
MR_HANDY = 0x00157C5F                   # EncMrHandy
TEMPLATE = 0x01012D1B                   # DevilsRecruiting: a record header to copy
NEUTRAL = 0x000D755D
GET_IS_ID, GET_IS_ALIAS_REF = 72, 566
REQUIRES_ACTIVATION = 0x0008

# the vault kit
FLOOR_CEILING, WALL_FRONT, COR_IN_R, COR_OUT = 0x00049235, 0x00049236, 0x00049230, 0x0004922F
# the concrete kit: floor, ceiling (224 up), walls on the piece's -x edge (512 and 256 tall)
CONC_FLOOR, CONC_CEIL, CONC_WALL_BG, CONC_WALL_SM = 0x00067A40, 0x00067A2A, 0x00067994, 0x00067AA6
DOOR_IN, DOOR_OUT = 0x00022785, 0x0002278E     # UtilMetalDoorLoad01, UtilMetalDbDoorLoad01

# Our frame: the gear room's. The door is at +x, the vault at -x; the room is open on its x = 0
# side, four tiles wide (y -768..256), 230 high, made for vault rooms to join.
HALL = [(-128, y) for y in (-640, -384, -128, 128)] + [(x, y) for x in (-384, -640, -896) for y in (-128, 128)]
# (the gear door's walkway is centred on y = 0, 372 wide, and reaches 389 into the vault: the
# narrow part is centred on it)
OPEN_EAST = {(-128, y) for y in (-640, -384, -128, 128)}   # onto the gear room
PASSAGE_FLOOR = -136.0                  # the foot of the stairs outside the door
PASSAGE_COLS, PASSAGE_ROWS = (1152, 1408, 1664, 1920), (-384, -128, 128)
PASSAGE_CEILING = 520.0                 # just over the outer frame's top (512)
PASSAGE_DOOR = (2025.0, -128.0)         # on the end wall (x 2032), facing back down the passage
SNUFFY_AT = (-600.0, 0.0, 0.0, 90.0)    # in the hall, past the walkway's end, facing the door

# The command post's east face (OSM's footprint, as make_hanscom_buildings.py builds it)
FACE_A, FACE_B = (23624.0, -24689.0), (23306.0, -26570.0)

VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_vault.json")
SEQ = Path("C:/source/repos/BraggMap/out/voice/mod/SEQ/DevilsInTheDetails.seq")

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsHanscomVault" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)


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


def new_group(label, gtype):
    global added
    hdr = bytearray(24)
    hdr[0:4] = b"GRUP"
    hdr[8:12] = label if isinstance(label, bytes) else struct.pack("<I", label)
    struct.pack_into("<i", hdr, 12, gtype)
    added += 1
    return Group(bytes(hdr), [])


def top_group(label):
    g = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if g:
        return g[0]
    g = new_group(label, 0)
    top.append(g)                       # esp_group_order.py puts it in its place
    return g


# --- Vault 114 ------------------------------------------------------------------------------------
v114 = {f: sublist(b) for c, _, t, f, b in interior() if c == V114 and t == "REFR"}
room = dict(v114[ROOM_REF])
GX, GY, GZ, _, _, GRZ = struct.unpack_from("<6f", room[b"DATA"])
cs, sn = math.cos(GRZ), math.sin(GRZ)


def world(lx, ly, lz=0.0, lrz=0.0):
    """Our frame (the gear room's) to Vault 114's, where the cell is laid out; lrz in degrees."""
    return (GX + lx * cs + ly * sn, GY - lx * sn + ly * cs, GZ + lz, 0.0, 0.0, GRZ + math.radians(lrz))


def local(x, y):
    dx, dy = x - GX, y - GY
    return dx * cs - dy * sn, dx * sn + dy * cs


# --- The cell -------------------------------------------------------------------------------------
_, cb = esm_body("CELL", V114)
light = dict(sublist(cb))
cell_fid = new_fid()
cell_subs = [(b"EDID", z("DevilsHanscomVault")), (b"FULL", z("Command Post Vault")), (b"DATA", light[b"DATA"])]
for t in (b"XCLL", b"LTMP", b"XCLW", b"XCIM", b"XCMO", b"XCAS"):
    if t in light:
        cell_subs.append((t, light[t]))
cell = new_rec("CELL", cell_fid, cell_subs)
persist, temp = new_group(cell_fid, 8), new_group(cell_fid, 9)
children = new_group(cell_fid, 6)
children.kids = [persist, temp]
cells = top_group(b"CELL")
idx = cell_fid & 0xFFFFFF
blk = [g for g in cells.kids if g.gtype == 2 and struct.unpack("<i", g.label)[0] == idx % 10]
if not blk:
    blk = [new_group(struct.pack("<i", idx % 10), 2)]
    cells.kids.append(blk[0])
sub = [g for g in blk[0].kids if isinstance(g, Group) and g.gtype == 3 and struct.unpack("<i", g.label)[0] == (idx // 10) % 10]
if not sub:
    sub = [new_group(struct.pack("<i", (idx // 10) % 10), 3)]
    blk[0].kids.append(sub[0])
sub[0].kids += [cell, children]


def ref(base, data, extra=(), persistent=False, typ="REFR"):
    fid = new_fid()
    r = new_rec(typ, fid, [(b"NAME", fid4(base))] + list(extra) + [(b"DATA", struct.pack("<6f", *data))],
                0x400 if persistent else 0)
    (persist if persistent else temp).kids.append(r)
    return r


# --- Copied from Vault 114 --------------------------------------------------------------------------
KEEP = (b"XMSP", b"XRGD", b"XPRM", b"XTRI", b"XRDS", b"XLIG", b"XSCL", b"XRFG", b"XEMI", b"XLKR")
console_base = new_rec("ACTI", new_fid(), [(b"EDID", z("DevilsVaultConsole"))] + [
    (t, z("Vault Door Control") if t == b"FULL" else v) for t, v in sublist(esm_body("ACTI", CONSOLE_BASE)[1])
    if t not in (b"EDID", b"VMAD")])
top_group(b"ACTI").kids.append(console_base)

LIGH_BASES = {f for f, _, _ in records("LIGH")}
copied = {}
lights = []
for f, s in v114.items():
    d = dict(s)
    base = struct.unpack("<I", d[b"NAME"])[0]
    lx, ly = local(*struct.unpack_from("<2f", d[b"DATA"]))
    lz = struct.unpack_from("<f", d[b"DATA"], 8)[0] - GZ
    if f not in COPY:
        if base not in LIGH_BASES:
            continue
        x0, x1, y0, y1, z0, z1 = LIGHT_BOX
        if not (x0 < lx < x1 and y0 < ly < y1 and z0 < lz < z1):
            continue
    what = COPY.get(f, "light")
    persistent = what in ("door", "console", "plugin", "collision")
    if what == "console":
        base = console_base.fid
    extra = [(t, v) for t, v in s if t in KEEP and not (t == b"XLKR")]
    r = ref(base, struct.unpack("<6f", d[b"DATA"]), extra, persistent)
    copied[f] = r
    if what == "light":
        lights.append(r)
console, plugin, gear_door = copied[0x00145DA1], copied[0x00145DA2], copied[0x000B25D1]
collision = copied[0x00178F07]
props = [["PlugIn", 1, 1, struct.pack("<HhI", 0, -1, plugin.fid)],
         ["GearDoor", 1, 1, struct.pack("<HhI", 0, -1, gear_door.fid)],
         ["DoorCollision", 1, 1, struct.pack("<HhI", 0, -1, collision.fid)],
         ["Klaxon", 1, 1, struct.pack("<HhI", 0, -1, KLAXON_SOUND)]]
cs_ = sublist(console.body())
console.set_body(pack_subs([(b"VMAD", vmadlib.build(6, 2, [["DevilsVaultConsole", 0, props]], b""))] + cs_))

# --- The entry hall: the vault kit, tile by tile -----------------------------------------------------
DIRS = [(0, 1), (1, 0), (0, -1), (-1, 0)]          # N E S W; a piece turned k*90 points its N at DIRS[k]
tiles = set(HALL)
pieces = 0
for (tx, ty) in HALL:
    walls = [k for k, (dx, dy) in enumerate(DIRS)
             if (tx + 256 * dx, ty + 256 * dy) not in tiles and not (k == 1 and (tx, ty) in OPEN_EAST)]
    if not walls:
        base, k = FLOOR_CEILING, 0
    elif len(walls) == 1:
        base, k = WALL_FRONT, walls[0]
    elif len(walls) == 2 and (walls[0] + 1) % 4 == walls[1]:
        base, k = COR_IN_R, walls[0]
    elif len(walls) == 2 and (walls[1] + 1) % 4 == walls[0]:
        base, k = COR_IN_R, walls[1]
    else:
        raise SystemExit(f"tile {tx},{ty}: walls {walls} need a piece this tool doesn't place")
    ref(base, world(tx, ty, 0, 90 * k)); pieces += 1
    # an inside corner of the room's outline (both sides open, the diagonal not): the corner trim
    for k in range(4):
        a, b = DIRS[(k + 3) % 4], DIRS[k]            # W and N for k = 0: the piece's NW corner
        if (tx, ty) in OPEN_EAST and k in (1, 2):    # the gear room's side: no corner
            continue
        if (k + 3) % 4 not in walls and k not in walls and (tx + 256 * (a[0] + b[0]), ty + 256 * (a[1] + b[1])) not in tiles:
            ref(COR_OUT, world(tx, ty, 0, 90 * k)); pieces += 1

# the hall's lights, from Vault 114's cool light
lsub = dict(v114[COOL_LIGHT_REF])
lbase = struct.unpack("<I", lsub[b"NAME"])[0]
for (lx, ly) in ((-128, -512), (-560, 0), (-896, 0)):
    ref(lbase, world(lx, ly, 190), [(t, lsub[t]) for t in (b"XRDS", b"XLIG") if t in lsub])

# --- The passage outside the door: bare concrete -----------------------------------------------------
F = PASSAGE_FLOOR
for cx in PASSAGE_COLS:
    for cy in PASSAGE_ROWS:
        ref(CONC_FLOOR, world(cx, cy, F)); ref(CONC_CEIL, world(cx, cy, PASSAGE_CEILING - 224)); pieces += 2
    for cy, rot in ((PASSAGE_ROWS[-1], 90), (PASSAGE_ROWS[0], 270)):      # the long walls, north and south
        ref(CONC_WALL_BG, world(cx, cy, F, rot)); ref(CONC_WALL_SM, world(cx, cy, F + 512, rot)); pieces += 2
for cy in PASSAGE_ROWS:                                                     # the end wall
    ref(CONC_WALL_BG, world(PASSAGE_COLS[-1], cy, F, 180)); ref(CONC_WALL_SM, world(PASSAGE_COLS[-1], cy, F + 512, 180))
    pieces += 2
wsub = dict(v114[WARM_LIGHT_REF])
wbase = struct.unpack("<I", wsub[b"NAME"])[0]
for lx in (1450, 1850):
    ref(wbase, world(lx, -128, F + 380), [(t, wsub[t]) for t in (b"XRDS", b"XLIG") if t in wsub])

# --- The doors: the passage's end and the command post's east face ------------------------------------
xtel = lambda f, pos: struct.pack("<I6fII", f, *pos, 0, 0)
in_fid, out_fid = new_fid(), new_fid()
ax, ay = FACE_A
bx, by = FACE_B
L = math.hypot(bx - ax, by - ay)
dx_, dy_ = (bx - ax) / L, (by - ay) / L
nx, ny = -dy_, dx_                                   # outward (east): the footprint's centre is west
if nx < 0:
    nx, ny = -nx, -ny
mx, my = (ax + bx) / 2, (ay + by) / 2
hs = load_heights(top, HANSCOM)
gz = max(height_at(hs, mx + nx * s, my + ny * s) for s in (10, 60, 120, 200))
door_out_pos = (mx + nx * 7, my + ny * 7, gz, 0.0, 0.0, math.atan2(-nx, -ny))
outside_mark = (mx + nx * 170, my + ny * 170, gz + 8, 0.0, 0.0, math.atan2(nx, ny))
door_in_pos = world(PASSAGE_DOOR[0], PASSAGE_DOOR[1], F, 90)
inside_mark = world(PASSAGE_DOOR[0] - 170, PASSAGE_DOOR[1], F + 8, 270)

r_in = new_rec("REFR", in_fid, [(b"NAME", fid4(DOOR_IN)), (b"XTEL", xtel(out_fid, outside_mark)),
                                (b"DATA", struct.pack("<6f", *door_in_pos))], 0x400)
persist.kids.append(r_in)
r_out = new_rec("REFR", out_fid, [(b"NAME", fid4(DOOR_OUT)), (b"XTEL", xtel(in_fid, inside_mark)),
                                  (b"DATA", struct.pack("<6f", *door_out_pos))], 0x400)
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
[k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0].kids.append(r_out)

# --- Corporal Snuffy --------------------------------------------------------------------------------
s = sublist(esm_body("NPC_", MR_HANDY)[1])
npc_subs, k = [], 0
while k < len(s):
    t, v = s[k]
    if t == b"EDID":
        v = z("DevilsSnuffy")
    elif t == b"SNAM":                       # RobotFaction: no
        k += 1; continue
    elif t == b"ACBS":
        v = bytearray(v); struct.pack_into("<I", v, 0, struct.unpack_from("<I", v)[0] | 0x02 | 0x20); v = bytes(v)
    elif t == b"AIDT":
        v = bytes([0, 2]) + v[2:]            # unaggressive, average confidence
    elif t == b"OBTE":                       # one look, not the random ones: the first of the list
        end = [i for i in range(k, len(s)) if s[i][0] == b"STOP"][0]
        block = s[k + 1:end]
        first = block[:[i for i, (tt, _) in enumerate(block) if tt == b"OBTS"][0] + 1]
        npc_subs += [(b"OBTE", struct.pack("<I", 1))] + [(tt, z("Default") if tt == b"FULL" else vv) for tt, vv in first]
        npc_subs.append((b"STOP", b""))
        k = end + 1
        continue
    elif t == b"FULL":
        v = z("Corporal Snuffy")
    npc_subs.append((t, v))
    k += 1
npc = new_rec("NPC_", new_fid(), npc_subs)
top_group(b"NPC_").kids.append(npc)
snuffy = ref(npc.fid, world(*SNUFFY_AT[:3], SNUFFY_AT[3]), persistent=True, typ="ACHR")

# --- His talk ---------------------------------------------------------------------------------------
lines = []
quest_fid = new_fid()
qchildren = new_group(quest_fid, 10)


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def info(responses, voice, conds=(), prompt=None, scene=None, flags=0):
    fid = new_fid()
    s_ = [(b"ENAM", struct.pack("<HH", flags, 0))]
    for n, text in enumerate(responses, 1):
        s_ += [trda(NEUTRAL, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s_ += list(conds)
    if prompt:
        s_.append((b"RNAM", z(prompt)))
    s_ += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s_.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s_)


def topic(infos, snam=b"SCEN", data="00021000"):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest_fid)),
                                 (b"DATA", bytes.fromhex(data)), (b"SNAM", snam),
                                 (b"TIFC", struct.pack("<I", len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    qchildren.kids += [dial, g]
    return fid


def scene(fid, name, choices):
    """As esp_tower_hat.py's: one phase, the speaker (alias 0), one player-dialogue action."""
    t_ = lambda k_, i: fid4(choices[k_][i]) if k_ in choices else fid4(0)
    s_ = [(b"EDID", z(name)), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
          (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(0)), (b"LNAM", fid4(0)),
          (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(0)),
          (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
          (b"PTOP", t_("pos", 0)), (b"NTOP", t_("neg", 0)), (b"NETO", t_("neu", 0)), (b"QTOP", t_("que", 0)),
          (b"NPOT", t_("pos", 1)), (b"NNGT", t_("neg", 1)), (b"NNUT", t_("neu", 1)), (b"NQUT", t_("que", 1)),
          (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest_fid)), (b"INAM", fid4(1)),
          (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]
    qchildren.kids.append(new_rec("SCEN", fid, s_))


talk = new_fid()
him = [ctda(GET_IS_ALIAS_REF, 0, 1.0)]
P, S = "player", "snuffy"
pos = topic([info(["At ease, Corporal."], P, prompt="At ease, Corporal.")])
pos_a = topic([info(["At ease. Yes. I'll have to look that one up."], S, him)])
neu = topic([info(["What is this place?"], P, prompt="What is this place?")])
neu_a = topic([info(["The leadership vault. Generals, colonels and senior NCOs, sixty-four of them, and nobody "
                     "under E-8. Except me, of course."], S, him, scene=talk)])
que = topic([info(["Who's in charge here?"], P, prompt="Who's in charge here?")])
que_a = topic([info(["That has been the question for two hundred and ten years. I take my orders from the NCO in "
                     "charge of housekeeping. They never did settle who that was."], S, him, scene=talk)])
neg = topic([info(["Later."], P, prompt="Later.")])
neg_a = topic([info(["I'll be here. I'm always here."], S, him)])
scene(talk, "DevilsVaultTalkScene", {"pos": (pos, pos_a), "neu": (neu, neu_a), "que": (que, que_a),
                                     "neg": (neg, neg_a)})
topic([info(["Corporal Snuffy, reporting for duty!",
             "Do excuse the trash. It's all bagged. Nobody ever told me where to take it."],
            S, [ctda(GET_IS_ID, npc.fid, 1.0)], scene=talk, flags=REQUIRES_ACTIVATION)],
      snam=b"GREE", data="00077400")

rd = dict(sublist(recs[TEMPLATE].body()))
quest = new_rec("QUST", quest_fid, [
    (b"EDID", z("DevilsVaultTalk")),
    (b"DNAM", rd[b"DNAM"]), (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b""),
    (b"ANAM", fid4(1)),
    (b"ALST", fid4(0)), (b"ALID", z("Snuffy")), (b"FNAM", fid4(0x200)), (b"ALUA", fid4(npc.fid)),
    (b"VTCK", fid4(0)), (b"ALED", b""),
])
top_group(b"QUST").kids += [quest, qchildren]

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": {S: ["RobotMrHandy"], P: ["PlayerVoiceMale01", "PlayerVoiceFemale01"]},
                             "lines": lines}, indent=1))
seq = SEQ.read_bytes()
if fid4(quest_fid) not in [seq[i:i + 4] for i in range(0, len(seq), 4)]:
    SEQ.write_bytes(seq + fid4(quest_fid))
print(f"cell DevilsHanscomVault {cell_fid:08X}: {len(copied)} pieces from Vault 114 ({len(lights)} lights), "
      f"{pieces} kit pieces; console {console.fid:08X} (base {console_base.fid:08X}), gear door {gear_door.fid:08X}; "
      f"doors {in_fid:08X} (passage) and {out_fid:08X} (command post, at {door_out_pos[0]:.0f}, {door_out_pos[1]:.0f}, "
      f"{gz:.0f}); DevilsSnuffy {npc.fid:08X}, ref {snuffy.fid:08X}; DevilsVaultTalk {quest_fid:08X}, {len(lines)} lines")
