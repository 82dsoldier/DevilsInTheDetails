"""The 34-foot tower's black hat (the author, 2026-11-30: "a different black hat"; "you meet a
black hat at the bottom who gives you instructions"), his talk, and the tower's quest stages.

  - DevilsTowerBlackHat ("Sergeant Airborne": every black hat answers to it): a copy of
    Sergeant Airborne's base (the black hat, the fatigues, the wings; essential, unique, staying
    at his editor location) with another vanilla Minutemen face, EncMinutemenFaceM03b (MaleRough
    voice, not Brannock's M03 nor Sergeant Airborne's M06). He stands at the foot of the tower's
    stairs, back from the first step, facing them. A persistent reference.
  - His talk, in its own start-game quest DevilsTowerTalk (him as alias 0; an alias added to a
    quest that's already running stays empty), a conversation like Sergeant Airborne's: I'm
    ready / What do I do? / What are you looking for? / Later. His greetings wait for the player
    to talk to him ("Requires Player Activation").
      before the mock door  "Not yet, recruit..." (no scene)
      the briefing          sets stage 25 (completes objective 20, shows 25), then the scene
      briefed               "My tower's not getting any shorter...", then the scene
      passed                "You passed my tower...", then the scene
  - "All the Way" (DevilsRecruiting): stages 25 (briefed) and 30 (off the tower), objective 25
    "Jump from the 34-foot tower"; aliases 3 (him) and 4 (the tower door) as the objectives'
    targets (20 and 25). In a save from before, they're filled by the scripts that show the
    objectives (DevilsMockDoor's and DevilsTopicStage's MarkAlias).
  - The tower door's script (DevilsTowerDoor) gets the quest: no jumping before the briefing;
    the first jump passes him (stage 30).
  - The mock door's (DevilsMockDoor) marks him for objective 20.

Writes his lines' silent voice list (out/voice/lines_tower.json) and adds the quest to the SEQ
file. Then make_silent_voice.py. Add his base to esp_restore_npcs.py's BASES.

    python esp_tower_hat.py in.esp out.esp
"""
import json, math, struct, sys
from pathlib import Path
from esplib import *
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
FACE = 0x0024A034                       # EncMinutemenFaceM03b: MaleRough
NEUTRAL, IRRITATED = 0x000D755D, 0x000C8670
GET_IS_ID, GET_STAGE_DONE, GET_IS_ALIAS_REF = 72, 59, 566
REQUIRES_ACTIVATION = 0x0008
PAVING_OFFSET = 10.0
UNIT_M = 0.0142875
STAND = (-4.3, -3.8)                    # metres in the tower's frame: back from the stairs' foot
STAIRS_FOOT = (-1.85, -3.8)             # make_tower.py: flight 1's foot (xl, band B's middle)
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_tower.json")
SEQ = Path("C:/source/repos/BraggMap/out/voice/mod/SEQ/DevilsInTheDetails.seq")
LOG_25 = ("The black hat at the foot of the 34-foot tower briefed me: a good door position, a tight "
          "body position, count out loud, and feet and knees together. Up his stairs, sound off my name "
          "and roster number in the door, and jump.")
OBJ_25 = "Jump from the 34-foot tower"
LOG_30 = ("I went off the 34-foot tower and rode the cable down to the berm. The black hat found something "
          "to yell about, but he passed me.")

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsTowerBlackHat" not in by_edid, "already done"
recruiting = by_edid["DevilsRecruiting"]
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


group = lambda label: [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label][0]
base = lambda r: struct.unpack("<I", dict(sublist(r.body()))[b"NAME"])[0]


def ws(t):
    t = t.encode()
    return struct.pack("<H", len(t)) + t


def prop_obj(name, fid, alias=-1):
    return [name, 1, 1, struct.pack("<HhI", 0, alias, fid)]


def prop_int(name, v):
    return [name, 3, 1, struct.pack("<i", v)]


def vmad(script, props):
    return vmadlib.build(6, 2, [[script, 0, props]], b"")


def add_props(rec, script, props):
    """Add properties to one of a record's scripts (replacing any of the same name)."""
    s = sublist(rec.body())
    ver_, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
    for sc in scripts:
        if sc[0] == script:
            names = {p[0] for p in props}
            sc[2] = [p for p in sc[2] if p[0] not in names] + props
    rec.set_body(pack_subs([(t, vmadlib.build(ver_, fmt, scripts, rest) if t == b"VMAD" else v) for t, v in s]))


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


# --- The man ------------------------------------------------------------------------------------
subs_ = []
for t, v in sublist(by_edid["DevilsSergeantAirborne"].body()):
    if t == b"EDID":
        v = z("DevilsTowerBlackHat")
    elif t == b"TPLT":
        v = fid4(FACE)
    elif t == b"TPTA":
        v = fid4(FACE) + v[4:]
    subs_.append((t, v))
npc = new_rec("NPC_", new_fid(), subs_)
group(b"NPC_").kids.append(npc)

stat = by_edid["DevilsTower34"]
tower_ref = [r for r in recs.values() if r.type == "REFR" and base(r) == stat.fid][0]
X, Y, Z, _, _, t = struct.unpack("<6f", dict(sublist(tower_ref.body()))[b"DATA"])


def world(mx, my):
    mx, my = mx / UNIT_M, my / UNIT_M
    return X + mx * math.cos(t) + my * math.sin(t), Y - mx * math.sin(t) + my * math.cos(t)


hs = load_heights(top, HANSCOM)
sx, sy = world(*STAND)
fx, fy = world(*STAIRS_FOOT)
sz = height_at(hs, sx, sy) + PAVING_OFFSET + 8
facing = math.atan2(fx - sx, fy - sy)
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
him_ref = new_rec("ACHR", new_fid(), [(b"NAME", fid4(npc.fid)),
                                      (b"DATA", struct.pack("<6f", sx, sy, sz, 0, 0, facing))], 0x400)
g8.kids.append(him_ref)

# --- "All the Way": stages 25 and 30, objective 25, aliases 3 (him) and 4 (the tower door) ----------
door = by_edid["DevilsTowerDoorExit"]
door_ref = [r for r in recs.values() if r.type == "REFR" and base(r) == door.fid][0]
s = sublist(recruiting.body())
types = [tt for tt, _ in s]
at = max(i for i, tt in enumerate(types) if tt == b"CNAM") + 1
s = s[:at] + [(b"INDX", struct.pack("<HBB", 25, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Briefed at the tower")),
              (b"CNAM", z(LOG_25)),
              (b"INDX", struct.pack("<HBB", 30, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Off the tower")),
              (b"CNAM", z(LOG_30))] + s[at:]
types = [tt for tt, _ in s]
obj20 = [i for i, (tt, v) in enumerate(s) if tt == b"QOBJ" and struct.unpack("<H", v)[0] == 20][0]
nnam = obj20 + [tt for tt, _ in s[obj20:]].index(b"NNAM")
s = s[:nnam + 1] + [(b"QSTA", struct.pack("<iII", 3, 0, 0)),
                    (b"QOBJ", struct.pack("<H", 25)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ_25)),
                    (b"QSTA", struct.pack("<iII", 4, 0, 0))] + s[nnam + 1:]
assert [tt for tt, _ in s].count(b"ANAM") == 1
s = [(tt, fid4(5) if tt == b"ANAM" else v) for tt, v in s]
s += [(b"ALST", fid4(3)), (b"ALID", z("TowerBlackHat")), (b"FNAM", fid4(0x200)), (b"ALUA", fid4(npc.fid)),
      (b"VTCK", fid4(0)), (b"ALED", b""),
      (b"ALST", fid4(4)), (b"ALID", z("TowerDoor")), (b"FNAM", fid4(0)), (b"ALFR", fid4(door_ref.fid)),
      (b"VTCK", fid4(0)), (b"ALED", b"")]
recruiting.set_body(pack_subs(s))

# The door: the quest. The mock door: him for objective 20.
add_props(door, "DevilsTowerDoor", [prop_obj("MyQuest", recruiting.fid)])
add_props(by_edid["DevilsMockDoorExit"], "DevilsMockDoor",
          [prop_obj("MarkAlias", recruiting.fid, 3), prop_obj("MarkRef", him_ref.fid)])

# --- His talk -----------------------------------------------------------------------------------
lines = []


def info(responses, emotion, voice, conds=(), prompt=None, scene=None, flags=0, script=None):
    fid = new_fid()
    s = []
    if script:
        s.append((b"VMAD", script))
    s.append((b"ENAM", struct.pack("<HH", flags, 0)))
    for n, text in enumerate(responses, 1):
        s += [trda(emotion, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    if prompt:
        s.append((b"RNAM", z(prompt)))
    if scene:
        s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))]
    else:
        s.append((b"NAM0", b"\0"))
    s.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s)


quest_fid = new_fid()
children = new_group(quest_fid, 10)


def topic(infos, snam=b"SCEN", data="00021000"):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest_fid)),
                                 (b"DATA", bytes.fromhex(data)), (b"SNAM", snam),
                                 (b"TIFC", struct.pack("<I", len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    children.kids += [dial, g]
    return fid


def scene(fid, name, choices):
    """As esp_airborne_talk.py's: one phase, the speaker (alias 0), one player-dialogue action."""
    t_ = lambda k, i: fid4(choices[k][i]) if k in choices else fid4(0)
    s = [(b"EDID", z(name)), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
         (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(0)), (b"LNAM", fid4(0)),
         (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(0)),
         (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
         (b"PTOP", t_("pos", 0)), (b"NTOP", t_("neg", 0)), (b"NETO", t_("neu", 0)), (b"QTOP", t_("que", 0)),
         (b"NPOT", t_("pos", 1)), (b"NNGT", t_("neg", 1)), (b"NNUT", t_("neu", 1)), (b"NQUT", t_("que", 1)),
         (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest_fid)), (b"INAM", fid4(1)),
         (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]
    children.kids.append(new_rec("SCEN", fid, s))


talk = new_fid()
him = [ctda(GET_IS_ALIAS_REF, 0, 1.0)]
P, H = "player", "towerhat"
pos = topic([info(["I'm ready."], NEUTRAL, P, prompt="I'm ready.")])
pos_a = topic([info(["Then why are you still down here with me? Rig on, up my stairs."], IRRITATED, H, him)])
neu = topic([info(["What do I do?"], NEUTRAL, P, prompt="What do I do?")])
neu_a = topic([info(["Up the stairs. Stand in my door. Sound off your name and roster number, loud, so I hear "
                     "it down here. Then you go. The harness catches you, and you ride my cable to the berm."],
                    IRRITATED, H, him, scene=talk)])
que = topic([info(["What are you looking for?"], NEUTRAL, P, prompt="What are you looking for?")])
que_a = topic([info(["A good door position. A tight body position, chin on your chest. A count I can hear from "
                     "here. And your feet and knees together when you hit that berm."],
                    IRRITATED, H, him, scene=talk)])
neg = topic([info(["Later."], NEUTRAL, P, prompt="Later.")])
neg_a = topic([info(["Later. Everybody's got a later, recruit. Mine's waiting at the bottom of the cable."],
                    IRRITATED, H, him)])
scene(talk, "DevilsTowerTalkScene", {"pos": (pos, pos_a), "neu": (neu, neu_a), "que": (que, que_a),
                                     "neg": (neg, neg_a)})

me = ctda(GET_IS_ID, npc.fid, 1.0)
done = lambda stage, v: ctda(GET_STAGE_DONE, recruiting.fid, v, stage)
brief = vmad("DevilsTopicStage", [prop_obj("MyQuest", recruiting.fid), prop_int("StageToSet", 25),
                                  prop_int("ObjectiveToComplete", 20), prop_int("ObjectiveToShow", 25),
                                  prop_obj("MarkAlias", recruiting.fid, 4), prop_obj("MarkRef", door_ref.fid)])
A = REQUIRES_ACTIVATION
greetings = [
    info(["Not yet, recruit. You go out the mock door before you go off my tower."], IRRITATED, H,
         [me, done(20, 0.0)], flags=A),
    info(["So you got out the mock door. Congratulations. That one's three feet off the ground.",
          "This one's thirty-four. Up my stairs, into my door, sound off your name and roster number, and "
          "when you go: good door position, tight body, count out loud, feet and knees together."],
         IRRITATED, H, [me, done(20, 1.0), done(25, 0.0)], scene=talk, flags=A, script=brief),
    info(["My tower's not getting any shorter, recruit. Up the stairs."], IRRITATED, H,
         [me, done(25, 1.0), done(30, 0.0)], scene=talk, flags=A),
    info(["You passed my tower. Go again any time; the cable could use the exercise."], IRRITATED, H,
         [me, done(30, 1.0)], scene=talk, flags=A),
]
topic(greetings, snam=b"GREE", data="00077400")

rd = dict(sublist(recruiting.body()))
quest = new_rec("QUST", quest_fid, [
    (b"EDID", z("DevilsTowerTalk")),
    (b"DNAM", rd[b"DNAM"]), (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b""),
    (b"ANAM", fid4(1)),
    (b"ALST", fid4(0)), (b"ALID", z("TowerBlackHat")), (b"FNAM", fid4(0x200)), (b"ALUA", fid4(npc.fid)),
    (b"VTCK", fid4(0)), (b"ALED", b""),
])
group(b"QUST").kids += [quest, children]

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": {H: ["MaleRough"], P: ["PlayerVoiceMale01", "PlayerVoiceFemale01"]},
                             "lines": lines}, indent=1))
seq = SEQ.read_bytes()
if fid4(quest_fid) not in [seq[i:i + 4] for i in range(0, len(seq), 4)]:
    SEQ.write_bytes(seq + fid4(quest_fid))
print(f"DevilsTowerBlackHat {npc.fid:08X}, ref {him_ref.fid:08X} at {sx:.0f}, {sy:.0f}, {sz:.0f} facing "
      f"{math.degrees(facing):.0f}; DevilsTowerTalk {quest_fid:08X}, scene {talk:08X}; {len(lines)} lines; "
      f"stages 25, 30, objective 25, aliases 3, 4")
