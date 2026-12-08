"""Night at the recruiting station (the author, 2026-12-07: "Cots are there now, but not the
footlockers. And it's night and no one is doing anything but standing in line.").

  - The footlockers get fresh form IDs. A save keeps every persistent reference where it last was
    (see esp_fresh_refs.py), so a save that had seen them in the line or in Hangar 1715 drew them
    there, not at the cots. Nothing pointed at the old IDs.
  - Brannock's cot, past the recruits' along the same wall, owned by him.
  - Packages, ahead of the stay-in-line one (vanilla DefaultStayAtEditorLocation):
      DevilsRecruitSleep    22:00 for 8 hours, in his own cot (vanilla DefaultSleepNoLock24x8,
                            near Vic's cot instead of near the line)
      DevilsRecruitEvening  19:00 for 3 hours, sandbox around the cots (DefaultSandboxEditorLocation)
      DevilsBrannockSleep   midnight for 6 hours, in his cot: the sergeant's up later and up first.
    Part two's night walks go ahead of the sleep for Kessler and Skeeter.

Run after esp_leak_bunks.py, once.

    python esp_leak_night.py in.esp out.esp
"""
import math, re, struct, sys, zlib
from esplib import *

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
OLD_LOCKERS = [0x01012DE9, 0x01012DED, 0x01012DF1, 0x01012DF5]
SLEEP, SANDBOX, STAY = 0x00002F77, 0x00107AEA, 0x00003641
SW, NW = (24965.0, -23875.0), (25420.0, -20777.0)   # esp_leak_bunks.py's wall
FLOOR_Z = 327.1
BRANNOCK_ALONG, COT_IN = 1300.0, 115.0              # the recruits' are 500 to 1040 along (esp_leak_spread.py)
RECRUITS = ["Kessler", "Vic", "Dunbar", "Skeeter"]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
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


def top_group(label):
    gs = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if gs:
        return gs[0]
    g = Group.new(label) if hasattr(Group, "new") else None
    if g is None:
        raise SystemExit(f"no {label} group")
    top.append(g)
    return g


assert "DevilsRecruitSleep" not in by_edid, "already run"

# The footlockers: same records, new IDs.
for old in OLD_LOCKERS:
    r = recs[old]
    raw = bytearray(r.raw)
    new = new_fid()
    struct.pack_into("<I", raw, 12, new)
    r.__init__(bytes(raw))
    print(f"footlocker {old:08X} -> {new:08X}")

# Brannock's cot.
cot = by_edid["DevilsRecruitCot"]
brannock = by_edid["DevilsBrannock"]
L = math.hypot(NW[0] - SW[0], NW[1] - SW[1])
along = ((NW[0] - SW[0]) / L, (NW[1] - SW[1]) / L)
inward = (along[1], -along[0])
rz = math.atan2(inward[0], inward[1])
bx, by = SW[0] + BRANNOCK_ALONG * along[0] + COT_IN * inward[0], SW[1] + BRANNOCK_ALONG * along[1] + COT_IN * inward[1]
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and u32(n.label) == HANSCOM][0]
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and u32(k.label) == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]
bcot = new_rec("REFR", new_fid(), [(b"NAME", fid4(cot.fid)), (b"XOWN", fid4(brannock.fid) + bytes(8)),
                                   (b"DATA", struct.pack("<6f", bx, by, FLOOR_Z, 0, 0, rz))], flags=0x400)
g8.kids.append(bcot)
print(f"Brannock's cot {bcot.fid:08X} at {bx:.0f}, {by:.0f}")

# Vic's cot: the middle of the recruits' row.
vic_cot = [r for r in recs.values() if r.type == "REFR" and dict(sublist(r.body()))[b"NAME"] == fid4(cot.fid)
           and dict(sublist(r.body()))[b"XOWN"][:4] == fid4(by_edid["DevilsRecruitVic"].fid)][0]


def package(name, vanilla, hour, minutes, near, radius):
    s = sublist(master(vanilla, "PACK"))
    out = []
    for t, v in s:
        if t == b"EDID":
            v = z(name)
        elif t == b"PSDT":
            v = bytearray(v)
            v[0], v[3] = 0, hour                    # month byte 0: with FF a scheduled package never runs (tested)
            struct.pack_into("<i", v, 8, minutes)
            v = bytes(v)
        elif t == b"PLDT" and u32(v) == 3:          # near editor location -> near a reference
            v = struct.pack("<IIiI", 0, near, radius, 0)
        out.append((t, v))
    return new_rec("PACK", new_fid(), out)


packs = top_group(b"PACK")
sleep = package("DevilsRecruitSleep", SLEEP, 22, 8 * 60, vic_cot.fid, 400)
evening = package("DevilsRecruitEvening", SANDBOX, 19, 3 * 60, vic_cot.fid, 1000)
bsleep = package("DevilsBrannockSleep", SLEEP, 0, 6 * 60, bcot.fid, 150)
packs.kids += [sleep, evening, bsleep]


def give(npc, first):
    s = sublist(npc.body())
    assert any(t == b"PKID" and u32(v) == STAY for t, v in s), edid(npc)
    out = []
    for t, v in s:
        if t == b"PKID" and u32(v) == STAY:
            out += [(b"PKID", fid4(p.fid)) for p in first]
        out.append((t, v))
    npc.set_body(pack_subs(out))


for name in RECRUITS:
    give(by_edid[f"DevilsRecruit{name}"], [sleep, evening])
give(brannock, [bsleep])

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"PACK {sleep.fid:08X} DevilsRecruitSleep, {evening.fid:08X} DevilsRecruitEvening, {bsleep.fid:08X} DevilsBrannockSleep")
