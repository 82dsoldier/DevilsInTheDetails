"""The 34-foot tower's trolley and risers (the author, 2026-11-30: "Let's do the harness and
trolley"; make_tower.py's TowerTrolley.nif and TowerRisers.nif).

  - DevilsTowerTrolley (ACTI, no name, so no prompt; no collision): a pulley block on the cable,
    waiting just past its anchor over the door. Persistent, placed as the tower is.
  - DevilsTowerRisers (ACTI, the same): two olive drab risers hanging from the trolley to his
    shoulders. Persistent, at the trolley, initially disabled: the script shows them as the
    harness catches him.
  - The tower door's script (DevilsTowerDoor) gets Trolley, Risers and Harness (his feet under
    the cable, game units): the trolley runs out over him as he falls, and rides the cable over
    him, the risers with it.

Places them from the tower's own reference (its position and heading), checked against the
ride's Caught marker. Run once.

    python esp_tower_trolley.py in.esp out.esp
"""
import json, math, struct, sys
from esplib import *
import vmadlib

TEMPLATE = 0x01008B42
TOWER = "C:/source/repos/BraggMap/out/hanscom/tower.json"

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsTowerTrolley" not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
tw = json.load(open(TOWER))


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
base = lambda r: struct.unpack("<I", dict(sublist(r.body()))[b"NAME"])[0]
pos = lambda r: struct.unpack("<6f", dict(sublist(r.body()))[b"DATA"])


def add_props(rec, script, props):
    s = sublist(rec.body())
    ver_, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
    for sc in scripts:
        if sc[0] == script:
            names = {p[0] for p in props}
            sc[2] = [p for p in sc[2] if p[0] not in names] + props
    rec.set_body(pack_subs([(t, vmadlib.build(ver_, fmt, scripts, rest) if t == b"VMAD" else v) for t, v in s]))


# The tower's frame, from its reference; checked against the Caught marker.
tower = by_edid["DevilsTower34"]
tower_ref = [r for r in recs.values() if r.type == "REFR" and base(r) == tower.fid][0]
X, Y, Z, _, _, t = pos(tower_ref)
world = lambda mx, my, mz: (X + mx * math.cos(t) + my * math.sin(t), Y - mx * math.sin(t) + my * math.cos(t), Z + mz)
caught = by_edid["DevilsTowerRideCaught"]
got = world(*tw["path"]["caught"])
assert all(abs(a - b) < 1.0 for a, b in zip(got, pos(caught)[:3])), (got, pos(caught))

# Beside the ride's platform, in the persistent cell.
ride = by_edid["DevilsTowerRide"]
ride_ref = [r for r in recs.values() if r.type == "REFR" and base(r) == ride.fid][0]
g8 = [sib for n, sib, *_ in walk(top) if n is ride_ref][0]


def acti(name, nif, bounds):
    r = new_rec("ACTI", new_fid(), [(b"EDID", z(name)), (b"OBND", struct.pack("<6h", *bounds)),
                                    (b"MODL", z(nif)), (b"FNAM", b"\x00\x00")])
    group(b"ACTI").kids.append(r)
    return r


px, py, pz = world(*tw["trolley_park"])
trolley = acti("DevilsTowerTrolley", tw["trolley_nif"], tw["trolley_bounds"])
risers = acti("DevilsTowerRisers", tw["risers_nif"], tw["risers_bounds"])
place = struct.pack("<6f", px, py, pz, 0, 0, t)
trolley_ref = new_rec("REFR", new_fid(), [(b"EDID", z("DevilsTowerTrolleyRef")), (b"NAME", fid4(trolley.fid)),
                                          (b"DATA", place)], 0x400)
risers_ref = new_rec("REFR", new_fid(), [(b"EDID", z("DevilsTowerRisersRef")), (b"NAME", fid4(risers.fid)),
                                         (b"DATA", place)], 0x400 | 0x800)
g8 += [trolley_ref, risers_ref]

obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]
add_props(by_edid["DevilsTowerDoorExit"], "DevilsTowerDoor",
          [obj("Trolley", trolley_ref.fid), obj("Risers", risers_ref.fid),
           ["Harness", 4, 1, struct.pack("<f", tw["harness"])]])

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"trolley {trolley.fid:08X} ref {trolley_ref.fid:08X}, risers {risers.fid:08X} ref {risers_ref.fid:08X} "
      f"at {px:.0f}, {py:.0f}, {pz:.0f}; harness {tw['harness']}")
