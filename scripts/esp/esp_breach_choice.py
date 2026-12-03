"""Brannock asks; Nate can say no (the author, 2026-12-03: "you don't have an option but take the
quest. I've heard too many people bitch about that from Preston"; and after it, his After choices
came up, from the first conversation).

  - His breach greeting no longer sets the stage: it starts its own scene, DevilsRecruitBreach
    (in DevilsRecruiting, Brannock as alias 0): I'll fix it / Where is it? / Why me? / Not my
    problem. The questions loop back; the answers to the other two end the talk.
  - "I'll fix it.": his answer sets stage 10 (objective 10), as the greeting did.
  - "Not my problem.": his answer sets DevilsBreach's new stage 5 (declined; no log, so the quest
    doesn't show): he doesn't ask again. Coming near the breach after that still starts the raid
    and the quest (DevilsBreach.psc).

Appends the new lines to out/voice/lines_breach.json; then make_silent_voice.py.

    python esp_breach_choice.py in.esp out.esp
"""
import json, struct, sys
from pathlib import Path
from esplib import *
import vmadlib

TEMPLATE = 0x01008B42
NEUTRAL, IRRITATED, AMUSED = 0x000D755D, 0x000C8670, 0x000FA84D
GET_IS_ALIAS_REF, GET_STAGE_DONE = 566, 59
VOICE = Path("C:/source/repos/BraggMap/out/voice/lines_breach.json")
P, B = "player", "brannock"

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsRecruitBreach" not in by_edid, "already done"
recruiting, breach = by_edid["DevilsRecruiting"], by_edid["DevilsBreach"]
quest_fid = recruiting.fid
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
    hdr[8:12] = struct.pack("<I", label)
    struct.pack_into("<i", hdr, 12, gtype)
    added += 1
    return Group(bytes(hdr), [])


children = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 10
            and struct.unpack("<I", n.label)[0] == quest_fid][0]
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
prop_int = lambda name, v: [name, 3, 1, struct.pack("<i", v)]


def stage(n, objective=-1):
    props = [prop_obj("MyQuest", breach.fid), prop_int("StageToSet", n), prop_int("XP", 0)]
    if objective >= 0:
        props.append(prop_int("ObjectiveToShow", objective))
    return vmadlib.build(6, 2, [["DevilsTopicStage", 0, props]], b"")


def ctda(func, p1=0, value=1.0, p2=0, op=0x00):
    return (b"CTDA", struct.pack("<B3xfHHIIIIi", op, value, func, 0, p1, p2, 0, 0, -1))


def trda(emotion, n):
    return (b"TRDA", struct.pack("<II", emotion, n) + bytes.fromhex("00010000ffffffffffffffff"))


lines = []


def info(responses, emotion, voice, conds=(), prompt=None, scene=None, vmad=None):
    fid = new_fid()
    s = [(b"VMAD", vmad)] if vmad else []
    s.append((b"ENAM", struct.pack("<HH", 0, 0)))
    for n, text in enumerate(responses, 1):
        s += [trda(emotion, n), (b"NAM1", z(text)), (b"NAM2", b"\0"), (b"NAM3", b"\0"), (b"NAM4", b"\0")]
        lines.append({"fid": fid & 0xFFFFFF, "n": n, "text": text, "voice": voice})
    s += list(conds)
    if prompt:
        s.append((b"RNAM", z(prompt)))
    s += [(b"TSCE", fid4(scene)), (b"NAM0", z("Loop 1"))] if scene else [(b"NAM0", b"\0")]
    s.append((b"INAM", fid4(1)))
    return new_rec("INFO", fid, s)


def topic(infos):
    fid = new_fid()
    dial = new_rec("DIAL", fid, [(b"PNAM", struct.pack("<f", 50.0)), (b"QNAM", fid4(quest_fid)),
                                 (b"DATA", bytes.fromhex("00021000")), (b"SNAM", b"SCEN"),
                                 (b"TIFC", struct.pack("<I", len(infos)))])
    g = new_group(fid, 7)
    g.kids = list(infos)
    children.kids += [dial, g]
    return fid


def scene(fid, name, choices):
    """As esp_recruit_dialogue.py's: one phase, Brannock (alias 0), one player-dialogue action."""
    t = lambda k, i: fid4(choices[k][i]) if k in choices else fid4(0)
    s = [(b"EDID", z(name)), (b"FNAM", fid4(0x24)), (b"HNAM", b""), (b"NAM0", z("Loop 1")), (b"NEXT", b""),
         (b"NEXT", b""), (b"WNAM", fid4(0x1DB)), (b"HNAM", b""), (b"ALID", fid4(0)), (b"LNAM", fid4(0)),
         (b"DNAM", fid4(0x0A)), (b"ANAM", struct.pack("<H", 3)), (b"NAM0", b"\0"), (b"ALID", fid4(0)),
         (b"INAM", fid4(1)), (b"FNAM", fid4(0x228000)), (b"SNAM", fid4(0)), (b"ENAM", fid4(0)),
         (b"PTOP", t("pos", 0)), (b"NTOP", t("neg", 0)), (b"NETO", t("neu", 0)), (b"QTOP", t("que", 0)),
         (b"NPOT", t("pos", 1)), (b"NNGT", t("neg", 1)), (b"NNUT", t("neu", 1)), (b"NQUT", t("que", 1)),
         (b"DTGT", fid4(0)), (b"ANAM", b""), (b"PNAM", fid4(quest_fid)), (b"INAM", fid4(1)),
         (b"VNAM", struct.pack("<4I", 3, 3, 3, 3)), (b"XNAM", fid4(0))]
    children.kids.append(new_rec("SCEN", fid, s))


ask = new_fid()
him = [ctda(GET_IS_ALIAS_REF, 0, 1.0)]
pos = topic([info(["I'll fix it."], NEUTRAL, P, prompt="I'll fix it.")])
pos_a = topic([info(["Look at that. A volunteer. Bring junk; there's no hardware store."], AMUSED, B, him,
                    vmad=stage(10, 10))])
que = topic([info(["Where is it?"], NEUTRAL, P, prompt="Where is it?")])
que_a = topic([info(["South fence, below the DRMO. Can't miss it. If you do, wait a while: the raiders'll show you."],
                    IRRITATED, B, him, scene=ask)])
neu = topic([info(["Why me?"], NEUTRAL, P, prompt="Why me?")])
neu_a = topic([info(["'Cause you're standing here, and everybody else is smart enough not to be."],
                    IRRITATED, B, him, scene=ask)])
neg = topic([info(["Not my problem."], NEUTRAL, P, prompt="Not my problem.")])
neg_a = topic([info(["Didn't figure it would be. Fence'll still be broke when you change your mind."],
                    IRRITATED, B, him, vmad=stage(5))])
scene(ask, "DevilsRecruitBreach", {"pos": (pos, pos_a), "neu": (neu, neu_a), "que": (que, que_a),
                                   "neg": (neg, neg_a)})

# The greeting: no stage of its own, not once he's declined, and on to the new scene.
greet = [r for r in recs.values() if r.type == "INFO" and b"hole in the south fence" in r.body()][0]
s = [(t, v) for t, v in sublist(greet.body()) if t != b"VMAD"]
at = max(i for i, (t, _) in enumerate(s) if t == b"CTDA") + 1
s.insert(at, ctda(GET_STAGE_DONE, breach.fid, 0.0, 5))
s = [(t, fid4(ask) if t == b"TSCE" else v) for t, v in s]
greet.set_body(pack_subs(s))

# Stage 5 in DevilsBreach, before 10: no log entry.
s = sublist(breach.body())
at = [t for t, _ in s].index(b"INDX")
s[at:at] = [(b"INDX", struct.pack("<HBB", 5, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Declined"))]
breach.set_body(pack_subs(s))

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
spec = json.loads(VOICE.read_text())
spec["voice_types"][P] = ["PlayerVoiceMale01", "PlayerVoiceFemale01"]
spec["lines"] += lines
VOICE.write_text(json.dumps(spec, indent=1))
print(f"DevilsRecruitBreach {ask:08X}; greeting {greet.fid:08X} now starts it; {len(lines)} lines; stage 5 in DevilsBreach")
