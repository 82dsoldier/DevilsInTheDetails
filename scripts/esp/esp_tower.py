"""Jump school's 34-foot tower into the plugin (make_tower.py; DESIGN.md, "The 34-foot tower"):
on the East Ramp past the mock door's pit, its cable running along the ramp parallel to jump
school's wall, away from the pit.

  - DevilsTower34 (STAT, Tower34.nif) and its reference: the tower, the stairs, the cable, the
    berm.
  - The door, DevilsTowerDoorExit ("Tower Door", prompt "Step Out"; TowerDoor.nif, an invisible
    slab across the doorway; script DevilsTowerDoor), placed as the tower is.
  - The ride, DevilsTowerRide (TowerRide.nif, an invisible platform, no prompt), persistent, at
    the doorway's floor; three XMarkerHeadings for its path (start, caught, end), persistent.
  - The yell, DevilsTowerYell (a message: his name and roster number), owned by
    DevilsJumpSchoolTalk, which gets a Player alias for the name (the script fills it).

TOWER_OUT and TOWER_ALONG place the tower's foot in jump school's frame (metres out from its
door wall, and along it from the mock door's pit centre); the cable runs along +x of that frame.

    python esp_tower.py in.esp out.esp
"""
import json, math, struct, sys
from esplib import *
from landh import load_heights, height_at

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42                  # DevilsC130DoorFrame: header, MODT and DNAM to copy
JUMP_DOOR_ACTI = 0x01005535            # MODT and PNAM to copy
XMARKER_HEADING = 0x00000034
PLAYER_REF = 0x00000014
MOCK = "C:/source/repos/BraggMap/out/hanscom/mockdoor.json"
TOWER = "C:/source/repos/BraggMap/out/hanscom/tower.json"
PAVING_OFFSET = 10.0
CELL = 4096.0
UNIT_M = 0.0142875
TOWER_OUT, TOWER_ALONG = 31.0, -4.0    # the pit's centre is 17 m out, its far kerb 22 m
ROSTER = "B325"                        # Nate's roster number (one of the author's examples)

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsTower34" not in by_edid, "already done"
tsub = dict(sublist(recs[TEMPLATE].body()))
jd = dict(sublist(recs[JUMP_DOOR_ACTI].body()))
talk = by_edid["DevilsJumpSchoolTalk"]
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


group = lambda label: [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label][0]


def ws(t):
    t = t.encode()
    return struct.pack("<H", len(t)) + t


def prop_obj(name, fid, alias=-1):
    return ws(name) + struct.pack("<BB", 1, 1) + struct.pack("<HhI", 0, alias, fid)


# --- Where --------------------------------------------------------------------------------------
mock, tw = json.load(open(MOCK)), json.load(open(TOWER))
px, py = mock["position"]
h = math.radians(mock["heading"])
out_n, wall = (math.sin(h), math.cos(h)), (math.cos(h), -math.sin(h))
d_out, d_along = (TOWER_OUT - 17.0) / UNIT_M, TOWER_ALONG / UNIT_M
X = px + out_n[0] * d_out + wall[0] * d_along
Y = py + out_n[1] * d_out + wall[1] * d_along
t = h + math.pi / 2                    # the tower's +y (the cable) along the wall's +x


def world(mx, my):
    return X + mx * math.cos(t) + my * math.sin(t), Y - mx * math.sin(t) + my * math.cos(t)


hs = load_heights(top, HANSCOM)
foot = [height_at(hs, *world(mx, my)) for mx in (-280, 280) for my in (-320, 290)]
Z = min(foot) + PAVING_OFFSET
far = height_at(hs, *world(0, tw["path"]["end"][1])) + PAVING_OFFSET
data = lambda x, y, zz, rz=t: struct.pack("<6f", x, y, zz, 0, 0, rz)

g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]


def temp_group(x, y):
    cx, cy = int(x // CELL), int(y // CELL)
    cell = None
    for n, sib, idx, par in walk(top):
        if isinstance(n, Rec) and n.type == "CELL" and any(
                p.gtype == 1 and struct.unpack("<I", p.label)[0] == HANSCOM for p in par):
            d = dict(sublist(n.body()))
            if b"XCLC" in d and struct.unpack_from("<ii", d[b"XCLC"]) == (cx, cy):
                cell = n
    grp = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 6
           and struct.unpack("<I", n.label)[0] == cell.fid][0]
    temp = [k for k in grp.kids if isinstance(k, Group) and k.gtype == 9]
    if not temp:
        hdr = bytearray(grp.hdr)
        struct.pack_into("<i", hdr, 12, 9)
        temp = [Group(bytes(hdr), [])]
        grp.kids.append(temp[0])
    return temp[0], (cx, cy)


# --- The tower ----------------------------------------------------------------------------------
stat = new_rec("STAT", new_fid(), [(b"EDID", z("DevilsTower34")), (b"OBND", struct.pack("<6h", *tw["bounds"])),
                                   (b"MODL", z(tw["nif"])), (b"MODT", tsub[b"MODT"]), (b"DNAM", tsub[b"DNAM"])])
group(b"STAT").kids.append(stat)
tg, cell_xy = temp_group(X, Y)
tower_ref = new_rec("REFR", new_fid(), [(b"NAME", fid4(stat.fid)), (b"DATA", data(X, Y, Z))])
tg.kids.append(tower_ref)

# --- The ride's path and platform (persistent: the script points at them) -----------------------
markers = {}
for k in ("start", "caught", "end"):
    mx, my, mz = tw["path"][k]
    wx, wy = world(mx, my)
    r = new_rec("REFR", new_fid(), [(b"EDID", z(f"DevilsTowerRide{k.capitalize()}")), (b"NAME", fid4(XMARKER_HEADING)),
                                    (b"DATA", data(wx, wy, Z + mz))], 0x400)
    g8.kids.append(r)
    markers[k] = r
ride = new_rec("ACTI", new_fid(), [(b"EDID", z("DevilsTowerRide")), (b"OBND", struct.pack("<6h", *tw["ride_bounds"])),
                                   (b"MODL", z(tw["ride_nif"])), (b"MODT", jd[b"MODT"]), (b"FNAM", b"\x00\x00")])
group(b"ACTI").kids.append(ride)
sx, sy, sz = tw["path"]["start"]
ride_ref = new_rec("REFR", new_fid(), [(b"NAME", fid4(ride.fid)), (b"DATA", data(*world(sx, sy), Z + sz))], 0x400)
g8.kids.append(ride_ref)

# --- The yell: a message owned by the talk quest, which gets a Player alias -------------------------
ts = sublist(talk.body())
ts = [(tt, fid4(2) if tt == b"ANAM" else v) for tt, v in ts]
ts += [(b"ALST", fid4(1)), (b"ALID", z("Player")), (b"FNAM", fid4(0)), (b"ALFR", fid4(PLAYER_REF)),
       (b"VTCK", fid4(0)), (b"ALED", b"")]
talk.set_body(pack_subs(ts))
yell = new_rec("MESG", new_fid(), [(b"EDID", z("DevilsTowerYell")),
                                   (b"DESC", z(f'You: "<Alias=Player>! Roster number {ROSTER}!"')),
                                   (b"INAM", fid4(0)), (b"QNAM", fid4(talk.fid)), (b"DNAM", fid4(0)),
                                   (b"TNAM", fid4(3))])
group(b"MESG").kids.append(yell)

# --- The door ---------------------------------------------------------------------------------------
vm = (struct.pack("<hhH", 6, 2, 1) + ws("DevilsTowerDoor") + b"\x00" + struct.pack("<H", 7)
      + prop_obj("CaughtMarker", markers["caught"].fid) + prop_obj("EndMarker", markers["end"].fid)
      + prop_obj("Platform", ride_ref.fid) + prop_obj("PlayerAlias", talk.fid, 1)
      + prop_obj("StartMarker", markers["start"].fid) + prop_obj("YellMessage", yell.fid)
      + ws("RideSpeed") + struct.pack("<BB", 4, 1) + struct.pack("<f", 420.0))
door = new_rec("ACTI", new_fid(), [(b"EDID", z("DevilsTowerDoorExit")), (b"VMAD", vm),
                                   (b"OBND", struct.pack("<6h", *tw["door_bounds"])), (b"FULL", z("Tower Door")),
                                   (b"MODL", z(tw["door_nif"])), (b"MODT", jd[b"MODT"]), (b"PNAM", jd[b"PNAM"]),
                                   (b"ATTX", z("Step Out")), (b"FNAM", b"\x00\x00")])
group(b"ACTI").kids.append(door)
door_ref = new_rec("REFR", new_fid(), [(b"NAME", fid4(door.fid)), (b"DATA", data(X, Y, Z))], 0x400)
g8.kids.append(door_ref)

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"tower {stat.fid:08X} ref {tower_ref.fid:08X} in cell {cell_xy} at {X:.0f}, {Y:.0f}, {Z:.0f}, heading "
      f"{math.degrees(t):.1f}; ground at the berm end {far:.0f} ({far - Z:+.0f} from the foot)")
print(f"  door {door.fid:08X} ref {door_ref.fid:08X}; ride {ride.fid:08X} ref {ride_ref.fid:08X}; "
      f"markers {', '.join(f'{k} {r.fid:08X}' for k, r in markers.items())}; yell {yell.fid:08X}")
