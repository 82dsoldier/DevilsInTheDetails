"""The leak, part one (DESIGN.md, "The leak"; the author, 2026-12-04): four recruits in Brannock's
line, one of them a raider scout, and the talk, the footlockers and the accusation. The night
walks and the dead drop (stage 40) are part two.

  - The recruits (bases copied from Brannock's: essential, unique, standing at their spot; each a
    vanilla Minutemen face, so its voice): Tom Kessler, the average guy and the scout; Vic, the
    jackass; Dunbar, "Sir, yes sir!"; Skeeter, jittery on Jet. They stand in a line out from
    Brannock, facing him, each with his footlocker beside him (owned by him: taking is stealing).
  - The footlockers (vanilla FootLocker01's model): Kessler's has his caravan schedule
    (DevilsLeakSchedule, a note, script DevilsLeakNote: taking it is clue stage 30) and a flare;
    Vic's, stolen rations; Dunbar's, a letter home; Skeeter's, Jet.
  - Quest DevilsLeak, "The Leak" (start-game enabled, priority 61, over Brannock's own greetings;
    script DevilsLeak): aliases 0 Brannock, 1 Kessler, 2 Vic, 3 Dunbar, 4 Skeeter. Stages 5
    (declined), 10 (asked: objective 10, "Find the scout in Brannock's line"), 20 and 30 (clues),
    40 (the drop, part two), 50 (accused, with proof), 60 (handed over: complete, trust task 2).
    Two clues (DevilsLeakProof) show objective 20, "Tell Brannock who the scout is".
  - Brannock (greetings, signed up, after he's asked about the breach): asks (scene
    DevilsLeakAsk: I'll find him / How do you know it's one of them? / Why not you? / Not my
    problem); while it's on, "Found my rat?" (DevilsLeakReport: I know who it is / Not yet /
    What do we know? / Something else, which is his After scene); "Who?" (DevilsLeakAccuse: a
    name each); with proof on Kessler, the choice (DevilsLeakDecide: He's all yours / What happens
    to him? / Give me a minute). Wrong man, or no proof: "Bring me something I can hang a man on."
  - Each recruit: a greeting and his scene (Where are you from? / Why join the Devils? / Seen
    anything odd? / That's all; Dunbar's third is "At ease. Talk like a person."). Kessler's answer
    to "Why join?" lets the caravan days slip once the quest's on (stage 20).

Add the recruits' bases to esp_restore_npcs.py's BASES. Writes the lines' silent voice list
(out/voice/lines_leak.json; then make_silent_voice.py) and adds the quest to the SEQ file.

    python esp_leak.py in.esp out.esp
"""
import json, math, struct, sys
from pathlib import Path
from esplib import *
from landh import load_heights, height_at
import vmadlib

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
FOOTLOCKER = 0x00175500                 # FootLocker01
NOTE = 0x001BEADE                       # DN040_LilysLetter01: a note's model, bounds, art
FLARE, JET, CRAM, INSTAMASH, MAC, SALISBURY, SUGARBOMBS = (
    0x001025AE, 0x000366C5, 0x000330EE, 0x000E377A, 0x000E3768, 0x000E3780, 0x000E3782)
NEUTRAL, IRRITATED, AMUSED = 0x000D755D, 0x000C8670, 0x000FA84D
GET_IS_ID, GET_GLOBAL, GET_STAGE_DONE, GET_IS_ALIAS_REF = 72, 74, 59, 566
REQUIRES_ACTIVATION = 0x0008
PRIORITY = 61                           # over DevilsRecruiting's 60: his leak greetings win
FIRST, SPACING, SIDE = 260.0, 120.0, 75.0   # the line: out from Brannock; footlockers to the side
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_leak.json")
SEQ = Path("C:/source/repos/BraggMap/out/voice/mod/SEQ/DevilsInTheDetails.seq")
P, B = "player", "brannock"

# edid, name, face (vanilla, its voice), outfit, voice key
RECRUITS = [
    ("DevilsRecruitKessler", "Tom Kessler", 0x0024A033, 0x00021842, "tom"),     # M02b, MaleEvenToned; Wastelander01
    ("DevilsRecruitVic", "Vic", 0x0024A035, 0x0002184D, "vic"),                 # M04b, MaleBoston; Wastelander02
    ("DevilsRecruitDunbar", "Dunbar", 0x0024A036, 0x001C269A, "dunbar"),        # M05b, MaleEvenToned; WastelanderOutfit
    ("DevilsRecruitSkeeter", "Skeeter", 0x0024A032, 0x0002186E, "skeeter"),     # M01b, MaleBoston; Wastelander02withHood
]
VOICES = {"tom": ["MaleEvenToned"], "vic": ["MaleBoston"], "dunbar": ["MaleEvenToned"],
          "skeeter": ["MaleBoston"], B: ["MaleRough"], P: ["PlayerVoiceMale01", "PlayerVoiceFemale01"]}

SCHEDULE_TEXT = ("Hanscom Dr. -- in from Boston every 4th day.\n"
                 "Gate by noon. 3 brahmin, 2 guns. Sometimes 3.\n"
                 "Scrap, parts, a crate of something heavy.\n\n"
                 "Next one: 4 days from the last.\n"
                 "Guards at the DRMO change at dark.")
LETTER_TEXT = ("Dear Ma,\n\n"
               "I made it to Hanscom Field. The Devils are everything I hoped. The sergeant yells at "
               "me all day. I think he likes me.\n\n"
               "I have been practicing my salute in the window of the old club house. I can do it "
               "very fast now.\n\n"
               "Tell Pa I am going to be a paratrooper and that he was wrong about me.\n\n"
               "Your son,\nDunbar\n\n"
               "P.S. Please send socks.")
LOG = {
    10: "SSG Brannock says the caravans bringing scrap to the DRMO keep getting hit on the road in, and "
        "the raiders always know when. He thinks somebody in his recruiting line is counting trucks for "
        "them, and he wants me to find out who.",
    20: "Tom Kessler says he's a farmhand from up the road, but he knows which day the caravans come in.",
    30: "Kessler's footlocker had a caravan schedule in it, in his handwriting.",
    50: "I told Brannock it's Kessler, and showed him why.",
    60: "I handed Tom Kessler over to the Devils. Nobody's saying what happened to him, and I didn't ask.",
}
OBJ_10 = "Find the scout in Brannock's line"
OBJ_20 = "Tell Brannock who the scout is"

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsLeak" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)


def master(fid, typ):
    """A record from Fallout4.esm, by its form ID, read straight from the file."""
    import re, zlib
    d = MASTER
    for m in re.finditer(re.escape(typ.encode() + b"") , d):
        p = m.start()
        if struct.unpack_from("<I", d, p + 12)[0] == fid:
            sz, fl = struct.unpack_from("<II", d, p + 4)
            b = d[p + 24:p + 24 + sz]
            return zlib.decompress(b[4:]) if fl & 0x40000 else b
    raise KeyError(f"{typ} {fid:08X}")


MASTER = open("C:/Steam/steamapps/common/Fallout 4/Data/Fallout4.esm", "rb").read()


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


def group(label, before=None):
    g = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if g:
        return g[0]
    g = new_group(label, 0)
    at = [i for i, n in enumerate(top) if isinstance(n, Group) and n.gtype == 0 and n.label == before]
    top.insert(at[0] if at else len(top), g)
    return g


prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_alias = lambda name, quest, alias: [name, 1, 1, struct.pack("<HhI", 0, alias, quest)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]
vmad = lambda script, props: vmadlib.build(6, 2, [[script, 0, props]], b"")


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


quest_fid = new_fid()
brannock = by_edid["DevilsBrannock"]
rank, recruiting, breach = by_edid["DevilsNateRank"], by_edid["DevilsRecruiting"], by_edid["DevilsBreach"]
after, trust = by_edid["DevilsRecruitAfter"], by_edid["DevilsTrust"]

# --- The proof count ---------------------------------------------------------------------------
proof = new_rec("GLOB", new_fid(), [(b"EDID", z("DevilsLeakProof")), (b"FNAM", b"s"),
                                    (b"FLTV", struct.pack("<f", 0.0))])
group(b"GLOB").kids.append(proof)

# --- The notes ---------------------------------------------------------------------------------
nd = dict(sublist(master(NOTE, "BOOK")))


def note(e, name, text, script=None):
    s = [(b"EDID", z(e))]
    if script:
        s.append((b"VMAD", script))
    s += [(b"OBND", nd[b"OBND"]), (b"PTRN", nd[b"PTRN"]), (b"FULL", z(name)), (b"MODL", nd[b"MODL"]),
          (b"MODT", nd[b"MODT"]), (b"DESC", z(text)), (b"DATA", nd[b"DATA"]), (b"DNAM", nd[b"DNAM"]),
          (b"CNAM", nd[b"CNAM"]), (b"INAM", nd[b"INAM"])]
    r = new_rec("BOOK", new_fid(), s)
    group(b"BOOK").kids.append(r)
    return r


schedule = note("DevilsLeakSchedule", "Caravan Schedule", SCHEDULE_TEXT,
                vmad("DevilsLeakNote", [prop_obj("Leak", quest_fid)]))
letter = note("DevilsLeakLetter", "Dunbar's Letter Home", LETTER_TEXT)

# --- The recruits and their footlockers -------------------------------------------------------
bd = sublist(brannock.body())
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
bref = [k for k in g8.kids if isinstance(k, Rec) and k.type == "ACHR"
        and dict(sublist(k.body()))[b"NAME"] == fid4(brannock.fid)][0]
bx, by, bz, _, _, brz = struct.unpack("<6f", dict(sublist(bref.body()))[b"DATA"])
out = (math.sin(brz), math.cos(brz))            # the way he faces: the line runs out from him
side = (out[1], -out[0])
hs = load_heights(top, HANSCOM)
fl = dict(sublist(master(FOOTLOCKER, "CONT")))
CONTENTS = {"tom": [(schedule.fid, 1), (FLARE, 1), (CRAM, 1)],
            "vic": [(CRAM, 3), (INSTAMASH, 2), (MAC, 2), (SALISBURY, 1)],
            "dunbar": [(letter.fid, 1), (SUGARBOMBS, 1)],
            "skeeter": [(JET, 3)]}
npcs, refs, lockers = [], [], []
for k, (e, name, face, outfit, key) in enumerate(RECRUITS):
    s = []
    for t, v in bd:
        if t == b"EDID":
            v = z(e)
        elif t == b"FULL":
            v = z(name)
        elif t == b"TPLT":
            v = fid4(face)
        elif t == b"TPTA":
            v = fid4(face) + v[4:]
        elif t == b"DOFT":
            v = fid4(outfit)
        s.append((t, v))
    npc = new_rec("NPC_", new_fid(), s)
    group(b"NPC_").kids.append(npc)
    npcs.append(npc)
    d = FIRST + SPACING * k
    x, y = bx + d * out[0], by + d * out[1]
    face_back = math.atan2(-out[0], -out[1])     # facing Brannock
    ref = new_rec("ACHR", new_fid(), [(b"NAME", fid4(npc.fid)),
                                      (b"DATA", struct.pack("<6f", x, y, height_at(hs, x, y) + 16, 0, 0, face_back))],
                  flags=0x400)
    g8.kids.append(ref)
    refs.append(ref)
    cont = new_rec("CONT", new_fid(), [
        (b"EDID", z(e.replace("DevilsRecruit", "DevilsLocker"))), (b"OBND", fl[b"OBND"]), (b"PTRN", fl[b"PTRN"]),
        (b"FULL", z(f"{name.split()[-1]}'s Footlocker")), (b"MODL", fl[b"MODL"]), (b"MODT", fl[b"MODT"]),
        (b"COCT", struct.pack("<I", len(CONTENTS[key])))]
        + [(b"CNTO", struct.pack("<II", f, n)) for f, n in CONTENTS[key]]
        + [(b"DATA", fl[b"DATA"]), (b"SNAM", fl[b"SNAM"]), (b"QNAM", fl[b"QNAM"])])
    group(b"CONT").kids.append(cont)
    lx, ly = x + SIDE * side[0], y + SIDE * side[1]
    locker = new_rec("REFR", new_fid(), [(b"NAME", fid4(cont.fid)), (b"XOWN", fid4(npc.fid) + bytes(8)),
                                         (b"DATA", struct.pack("<6f", lx, ly, height_at(hs, lx, ly), 0, 0, face_back))],
                     flags=0x400)
    g8.kids.append(locker)
    lockers.append(locker)

# --- Dialogue -----------------------------------------------------------------------------------
children = new_group(quest_fid, 10)
lines = []


def info(responses, emotion, voice, conds=(), prompt=None, scene=None, script=None, flags=0):
    fid = new_fid()
    s = [(b"VMAD", script)] if script else []
    s.append((b"ENAM", struct.pack("<HH", flags, 0)))
    for n, text in enumerate(responses, 1):
        s += [trda(emotion, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    if prompt:
        s.append((b"RNAM", z(prompt)))
    s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s)


def topic(infos, snam=b"SCEN", data="00021000"):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest_fid)),
                                 (b"DATA", bytes.fromhex(data)), (b"SNAM", snam),
                                 (b"TIFC", struct.pack("<I", len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    children.kids += [dial, g]
    return fid


def scene(fid, name, alias, choices):
    """As esp_recruit_dialogue.py's: one phase, the speaker (alias), one player-dialogue action."""
    t = lambda k, i: fid4(choices[k][i]) if k in choices else fid4(0)
    s = [(b"EDID", z(name)), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
         (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(alias)), (b"LNAM", fid4(0)),
         (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(alias)),
         (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
         (b"PTOP", t("pos", 0)), (b"NTOP", t("neg", 0)), (b"NETO", t("neu", 0)), (b"QTOP", t("que", 0)),
         (b"NPOT", t("pos", 1)), (b"NNGT", t("neg", 1)), (b"NNUT", t("neu", 1)), (b"NQUT", t("que", 1)),
         (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest_fid)), (b"INAM", fid4(1)),
         (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]
    children.kids.append(new_rec("SCEN", fid, s))


def stage(n, objective=-1, xp=0):
    props = [prop_obj("MyQuest", quest_fid), prop_int("StageToSet", n), prop_int("XP", xp)]
    if objective >= 0:
        props.append(prop_int("ObjectiveToShow", objective))
    return vmad("DevilsTopicStage", props)


def player(text):
    return topic([info([text], NEUTRAL, P, prompt=text)])


speaker = lambda alias: [ctda(GET_IS_ALIAS_REF, alias, 1.0)]
done = lambda q, n, v=1.0: ctda(GET_STAGE_DONE, q, v, n)

# Brannock (alias 0).
ask, report, accuse, decide = new_fid(), new_fid(), new_fid(), new_fid()
him = speaker(0)
scene(ask, "DevilsLeakAsk", 0, {
    "pos": (player("I'll find him."),
            topic([info(["Good. Talk to 'em. Look in their footlockers. Watch where they go at night. And keep it "
                         "quiet: a rat that knows he's smelled runs."], NEUTRAL, B, him, script=stage(10, 10))])),
    "que": (player("How do you know it's one of them?"),
            topic([info(["'Cause the hits started the week the line did. Raiders don't get lucky that regular."],
                        IRRITATED, B, him, scene=ask)])),
    "neu": (player("Why not do it yourself?"),
            topic([info(["'Cause they know my face, and they smile at it. You, they'll talk to. You're nobody yet."],
                        AMUSED, B, him, scene=ask)])),
    "neg": (player("Not my problem."),
            topic([info(["Your call. The rat'll still be here when you change your mind."], IRRITATED, B, him,
                        script=stage(5))])),
})
scene(report, "DevilsLeakReport", 0, {
    "pos": (player("I know who it is."), topic([info(["Do you now. Who?"], NEUTRAL, B, him, scene=accuse)])),
    "neg": (player("Not yet."), topic([info(["Then why are you standing here talking to me?"], IRRITATED, B, him)])),
    "que": (player("What do we know?"),
            topic([info(["Caravans get hit on the road in, and the raiders know which day. Somebody in that line "
                         "counts trucks. Talk to 'em, look in their footlockers, watch where they go at night."],
                        NEUTRAL, B, him, scene=report)])),
    "neu": (player("Something else."), topic([info(["What?"], NEUTRAL, B, him, scene=after.fid)])),
})
NO_PROOF = "Bring me something I can hang a man on."
scene(accuse, "DevilsLeakAccuse", 0, {
    "pos": (player("It's Kessler."),
            topic([info(["Kessler. Farm boy who knows the caravan days, and keeps their schedule in his footlocker.",
                         "That'll do."], NEUTRAL, B,
                        him + [ctda(GET_GLOBAL, proof.fid, 2.0, op=0x60)], script=stage(50), scene=decide),
                   info(["Kessler? Quiet one. Answers when he's spoken to, gives nobody any grief. Could be.", NO_PROOF],
                        NEUTRAL, B, him)])),
    "neu": (player("It's Vic."),
            topic([info(["Vic's a jackass. If being a jackass made you a spy, I'd have to shoot half the Devils.",
                         NO_PROOF], AMUSED, B, him)])),
    "que": (player("It's Dunbar."),
            topic([info(["Dunbar? That kid'd salute a raider if it had stripes on. He's loud, he ain't sneaky.",
                         NO_PROOF], AMUSED, B, him)])),
    "neg": (player("It's Skeeter."),
            topic([info(["Skeeter couldn't keep a schedule if you tattooed it on his hand. He's a Jet-head, not a "
                         "spy.", NO_PROOF], IRRITATED, B, him)])),
})
scene(decide, "DevilsLeakDecide", 0, {
    "pos": (player("He's all yours."),
            topic([info(["Good. Now get gone. You don't want to see this part."], NEUTRAL, B, him,
                        script=stage(60, xp=75))])),
    "que": (player("What happens to him?"),
            topic([info(["Same thing happens to anybody who sells out the Devils. You don't need the details."],
                        NEUTRAL, B, him, scene=decide)])),
    "neg": (player("Give me a minute."), topic([info(["A minute's all he's got."], IRRITATED, B, him)])),
})

# The recruits (aliases 1 to 4): where from, why join, anything odd, that's all.
TALK = {
    "tom": ("Help you with something?", [
        ("pos", "Where are you from?", ["Little place up the road, past the Old North Bridge. Farm, mostly. Got "
                                        "tired of eating mutfruit for every meal."], NEUTRAL),
        ("neu", "Why join the Devils?", None, NEUTRAL),
        ("que", "Seen anything odd around here?", ["Skeeter sneaks out to the fence some nights. Probably "
                                                   "nothing. Probably Jet."], NEUTRAL),
        ("neg", "That's all.", ["Sure thing."], NEUTRAL)]),
    "vic": ("What.", [
        ("pos", "Where are you from?", ["I answer to the sergeant. You ain't him. Beat it."], IRRITATED),
        ("neu", "Why join the Devils?", ["Three squares and nobody asking me questions. Till now."], IRRITATED),
        ("que", "Seen anything odd around here?", ["Yeah. You. Still talking."], IRRITATED),
        ("neg", "That's all.", ["Thank God."], IRRITATED)]),
    "dunbar": ("SIR! Recruit Dunbar, reporting, SIR!", [
        ("pos", "Where are you from?", ["Sir, yes sir!"], NEUTRAL),
        ("neu", "Why join the Devils?", ["Sir, yes sir!"], NEUTRAL),
        ("que", "At ease. Talk like a person.", ["Sir... Lexington, sir! Joined 'cause the Devils are the only ones "
                                                 "who ever won anything, sir!",
                                                 "And Skeeter goes out to the fence at night, sir! I think he's "
                                                 "lonely, sir!"], NEUTRAL),
        ("neg", "Carry on.", ["SIR, YES SIR!"], NEUTRAL)]),
    "skeeter": ("Oh hey. Hey. You're... yeah. Hey.", [
        ("pos", "Where are you from?", ["From? From, uh... south. Southish. There was a dog. Did I say the dog? "
                                        "Man, it's bright out here."], AMUSED),
        ("neu", "Why join the Devils?", ["They got, like... walls, you know? I like a wall. Walls don't move. "
                                         "Usually."], AMUSED),
        ("que", "Seen anything odd around here?", ["Odd? Everything's odd, man. That Kessler guy counts trucks. "
                                                   "Like, counts 'em. Out loud. Who counts trucks?"], AMUSED),
        ("neg", "That's all.", ["Cool. Cool cool cool."], AMUSED)]),
}
greetings = []
signed = [ctda(GET_GLOBAL, rank.fid, 1.0, op=0x60)]
for k, (e, name, face, outfit, key) in enumerate(RECRUITS):
    alias = k + 1
    talk = new_fid()
    me = speaker(alias)
    hello, choices = TALK[key]
    chosen = {}
    for slot, prompt, answer, emo in choices:
        loop = None if slot == "neg" else talk
        if answer is None:                       # Kessler's "Why join?": the slip, once the quest's on
            infos = [info(["Steady chow, boots that fit. And the caravans come up Hanscom Drive every fourth day, "
                           "regular as rain. Figured anybody that organized can feed me."], NEUTRAL, key,
                          me + [done(quest_fid, 10)], scene=loop, script=stage(20)),
                     info(["Steady chow, boots that fit. Same as everybody."], NEUTRAL, key, me, scene=loop)]
        else:
            infos = [info(answer, emo, key, me, scene=loop)]
        chosen[slot] = (player(prompt), topic(infos))
    scene(talk, f"DevilsLeakTalk{name.split()[-1]}", alias, chosen)
    greetings.append(info([hello], NEUTRAL, key, [ctda(GET_IS_ID, npcs[k].fid, 1.0)], scene=talk,
                          flags=REQUIRES_ACTIVATION))

# Brannock's greetings, first match wins: asking, asking again, the report, the choice.
is_him = ctda(GET_IS_ID, brannock.fid, 1.0)
breach_asked = [ctda(GET_STAGE_DONE, breach.fid, 1.0, 5, op=0x01), done(breach.fid, 10)]
greetings[:0] = [
    info(["Hold on. Something else.",
          "Caravans bringing scrap to the DRMO keep getting hit on the road in. Raiders know which day, which road, "
          "how many guns.",
          "Somebody in my line is counting trucks for them. Find out who."], IRRITATED, B,
         [is_him] + signed + breach_asked + [done(quest_fid, 5, 0.0), done(quest_fid, 10, 0.0)], scene=ask,
         flags=REQUIRES_ACTIVATION),
    info(["Changed your mind about my rat?"], NEUTRAL, B,
         [is_him, done(quest_fid, 5), done(quest_fid, 10, 0.0)], scene=ask, flags=REQUIRES_ACTIVATION),
    info(["Well? Found my rat?"], NEUTRAL, B,
         [is_him, done(quest_fid, 10), done(quest_fid, 50, 0.0)], scene=report, flags=REQUIRES_ACTIVATION),
    info(["Kessler. What's it gonna be?"], NEUTRAL, B,
         [is_him, done(quest_fid, 50), done(quest_fid, 60, 0.0)], scene=decide, flags=REQUIRES_ACTIVATION),
]
topic(greetings, snam=b"GREE", data="00077400")

# --- The quest ----------------------------------------------------------------------------------
rd = dict(sublist(recruiting.body()))
dnam = bytearray(rd[b"DNAM"])
dnam[2] = PRIORITY                               # DNAM: flags (2), priority (1), ...
s = [(b"EDID", z("DevilsLeak")),
     (b"VMAD", vmad("DevilsLeak", [prop_obj("Proof", proof.fid), prop_obj("Trust", trust.fid),
                                   prop_obj("Schedule", schedule.fid), prop_alias("Scout", quest_fid, 1)])),
     (b"FULL", z("The Leak")), (b"DNAM", bytes(dnam)), (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b"")]
NOTES = {5: "Declined", 10: "Asked", 20: "Kessler's story", 30: "Kessler's schedule", 40: "The drop (part two)",
         50: "Accused", 60: "Handed over"}
for n in sorted(NOTES):
    s += [(b"INDX", struct.pack("<HBB", n, 0, 0)), (b"QSDT", b"\x01" if n == 60 else b"\x00"), (b"NAM2", z(NOTES[n]))]
    if n in LOG:
        s.append((b"CNAM", z(LOG[n])))
s += [(b"QOBJ", struct.pack("<H", 10)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ_10)),
      (b"QOBJ", struct.pack("<H", 20)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ_20)), (b"QSTA", struct.pack("<iII", 0, 0, 0)),
      (b"ANAM", fid4(1 + len(RECRUITS)))]
for alias, (aname, fid) in enumerate([("Brannock", brannock.fid)] + [(r[1].split()[-1], n.fid) for r, n in zip(RECRUITS, npcs)]):
    s += [(b"ALST", fid4(alias)), (b"ALID", z(aname)), (b"FNAM", fid4(0x200)), (b"ALUA", fid4(fid)),
          (b"VTCK", fid4(0)), (b"ALED", b"")]
quest = new_rec("QUST", quest_fid, s)
qtop = group(b"QUST")
qtop.kids += [quest, children]

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
VOICE.write_text(json.dumps({"voice_types": VOICES, "lines": lines}, indent=1))
seq = SEQ.read_bytes()
if fid4(quest_fid) not in [seq[i:i + 4] for i in range(0, len(seq), 4)]:
    SEQ.write_bytes(seq + fid4(quest_fid))
print(f"DevilsLeak {quest_fid:08X}; recruits " + ", ".join(f"{r[1]} {n.fid:08X} (ref {f.fid:08X})"
                                                         for r, n, f in zip(RECRUITS, npcs, refs)))
print(f"Brannock at {bx:.0f}, {by:.0f} facing {math.degrees(brz):.0f}; footlockers "
      + ", ".join(f"{l.fid:08X}" for l in lockers) + f"; {len(lines)} lines; {added} records and groups")
