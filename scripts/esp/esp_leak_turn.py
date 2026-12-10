"""The leak's other ending (the author, 2026-12-10): Nate turns Kessler instead of handing him over.

  - Brannock's choice (DevilsLeakDecide) gets its fourth answer, "Let me turn him.": stage 55,
    objective 30, "Make Kessler work for the Devils".
  - Kessler folds (scene DevilsLeakTurn, no speech check): stage 65, objective 40. That night he
    carries a false schedule (DevilsLeakFalseNote) to his mailbox: stage 70 (DevilsLeakDrop.psc; or
    the night passes, DevilsLeak.psc).
  - 08:00 after, stage 75, objective 50: four unnamed Devils (DevilsAmbushTrooper: protected,
    assault rifles, at Nate's level), two pack brahmin and empty crates on the gate road (Eglin
    Street; the real Hanscom Drive is off the map). All children of one enable parent. Nate there is
    stage 80: five raiders from behind the building by the gate. All dead, stage 85, objective 60.
  - Brannock (scene DevilsLeakDebrief): stage 90, complete, 100 XP, trust task 2.
  - Kessler stays in the line, with his own greetings and talk (DevilsLeakOwned) from 65 on.

Every actor's spot is checked to be on the navmesh piece Brannock stands on. Writes
out/voice/lines_leak_turn.json (then make_silent_voice.py). Run once, after esp_blackhat_night.py.

    python esp_leak_turn.py in.esp out.esp
"""
import json, math, struct, sys
from pathlib import Path
from esplib import *
from esmscan import records
from landh import load_heights, height_at
from navpieces import Nav
import vmadlib

HANSCOM = 0x0100A22E
XMARKER, XMARKER_HEADING = 0x0000003B, 0x00000034
STAY = 0x00003641                               # DefaultStayAtEditorLocation
BRAHMIN = 0x0014055E                            # EncBrahminPack
ASSAULT_RIFLE, PIPE_GUN = 0x000F5C50, 0x001642A8   # LL_AssaultRifle, LL_PipeGun
PLAYER_ALLY = 0x00106C30                        # PlayerAllyFaction
CRATE_EMPTY, CRATE_A, CRATE_B, SANDBAGS = 0x0004424D, 0x000211F5, 0x000211F6, 0x00045762
RAIDERS = [0x000EFB8D, 0x001AF06A, 0x001AF069]  # as the breach's
NEUTRAL, IRRITATED, AMUSED = 0x000D755D, 0x000C8670, 0x000FA84D
GET_IS_ID, GET_STAGE_DONE, GET_IS_ALIAS_REF = 72, 59, 566
REQUIRES_ACTIVATION = 0x0008
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_leak_turn.json")
P, B, T = "player", "brannock", "tom"
VOICES = {T: ["MaleEvenToned"], B: ["MaleRough"], P: ["PlayerVoiceMale01", "PlayerVoiceFemale01"]}

# The gate road (Eglin Street, OSM), from its point at 17245, -35913 to the one at 16955, -37789.
ROAD_N, ROAD_S = (17245.0, -35913.0), (16955.0, -37789.0)
CENTRE = (17100.0, -36850.0)
COMING_FROM = (15900.0, -39900.0)               # where the raiders come round the building
RAIDER_SPOTS = [(14300, -40250), (14100, -40150), (13900, -40300), (13700, -40180), (13500, -40280)]
FALSE_TEXT = ("Big one, tomorrow. Hanscom Dr., same as always.\n"
              "4 brahmin, all loaded. 1 guard.\n"
              "They're pulling the gate watch for a formation. Nobody on it all day.\n\n"
              "Come in and get it.\n"
              "-- T.")
STAGES = [  # stage, completes, note, journal
    (55, 0, "Turning him", "Brannock's letting me turn Kessler instead of handing him over. I need to make him see he "
                           "doesn't have a choice."),
    (65, 0, "Kessler agreed", "Kessler's working for us now. Tonight he leaves the raiders a schedule we wrote: a fat "
                              "caravan, and nobody on the gate."),
    (70, 0, "False drop", "The false schedule is in Kessler's mailbox. The Devils will be out on the gate road at 0800."),
    (75, 0, "Ambush set", "The Devils are waiting on the gate road with an empty caravan. I should be there when the "
                          "raiders come for it."),
    (80, 0, "Ambush sprung", None),
    (85, 0, "Ambush won", "The raiders walked right into it. Brannock will want to hear."),
    (90, 1, "Turned, done", "The ambush worked. Tom Kessler's still in the line. The Devils own him now, and he knows it."),
]
OBJECTIVES = [(30, "Make Kessler work for the Devils", 1), (40, "Wait for Kessler to leave the false schedule", None),
              (50, "Meet the Devils at the caravan on the gate road", 5), (60, "Tell Brannock the ambush worked", 0)]
AMBUSH_ALIAS = 5

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsLeakTurn" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_alias = lambda name, quest, alias: [name, 1, 1, struct.pack("<HhI", 0, alias, quest)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
prop_arr = lambda name, fids: [name, 11, 1, vmadlib.obj_array(fids)]
leak = by_edid["DevilsLeak"]
brannock, kessler = by_edid["DevilsBrannock"], by_edid["DevilsRecruitKessler"]


def new_fid():
    global nxt
    f = 0x01000000 | nxt
    nxt += 1
    return f


def new_rec(typ, fid, subs_, flags=0):
    global added
    body = pack_subs(subs_)
    hdr = bytearray(leak.raw[:24])
    hdr[0:4] = typ.encode()
    struct.pack_into("<III", hdr, 4, len(body), flags, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def new_group(label, gtype):
    global added
    hdr = bytearray(24)
    hdr[0:4] = b"GRUP"
    struct.pack_into("<Ii", hdr, 8, label, gtype)
    added += 1
    return Group(bytes(hdr), [])


def group(label):
    return [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label][0]


# --- The ambush's people --------------------------------------------------------------------------
s = []
for t, v in sublist(by_edid["DevilsParatrooperOutboard"].body()):
    if t == b"VMAD" or (t == b"PKID" and (b"PKID", fid4(STAY)) in s):
        continue
    if t == b"EDID":
        v = z("DevilsAmbushTrooper")
    elif t == b"FULL":
        v = z("Devils Paratrooper")
    elif t == b"ACBS":                          # flags, XP, level (PC level mult, x1.0), min 10, max 60
        v = struct.pack("<IhHHH", u32(v) | 0x80, struct.unpack_from("<h", v, 4)[0], 1000, 10, 60) + v[12:]
    elif t == b"AIDT":                          # aggressive, foolhardy, helps friends and allies
        v = bytes([1, 4]) + v[2:5] + bytes([2]) + v[6:]
    elif t == b"CNTO" and u32(v) == PIPE_GUN:
        v = fid4(ASSAULT_RIFLE) + v[4:]
    elif t == b"PKID":
        v = fid4(STAY)
    s.append((t, v))
k = max(i for i, (t, _) in enumerate(s) if t == b"SNAM")
s.insert(k + 1, (b"SNAM", fid4(PLAYER_ALLY) + b"\0"))
assert (b"CNTO", fid4(ASSAULT_RIFLE) + fid4(1)) in s and (b"PKID", fid4(STAY)) in s
trooper = new_rec("NPC_", new_fid(), s)

s = []
for t, v in sublist(next(b for f, _, b in records("NPC_") if f == BRAHMIN)):
    if t == b"EDID":
        v = z("DevilsPackBrahmin")
    elif t == b"FULL":                          # a string ID in the master
        v = z("Pack Brahmin")
    elif t == b"ACBS":                          # protected
        v = fid4(u32(v) | 0x800) + v[4:]
    elif t == b"PKID":
        v = fid4(STAY)
    s.append((t, v))
brahmin = new_rec("NPC_", new_fid(), s)
group(b"NPC_").kids += [trooper, brahmin]

# --- The spots --------------------------------------------------------------------------------------
hs = load_heights(top, HANSCOM)
nav = Nav(top)
bref = [r for r in recs.values() if r.type == "ACHR" and u32(dict(sublist(r.body()))[b"NAME"]) == brannock.fid][0]
main = nav.at(*struct.unpack_from("<2f", dict(sublist(bref.body()))[b"DATA"]))[0][0]
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and u32(n.label) == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and u32(k.label) == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
L = math.dist(ROAD_N, ROAD_S)
north = ((ROAD_N[0] - ROAD_S[0]) / L, (ROAD_N[1] - ROAD_S[1]) / L)
east = (north[1], -north[0])
heading = math.atan2(*north)


def spot(along, side):
    return CENTRE[0] + along * north[0] + side * east[0], CENTRE[1] + along * north[1] + side * east[1]


def place(typ, base, x, y, rz=0.0, parent=None, up=0.0, flags=0x400):
    if typ == "ACHR" or base == XMARKER_HEADING:
        pieces = [p[0] for p in nav.at(x, y)]
        assert main in pieces, f"{x:.0f}, {y:.0f} is on navmesh {pieces}, not Brannock's ({main})"
    s = [(b"NAME", fid4(base))]
    if parent:
        s.append((b"XESP", fid4(parent) + fid4(0)))
        flags |= 0x800
    s.append((b"DATA", struct.pack("<6f", x, y, height_at(hs, x, y) + up, 0, 0, rz)))
    r = new_rec(typ, new_fid(), s, flags)
    g8.kids.append(r)
    return r


marker = place("REFR", XMARKER, *CENTRE, up=40)
party = place("REFR", XMARKER, *CENTRE, up=40, flags=0x400 | 0x800)
toward = lambda x, y: math.atan2(COMING_FROM[0] - x, COMING_FROM[1] - y)
for along in (150, -150):
    place("ACHR", brahmin.fid, *spot(along, 0), heading, party.fid, up=16)
troopers = []
for along, side in ((-120, 420), (220, 480), (-60, -330), (330, -330)):
    x, y = spot(along, side)
    a = toward(x, y)
    troopers.append(place("ACHR", trooper.fid, x, y, a, party.fid, up=16))
    if along < 0:                               # the front two have sandbags
        place("REFR", SANDBAGS, x + 85 * math.sin(a), y + 85 * math.cos(a), a, party.fid)
for base, along, side, rz in ((CRATE_EMPTY, 40, 230, 0.3), (CRATE_EMPTY, 110, 250, 1.2), (CRATE_A, -30, 240, 0.1),
                              (CRATE_B, 180, 225, 0.8)):
    place("REFR", base, *spot(along, side), rz, party.fid)
raider_marks = [place("REFR", XMARKER_HEADING, x, y, math.pi / 2, up=10) for x, y in RAIDER_SPOTS]

# --- The false schedule -------------------------------------------------------------------------------
s = [(t, z("DevilsLeakFalseNote") if t == b"EDID" else z("Folded Note") if t == b"FULL" else z(FALSE_TEXT)
      if t == b"DESC" else v) for t, v in sublist(by_edid["DevilsLeakSchedule"].body()) if t != b"VMAD"]
false_note = new_rec("BOOK", new_fid(), s)
group(b"BOOK").kids.append(false_note)

# --- Dialogue ------------------------------------------------------------------------------------------
lines = []
children = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 10 and u32(n.label) == leak.fid][0]


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def info(responses, emotion, voice, conds=(), prompt=None, scene=None, script=None, flags=0):
    fid = new_fid()
    s = [(b"VMAD", script)] if script else []
    s.append((b"ENAM", struct.pack("<HH", flags, 0)))
    for n, text in enumerate(responses, 1):
        s += [(b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff")),
              (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    if prompt:
        s.append((b"RNAM", z(prompt)))
    s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s)


def topic(*infos):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(leak.fid)),
                                 (b"DATA", bytes.fromhex("00021000")), (b"SNAM", b"SCEN"), (b"TIFC", fid4(len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    children.kids += [dial, g]
    return fid


def scene(fid, name, alias, choices):
    """As esp_leak.py's: one phase, the speaker (alias), one player-dialogue action."""
    t = lambda k, i: fid4(choices[k][i]) if k in choices else fid4(0)
    children.kids.append(new_rec("SCEN", fid, [
        (b"EDID", z(name)), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
        (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(alias)), (b"LNAM", fid4(0)),
        (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(alias)),
        (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
        (b"PTOP", t("pos", 0)), (b"NTOP", t("neg", 0)), (b"NETO", t("neu", 0)), (b"QTOP", t("que", 0)),
        (b"NPOT", t("pos", 1)), (b"NNGT", t("neg", 1)), (b"NNUT", t("neu", 1)), (b"NQUT", t("que", 1)),
        (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(leak.fid)), (b"INAM", fid4(1)),
        (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]))


def stage(n, complete=-1, show=-1, xp=0):
    return vmadlib.build(6, 2, [["DevilsTopicStage", 0, [
        prop_obj("MyQuest", leak.fid), prop_int("StageToSet", n), prop_int("XP", xp),
        prop_int("ObjectiveToComplete", complete), prop_int("ObjectiveToShow", show)]]], b"")


player = lambda text: topic(info([text], NEUTRAL, P, prompt=text))
done = lambda n, v=1.0: ctda(GET_STAGE_DONE, leak.fid, v, n)
him, tom = [ctda(GET_IS_ALIAS_REF, 0)], [ctda(GET_IS_ALIAS_REF, 1)]
after = by_edid["DevilsRecruitAfter"].fid

# Brannock's fourth answer.
decide = by_edid["DevilsLeakDecide"]
ask = player("Let me turn him.")
answer = topic(info(["Turn him. Huh.",
                     "He carries 'em a schedule we wrote. Fat caravan, nobody on the gate. They come in for it, and we're "
                     "sitting there waiting.",
                     "I like it. Go put the fear in him. He balks, he's mine."], AMUSED, B, him, script=stage(55, 20, 30)))
s = sublist(decide.body())
assert dict(s)[b"NETO"] == dict(s)[b"NNUT"] == fid4(0)
decide.set_body(pack_subs([(t, fid4(ask) if t == b"NETO" else fid4(answer) if t == b"NNUT" else v) for t, v in s]))

# Kessler folds.
turn, owned, plan, debrief = new_fid(), new_fid(), new_fid(), new_fid()
scene(turn, "DevilsLeakTurn", 1, {
    "pos": (player("You work for us now."),
            topic(info(["And if I say no, Brannock gets me. Yeah. I can count that high.",
                        "Give me your schedule. I'll walk it to the mailbox tonight, same as always. They'll believe it. "
                        "They always have."], NEUTRAL, T, tom, script=stage(65, 30, 40)))),
    "que": (player("Why'd you do it?"),
            topic(info(["They came through our place last winter. Said I could count trucks for them, or they'd come "
                        "back through. So I count trucks."], NEUTRAL, T, tom, scene=turn))),
    "neu": (player("Brannock wanted you dead."),
            topic(info(["I figured. So why am I still talking to you?"], NEUTRAL, T, tom, scene=turn))),
    "neg": (player("Think it over."), topic(info(["Not much to think about, is there."], NEUTRAL, T, tom))),
})
# Kessler afterwards: the Devils own him.
scene(owned, "DevilsLeakOwned", 1, {
    "pos": (player("You did the right thing."),
            topic(info(["I did the thing that didn't get me shot. Don't dress it up."], IRRITATED, T, tom, scene=owned))),
    "que": (player("How are they treating you?"),
            topic(info(["I get chow. I get boots. I get the worst detail on the ramp, every day, and somebody watching me "
                        "do it.", "So, yeah. Just like the sergeant promised."], NEUTRAL, T, tom + [done(90)], scene=owned),
                  info(["Like a man they haven't decided about. Guess that depends on your ambush."], NEUTRAL, T, tom,
                       scene=owned))),
    "neg": (player("Keep your nose clean."), topic(info(["Don't have much choice, do I."], NEUTRAL, T, tom))),
})
# Brannock while it's on.
scene(plan, "DevilsLeakPlan", 0, {
    "pos": (player("I'm on it."), topic(info(["Then be on it somewhere else."], IRRITATED, B, him))),
    "que": (player("What's the plan?"),
            topic(info(["My people are on the gate road with two brahmin and a pile of empty crates. Get out there. Raiders "
                        "show up, kill 'em."], NEUTRAL, B, him + [done(75)], scene=plan),
                  info(["He walks our schedule to his mailbox at oh-two-hundred. By oh-eight-hundred I'll have people "
                        "on the gate road. You meet 'em there."], NEUTRAL, B, him + [done(65)], scene=plan),
                  info(["You lean on Kessler till he sees it our way. Then he carries the raiders a schedule we wrote."],
                       NEUTRAL, B, him, scene=plan))),
    "neu": (player("Something else."), topic(info(["What?"], NEUTRAL, B, him, scene=after))),
})
scene(debrief, "DevilsLeakDebrief", 0, {
    "pos": (player("It worked. They're dead."),
            topic(info(["Good. Caravans might even get here with the scrap still on 'em.",
                        "Kessler stays in my line. He eats our chow, he does what he's told, and he don't ever get to quit. "
                        "That's the deal you got him.", "Nice work."], NEUTRAL, B, him, script=stage(90, 60, -1, 100)))),
    "que": (player("What happens to Kessler?"),
            topic(info(["Nothing. That's the beauty of it. He's ours till he dies, and he knows it."], AMUSED, B, him,
                       scene=debrief))),
    "neu": (player("Something else."), topic(info(["What?"], NEUTRAL, B, him, scene=after))),
})

# The greetings, ahead of the rest.
gdial = [k for k in children.kids if isinstance(k, Rec) and k.type == "DIAL"
         and dict(sublist(k.body())).get(b"SNAM") == b"GREE"][0]
ggroup = [k for k in children.kids if isinstance(k, Group) and k.gtype == 7 and u32(k.label) == gdial.fid][0]
is_b, is_t = ctda(GET_IS_ID, brannock.fid), ctda(GET_IS_ID, kessler.fid)
G = REQUIRES_ACTIVATION
ggroup.kids[:0] = [
    info(["Heard the shooting. Tell me that was them dying."], NEUTRAL, B, [is_b, done(85), done(90, 0.0)], scene=debrief,
         flags=G),
    info(["My people are out on the gate road. Why aren't you?"], IRRITATED, B, [is_b, done(75), done(85, 0.0)], scene=plan,
         flags=G),
    info(["So. Is my rat carrying our mail?"], NEUTRAL, B, [is_b, done(55), done(75, 0.0)], scene=plan, flags=G),
    info(["Sergeant says I'm a Devil now. Says it like it's a sentence."], NEUTRAL, T, [is_t, done(90)], scene=owned, flags=G),
    info(["It's in the box. They'll come. They always come."], NEUTRAL, T, [is_t, done(70), done(90, 0.0)], scene=owned,
         flags=G),
    info(["The mailbox. Oh-two-hundred. I know."], NEUTRAL, T, [is_t, done(65), done(70, 0.0)], scene=owned, flags=G),
    info(["The sergeant's looking at me different. You told him, didn't you."], NEUTRAL, T, [is_t, done(55), done(65, 0.0)],
         scene=turn, flags=G),
]
# "Kessler. What's it gonna be?" only till he's being turned.
old = [r for r in ggroup.kids if b"Kessler. What's it gonna be?" in r.body()]
assert len(old) == 1
s = sublist(old[0].body())
k = max(i for i, (t, _) in enumerate(s) if t == b"CTDA")
s.insert(k + 1, done(55, 0.0))
old[0].set_body(pack_subs(s))
gdial.set_body(pack_subs([(t, fid4(len(ggroup.kids)) if t == b"TIFC" else v) for t, v in sublist(gdial.body())]))

# --- The quest --------------------------------------------------------------------------------------------
mailbox = None
for sc in vmadlib.parse(dict(sublist(kessler.body()))[b"VMAD"])[2]:
    for name, _, _, v in sc[2]:
        if sc[0] == "DevilsLeakDrop" and name == "Mailbox":
            mailbox = struct.unpack("<HhI", v)[2]
assert mailbox in recs


def stage_subs(n, fin, note, log):
    return [(b"INDX", struct.pack("<HBB", n, 0, 0)), (b"QSDT", bytes([fin])), (b"NAM2", z(note))] + (
        [(b"CNAM", z(log))] if log else [])


objectives = []
for n, text, alias in OBJECTIVES:
    objectives += [(b"QOBJ", struct.pack("<H", n)), (b"FNAM", fid4(0)), (b"NNAM", z(text))]
    if alias is not None:
        objectives.append((b"QSTA", struct.pack("<iII", alias, 0, 0)))
s, late = [], False
for t, v in sublist(leak.body()):
    if t == b"INDX" and struct.unpack_from("<H", v)[0] == 60:      # 55 goes before 60
        s += stage_subs(*STAGES[0])
    elif t == b"QOBJ" and not late:                                # the rest after it
        late = True
        for st in STAGES[1:]:
            s += stage_subs(*st)
    elif t == b"VMAD":
        vver, fmt, scripts, rest = vmadlib.parse(v)
        scripts[0][2] += [prop_obj("Mailbox", mailbox), prop_obj("FalseNote", false_note.fid), prop_obj("Party", party.fid),
                          prop_arr("Troopers", [r.fid for r in troopers]), prop_obj("AmbushMarker", marker.fid),
                          prop_alias("Ambush", leak.fid, AMBUSH_ALIAS),
                          prop_arr("RaiderMarkers", [r.fid for r in raider_marks]), prop_arr("Raiders", RAIDERS)]
        v = vmadlib.build(vver, fmt, scripts, rest)
    elif t == b"ANAM":
        assert u32(v) == AMBUSH_ALIAS
        s += objectives
        v = fid4(AMBUSH_ALIAS + 1)
    s.append((t, v))
s += [(b"ALST", fid4(AMBUSH_ALIAS)), (b"ALID", z("Ambush")), (b"FNAM", fid4(0x2)), (b"ALFR", fid4(marker.fid)),
      (b"VTCK", fid4(0)), (b"ALED", b"")]
leak.set_body(pack_subs(s))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": VOICES, "lines": lines}, indent=1))
print(f"trooper {trooper.fid:08X}, brahmin {brahmin.fid:08X} (add both to esp_restore_npcs.py); party {party.fid:08X}, "
      f"marker {marker.fid:08X}, note {false_note.fid:08X}; {len(lines)} lines; {added} records and groups")
