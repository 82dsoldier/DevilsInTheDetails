"""The breach in Hanscom's south fence, first pass (DESIGN.md, "The fence breach, first pass";
the author, 2026-12-03): "Mending Fences", trust task 3.

  - Quest DevilsBreach, "Mending Fences" (start-game enabled, script DevilsBreach): stage 10
    (Brannock told him) shows objective 10, "Check the breach in the south fence"; stage 20 (the
    raid's over) objective 20, "Patch the breach with 10 junk items"; stage 30 (patched)
    completes it. Alias 0, the barrier, is both objectives' target.
  - The raid: three leveled raiders, aggressive, placed at three XMarkerHeadings in the gap (on
    the inside of the fence line, facing in) the first time Nate comes within RaidDistance of
    the barrier after stage 10. All dead is stage 20.
  - DevilsBreachBarrier (ACTI, vanilla's construction barrier, "Fence Breach", prompt "Patch")
    in the gap, script DevilsBreachPatch: after the raid, takes 10 junk items, enables the junk
    walls, disables itself, sets stage 30 and counts trust task 3.
  - Three junk walls across the gap (vanilla's, as the perimeter's patches), initially disabled.
  - DevilsJunk00.. (FLST): every Fallout4.esm misc item with components (not the shipments or
    the debug item), 25 to a list.
  - Brannock's greeting, once Nate's signed up and until he's told: the breach (DevilsTopicStage
    sets stage 10 and shows objective 10), then his After scene. First in his greetings.

The breach is found from the plugin: the widest gap between the posts on the south fence line
round esp_perimeter.py's BREACH.
Writes his line's silent voice list (out/voice/lines_breach.json); then make_silent_voice.py.

    python esp_breach.py in.esp out.esp
"""
import json, struct, sys
from pathlib import Path
from esplib import *
from esmscan import records
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
POST = 0x0019C91E                       # PreWarFenceChainLinkPost01
SOUTH_Y = -44980.0                      # the south fence line (esp_perimeter.py: y0, 128 in from the edge)
NEAR_X = (25000.0, 28000.0)             # round esp_perimeter.py's BREACH (26000 to 26800); buildings make other gaps
BARRIER_STAT = 0x000226CB               # ConstructionBarrier02Static: its model and bounds
WALLS = [0x000C3895, 0x000C3897, 0x000C3895]   # JunkWall02, 03, 02: about 250-280 long
XMARKER_HEADING = 0x00000034
RAIDERS = [0x000EFB8D, 0x001AF06A, 0x001AF069]  # LvlRaiderAggro1536, LvlRaiderMeleeAggro1536, LvlRaiderAutoAggro1536
INSIDE = 70.0                           # the spawn markers and barrier, this far inside the line
PER_LIST = 25
NEUTRAL, IRRITATED = 0x000D755D, 0x000C8670
GET_IS_ID, GET_GLOBAL, GET_STAGE_DONE = 72, 74, 59
REQUIRES_ACTIVATION = 0x0008
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_breach.json")
NAME = "Mending Fences"
LOG_10 = ("SSG Brannock says raiders keep walking in through a hole in the south fence, below the DRMO. "
          "Nobody's patched it. If I want the Devils to think I'm worth something, I should.")
LOG_20 = "Raiders came through the breach in the south fence, and I put them down. Now to patch it, before the next bunch."
LOG_30 = "I patched the breach in the south fence with junk. The Devils noticed."
OBJ_10 = "Check the breach in the south fence"
OBJ_20 = "Patch the breach with 10 junk items"
LINES = ["Hold up. There's a hole in the south fence, down below the DRMO, and raiders keep walking through it "
         "like it's a door.",
         "Nobody's patched it, 'cause nobody wants to give up their junk. You want the Devils to think you're "
         "worth feeding, go fix it."]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsBreach" not in by_edid, "already done"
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


def group(label, before=None):
    g = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if g:
        return g[0]
    global added
    hdr = bytearray(24)
    hdr[0:4], hdr[8:12] = b"GRUP", label
    g = Group(bytes(hdr), [])
    at = [i for i, n in enumerate(top) if isinstance(n, Group) and n.label == before]
    top.insert(at[0] if at else len(top), g)
    added += 1
    return g


prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
prop_arr = lambda name, fids: [name, 11, 1, vmadlib.obj_array(fids)]
vmad = lambda script, props: vmadlib.build(6, 2, [[script, 0, props]], b"")


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


# --- The gap ------------------------------------------------------------------------------------
posts = []
for r in recs.values():
    if r.type == "REFR":
        d = dict(sublist(r.body()))
        if struct.unpack("<I", d[b"NAME"])[0] == POST:
            x, y = struct.unpack_from("<2f", d[b"DATA"])
            if abs(y - SOUTH_Y) < 100 and NEAR_X[0] < x < NEAR_X[1]:
                posts.append((x, y))
posts.sort()
w, (a, b) = max((q[0] - p[0], (p, q)) for p, q in zip(posts, posts[1:]))
assert 600 < w < 1000, f"the widest gap on the south line is {w:.0f}"
hs = load_heights(top, HANSCOM)
ground = lambda x, y: height_at(hs, x, y)
line_y = lambda x: a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])

g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]


def ref(base, x, y, zz, rz=0.0, flags=0x400, extra=()):
    r = new_rec("REFR", new_fid(), [(b"NAME", fid4(base)), *extra, (b"DATA", struct.pack("<6f", x, y, zz, 0, 0, rz))],
                flags)
    g8.kids.append(r)
    return r


# Junk walls across the gap, initially disabled (0x800), each on the lower of its ends' ground.
walls = []
for k, base in enumerate(WALLS):
    cx = a[0] + w * (2 * k + 1) / (2 * len(WALLS))
    zz = min(ground(cx - 140, line_y(cx)), ground(cx + 140, line_y(cx)))
    walls.append(ref(base, cx, line_y(cx), zz, 0.0, 0x400 | 0x800))
# Where the raiders come in.
markers = []
for k in range(len(RAIDERS)):
    mx = a[0] + w * (k + 1) / (len(RAIDERS) + 1)
    my = line_y(mx) + INSIDE
    markers.append(ref(XMARKER_HEADING, mx, my, ground(mx, my) + 10, 0.0))

# --- The junk lists ------------------------------------------------------------------------------
junk = []
for fid, fl, body in records("MISC"):
    d = dict(sublist(body))
    e = d.get(b"EDID", b"").rstrip(b"\0").decode("latin1")
    if b"CVPA" in d and not e.lower().startswith(("shipment", "debug")):
        junk.append(fid)
flst_group = group(b"FLST", before=b"ARMA")
lists = []
for k in range(0, len(junk), PER_LIST):
    lst = new_rec("FLST", new_fid(), [(b"EDID", z(f"DevilsJunk{k // PER_LIST:02d}"))]
                  + [(b"LNAM", fid4(f)) for f in junk[k:k + PER_LIST]])
    flst_group.kids.append(lst)
    lists.append(lst.fid)

# --- The quest and the barrier ---------------------------------------------------------------------
quest_fid = new_fid()
trust = by_edid["DevilsTrust"]
bd = dict(next(sublist(body) for fid, fl, body in records("STAT") if fid == BARRIER_STAT))
barrier = new_rec("ACTI", new_fid(), [
    (b"EDID", z("DevilsBreachBarrier")),
    (b"VMAD", vmad("DevilsBreachPatch", [prop_obj("MyQuest", quest_fid), prop_obj("Trust", trust.fid),
                                         prop_arr("JunkLists", lists), prop_arr("Walls", [r.fid for r in walls])])),
    (b"OBND", bd[b"OBND"]), (b"FULL", z("Fence Breach")), (b"MODL", bd[b"MODL"]),
    (b"PNAM", dict(sublist(by_edid["DevilsTowerDoorExit"].body()))[b"PNAM"]),
    (b"ATTX", z("Patch")), (b"FNAM", b"\x00\x00")])
group(b"ACTI").kids.append(barrier)
bx = (a[0] + b[0]) / 2
by_ = line_y(bx) + INSIDE + 60
barrier_ref = ref(barrier.fid, bx, by_, ground(bx, by_), 0.0)

recruiting = by_edid["DevilsRecruiting"]
quest = new_rec("QUST", quest_fid, [
    (b"EDID", z("DevilsBreach")),
    (b"VMAD", vmad("DevilsBreach", [prop_obj("Barrier", barrier_ref.fid), prop_arr("SpawnMarkers", [m.fid for m in markers]),
                                    prop_arr("Raiders", RAIDERS)])),
    (b"FULL", z(NAME)), (b"DNAM", dict(sublist(recruiting.body()))[b"DNAM"]),
    (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b""),
    (b"INDX", struct.pack("<HBB", 10, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Told")), (b"CNAM", z(LOG_10)),
    (b"INDX", struct.pack("<HBB", 20, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Raid over")), (b"CNAM", z(LOG_20)),
    (b"INDX", struct.pack("<HBB", 30, 0, 0)), (b"QSDT", b"\x01"), (b"NAM2", z("Patched")), (b"CNAM", z(LOG_30)),
    (b"QOBJ", struct.pack("<H", 10)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ_10)), (b"QSTA", struct.pack("<iII", 0, 0, 0)),
    (b"QOBJ", struct.pack("<H", 20)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ_20)), (b"QSTA", struct.pack("<iII", 0, 0, 0)),
    (b"ANAM", fid4(1)),
    (b"ALST", fid4(0)), (b"ALID", z("Breach")), (b"FNAM", fid4(0)), (b"ALFR", fid4(barrier_ref.fid)),
    (b"VTCK", fid4(0)), (b"ALED", b""),
])
group(b"QUST").kids.append(quest)

# --- Brannock tells him --------------------------------------------------------------------------
brannock, rank, after = by_edid["DevilsBrannock"], by_edid["DevilsNateRank"], by_edid["DevilsRecruitAfter"]
gree = None
for n, sib, i, par in walk(top):
    if isinstance(n, Rec) and n.type == "DIAL":
        d = dict(sublist(n.body()))
        if struct.unpack("<I", d[b"QNAM"])[0] == recruiting.fid and d.get(b"SNAM") == b"GREE":
            gree, gree_infos = n, sib[i + 1]
lines = []
info_fid = new_fid()
s = [(b"VMAD", vmad("DevilsTopicStage", [prop_obj("MyQuest", quest_fid), prop_int("StageToSet", 10),
                                         prop_int("ObjectiveToShow", 10), prop_int("XP", 0)])),
     (b"ENAM", struct.pack("<HH", REQUIRES_ACTIVATION, 0))]
for k, text in enumerate(LINES, 1):
    s += [(b"TRDA", struct.pack("<II", IRRITATED, k) + bytes.fromhex("00010000ffffffffffffffff")),
          (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
    lines.append({"fid": info_fid & 0xFFFFFF, "n": k, "text": text, "voice": "brannock"})
s += [ctda(GET_IS_ID, brannock.fid, 1.0), ctda(GET_GLOBAL, rank.fid, 1.0, op=0x60),   # rank >= 1: signed up
      ctda(GET_STAGE_DONE, quest_fid, 0.0, 10),
      (b"TSCE", fid4(after.fid)), (b"NAM0", z("Loop 1")), (b"INAM", fid4(1))]
gree_infos.kids.insert(0, new_rec("INFO", info_fid, s))
gs = sublist(gree.body())
gree.set_body(pack_subs([(t, struct.pack("<I", len(gree_infos.kids)) if t == b"TIFC" else v) for t, v in gs]))

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": {"brannock": ["MaleRough"]}, "lines": lines}, indent=1))
print(f"gap {a[0]:.0f}..{b[0]:.0f} ({w:.0f}) on y {a[1]:.0f}; barrier {barrier.fid:08X} ref {barrier_ref.fid:08X} at "
      f"{bx:.0f}, {by_:.0f}; walls {', '.join(f'{r.fid:08X}' for r in walls)}; markers "
      f"{', '.join(f'{r.fid:08X}' for r in markers)}")
print(f"DevilsBreach {quest_fid:08X}; {len(junk)} junk items in {len(lists)} lists; Brannock's line {info_fid:08X}")
