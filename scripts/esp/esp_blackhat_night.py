"""The black hats sleep (the author, 2026-12-09: "They look kind of strange standing at their stations
all night"): Sergeant Airborne (the mock door) and the tower's black hat go into the jump school at
22:00 and sleep till 06:00, as the recruits do at the station.

  - Two cots (DevilsRecruitCot) on the jump school's back wall, inside, each owned by its man, their
    length running in from the wall. Placed from the jump school's front edge (OSM, as
    esp_leak_mailbox.py has it) and the depth of its floor navmesh (the author's, 2026-12-09).
  - DevilsAirborneSleep, DevilsTowerHatSleep: vanilla DefaultSleepNoLock24x8, 22:00 for 8 hours,
    near his own cot, ahead of the stay-at-his-station package. Month byte 0 (with FF a scheduled
    package never runs).
  - At night, talking wakes him and he sends Nate off (the author's pick): a greeting first in his
    talk quest's greeting topic, 22:00 to 06:00 by GameHour, starting a scene with one choice
    ("Moving, Sergeant."), so it shows with dialogue subtitles. Requires player activation, as all
    greetings here must. The mock door and the tower's door refuse at night too
    (DevilsMockDoor.psc, DevilsTowerDoor.psc).

Writes the new lines' silent voice list (out/voice/lines_blackhat_night.json).

    python esp_blackhat_night.py in.esp out.esp
"""
import json, math, re, struct, sys, zlib
from pathlib import Path
from esplib import *

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
SLEEP, STAY = 0x00002F77, 0x00003641
GAMEHOUR = 0x00000038
NEUTRAL, IRRITATED = 0x000D755D, 0x000C8670
GET_GLOBAL_VALUE, GET_IS_ALIAS_REF = 74, 566
OP_GE, OP_LT, OR = 0x60, 0x80, 0x01
REQUIRES_ACTIVATION = 0x0008
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_blackhat_night.json")

FRONT_A, FRONT_B = (37265.0, -22492.0), (32141.0, -21725.0)   # the jump school's front (door) edge
BACK_DEPTH = 3212.0          # the floor navmesh reaches this far in from the front edge
COT_IN = 100.0               # the cot's centre out from the back wall
FLOOR_Z = 319.8              # buildings.json
ALONGS = {"DevilsSergeantAirborne": 2700.0, "DevilsTowerBlackHat": 2880.0}   # 180 apart, as the recruits'

HATS = [  # (NPC, talk quest, sleep package, voice, night greeting, reply to "Moving, Sergeant.")
    ("DevilsSergeantAirborne", "DevilsJumpSchoolTalk", "DevilsAirborneSleep", "airborne",
     "Lights out was twenty-two hundred, recruit. Training's at oh-six-hundred. Get out of my barracks.",
     "Oh-six-hundred. Not oh-six-oh-one."),
    ("DevilsTowerBlackHat", "DevilsTowerTalk", "DevilsTowerHatSleep", "towerhat",
     "Do you know what time it is, recruit? My tower opens at oh-six-hundred. Out.",
     "Quietly."),
]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsAirborneSleep" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]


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


def new_group(label, gtype):
    global added
    hdr = bytearray(24)
    hdr[0:4] = b"GRUP"
    hdr[8:12] = struct.pack("<I", label)
    struct.pack_into("<i", hdr, 12, gtype)
    added += 1
    return Group(bytes(hdr), [])


def ctda(func, p1=0, value=1.0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, 0, 0, 0, -1))


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


# The cots.
L = math.dist(FRONT_A, FRONT_B)
u = ((FRONT_B[0] - FRONT_A[0]) / L, (FRONT_B[1] - FRONT_A[1]) / L)
out = (u[1], -u[0])                                  # from the front edge out to the ramp (north)
if out[1] < 0:
    out = (-out[0], -out[1])
rz = math.atan2(out[0], out[1])                      # the cot's length runs in from the back wall, to the front
cot = by_edid["DevilsRecruitCot"]
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and u32(n.label) == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and u32(k.label) == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
cots = {}
for who, s_ in ALONGS.items():
    d = -BACK_DEPTH + COT_IN
    x, y = FRONT_A[0] + s_ * u[0] + d * out[0], FRONT_A[1] + s_ * u[1] + d * out[1]
    r = new_rec("REFR", new_fid(), [(b"NAME", fid4(cot.fid)), (b"XOWN", fid4(by_edid[who].fid) + bytes(8)),
                                    (b"DATA", struct.pack("<6f", x, y, FLOOR_Z, 0, 0, rz))], flags=0x400)
    g8.kids.append(r)
    cots[who] = r
    print(f"{who}'s cot {r.fid:08X} at {x:.0f}, {y:.0f}, facing {math.degrees(rz):.0f}")


# The sleep packages.
def package(name, hour, minutes, near, radius):
    s = []
    for t, v in sublist(master(SLEEP, "PACK")):
        if t == b"EDID":
            v = z(name)
        elif t == b"PSDT":
            v = bytearray(v)
            v[0], v[3] = 0, hour
            struct.pack_into("<i", v, 8, minutes)
            v = bytes(v)
        elif t == b"PLDT" and u32(v) == 3:          # near editor location -> near a reference
            v = struct.pack("<IIiI", 0, near, radius, 0)
        s.append((t, v))
    return new_rec("PACK", new_fid(), s)


packs = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == b"PACK"][0]
lines = []
for who, quest_edid, pack_edid, voice, night, reply in HATS:
    p = package(pack_edid, 22, 8 * 60, cots[who].fid, 150)
    packs.kids.append(p)
    npc = by_edid[who]
    s = sublist(npc.body())
    assert any(t == b"PKID" and u32(v) == STAY for t, v in s), who
    o = []
    for t, v in s:
        if t == b"PKID" and u32(v) == STAY:
            o.append((b"PKID", fid4(p.fid)))
        o.append((t, v))
    npc.set_body(pack_subs(o))

    # The night greeting, its scene and its one choice, in his talk quest.
    quest = by_edid[quest_edid]
    children = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 10 and u32(n.label) == quest.fid][0]

    def info(responses, emotion, v, conds=(), prompt=None, scene=None, flags=0):
        fid = new_fid()
        s = [(b"ENAM", struct.pack("<HH", flags, 0))]
        for n, text in enumerate(responses, 1):
            s += [trda(emotion, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
            lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": v})
        s += list(conds)
        if prompt:
            s.append((b"RNAM", z(prompt)))
        if scene:
            s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))]
        else:
            s.append((b"NAM0", b"\0"))
        s.append((b"INAM", fid4(1)))
        return new_rec("INFO", fid, s)

    def topic(infos):
        fid = new_fid()
        dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest.fid)),
                                     (b"DATA", bytes.fromhex("00021000")), (b"SNAM", b"SCEN"),
                                     (b"TIFC", struct.pack("<I", len(infos)))])
        g = new_group(fid, 7)
        g.kids = list(infos)
        children.kids += [dial, g]
        return fid

    him = [ctda(GET_IS_ALIAS_REF, 0, 1.0)]
    neu = topic([info(["Moving, Sergeant."], NEUTRAL, "player", prompt="Moving, Sergeant.")])
    neu_a = topic([info([reply], IRRITATED, voice, him)])
    scene = new_fid()
    t0 = fid4(0)
    children.kids.append(new_rec("SCEN", scene, [
        (b"EDID", z(quest_edid.replace("Talk", "Night"))), (b"FNAM", fid4(0x24)), (b"HNAM", b""),
        (b"NAM0", z("Loop 1")), (b"NEXT", b""), (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""),
        (b"ALID", fid4(0)), (b"LNAM", fid4(0)), (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)),
        (b"NAM0", b"\0"), (b"ALID", fid4(0)), (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)),
        (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
        (b"PTOP", t0), (b"NTOP", t0), (b"NETO", fid4(neu)), (b"QTOP", t0),
        (b"NPOT", t0), (b"NNGT", t0), (b"NNUT", fid4(neu_a)), (b"NQUT", t0),
        (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest.fid)), (b"INAM", fid4(1)),
        (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]))
    at_night = [ctda(GET_GLOBAL_VALUE, GAMEHOUR, 22.0, OP_GE | OR), ctda(GET_GLOBAL_VALUE, GAMEHOUR, 6.0, OP_LT)]
    greet = info([night], IRRITATED, voice, at_night + him, scene=scene, flags=REQUIRES_ACTIVATION)
    gdial = [k for k in children.kids if isinstance(k, Rec) and k.type == "DIAL"
             and dict(sublist(k.body())).get(b"SNAM") == b"GREE"][0]
    ggroup = [k for k in children.kids if isinstance(k, Group) and k.gtype == 7 and u32(k.label) == gdial.fid][0]
    ggroup.kids.insert(0, greet)                     # first: it wins over the daytime greetings at night
    gdial.set_body(pack_subs([(t, struct.pack("<I", len(ggroup.kids)) if t == b"TIFC" else v)
                              for t, v in sublist(gdial.body())]))
    print(f"{who}: sleep {p.fid:08X}, night greeting {greet.fid:08X}, scene {scene:08X}")

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": {"airborne": ["MaleRough"], "towerhat": ["MaleRough"],
                                             "player": ["PlayerVoiceMale01", "PlayerVoiceFemale01"]},
                             "lines": lines}, indent=1))
print(f"{len(lines)} new lines; {added} records and groups")
