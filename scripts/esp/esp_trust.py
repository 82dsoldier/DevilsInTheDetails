"""The Devils' trust (the author, 2026-11-30): a count of the tasks done for the Devils toward the
settlement, shown to the player as an objective, and jump school is one of them ("it officially
makes them airborne"). Decided: visible ("Earn the Devils' trust (1/3)"), any 3 of the 4 (jump
school, the recruits, the leak, the fence breach), and jump school counts on passing the tower.

  - Globals DevilsTrustCount (the count, 0; not DevilsTrust, the quest's editor ID: a clash
    showed "[..]") and DevilsTrustGoal (3; one number to change).
  - Quest DevilsTrust, "Sympathy for the Devils": start-game enabled, script DevilsTrust (Earn(n) counts
    task n once). Stage 10 (the first task) shows objective 10, "Earn the Devils' trust (n/3)",
    the numbers from the globals (QTGL); stage 100 (trusted) completes it, and the quest.
  - The tower door's script (DevilsTowerDoor) gets the quest as Trust: passing calls Earn(0).
    A save where the tower was passed already counts it when the quest starts (OnInit).

    python esp_trust.py in.esp out.esp
"""
import struct, sys
from esplib import *
import vmadlib

TEMPLATE = 0x01008B42
GOAL = 3
OBJ = "Earn the Devils' trust (<Global=DevilsTrustCount>/<Global=DevilsTrustGoal>)"
LOG_10 = ("The Devils don't give anything away. But they keep count of who's been useful to them, and "
          "being useful to them looks like it might pay.")
LOG_100 = "The Devils trust me now, as far as they trust anyone. Somebody up the chain should hear about it."

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsTrust" not in by_edid, "already done"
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
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]


def add_props(rec, script, props):
    s = sublist(rec.body())
    ver_, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
    for sc in scripts:
        if sc[0] == script:
            names = {p[0] for p in props}
            sc[2] = [p for p in sc[2] if p[0] not in names] + props
    rec.set_body(pack_subs([(t, vmadlib.build(ver_, fmt, scripts, rest) if t == b"VMAD" else v) for t, v in s]))


trust = new_rec("GLOB", new_fid(), [(b"EDID", z("DevilsTrustCount")), (b"FNAM", b"s"), (b"FLTV", struct.pack("<f", 0))])
goal = new_rec("GLOB", new_fid(), [(b"EDID", z("DevilsTrustGoal")), (b"FNAM", b"s"),
                                   (b"FLTV", struct.pack("<f", GOAL))])
group(b"GLOB").kids += [trust, goal]

recruiting = by_edid["DevilsRecruiting"]
rd = dict(sublist(recruiting.body()))
quest_fid = new_fid()
script = vmadlib.build(6, 2, [["DevilsTrust", 0, [prop_obj("Trust", trust.fid), prop_obj("TrustGoal", goal.fid),
                                                 prop_obj("Recruiting", recruiting.fid)]]], b"")
quest = new_rec("QUST", quest_fid, [
    (b"EDID", z("DevilsTrust")), (b"VMAD", script), (b"FULL", z("Sympathy for the Devils")),
    (b"DNAM", rd[b"DNAM"]),             # "All the Way"'s: start-game enabled, a side quest
    (b"QTGL", fid4(trust.fid)), (b"QTGL", fid4(goal.fid)),
    (b"FLTR", z("DevilsInTheDetails\\")), (b"NEXT", b""),
    (b"INDX", struct.pack("<HBB", 10, 0, 0)), (b"QSDT", b"\x00"), (b"NAM2", z("Counted")), (b"CNAM", z(LOG_10)),
    (b"INDX", struct.pack("<HBB", 100, 0, 0)), (b"QSDT", b"\x01"), (b"NAM2", z("Trusted")),
    (b"CNAM", z(LOG_100)),
    (b"QOBJ", struct.pack("<H", 10)), (b"FNAM", fid4(0)), (b"NNAM", z(OBJ)),
    (b"ANAM", fid4(0)),
])
group(b"QUST").kids.append(quest)

add_props(by_edid["DevilsTowerDoorExit"], "DevilsTowerDoor", [prop_obj("Trust", quest_fid)])

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"DevilsTrust {trust.fid:08X}, DevilsTrustGoal {goal.fid:08X} ({GOAL}), quest DevilsTrust {quest_fid:08X}")
