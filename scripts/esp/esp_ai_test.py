"""Debugging (2026-12-07): the recruits kept running their stay-in-line package at night, in a save
and in a fresh world alike (DevilsAIWatch's log). One test splits it: each recruit gets a different
always-on package first in his list.

  Vic      vanilla DefaultSandboxEditorLocation, untouched: is his own list used at all?
  Dunbar   a copy of it, only renamed (DevilsTestSandboxCopy): does copying a package break it?
  Skeeter  a copy, near Vic's cot, radius 1000 (DevilsTestSandboxNear): does the location?
  Kessler  as he is (sleep at 22:00): the schedule.
Vic and Dunbar wandered near the line, Skeeter went to the bunks: the list is used, copies and
near-reference both work. Round two: Vic and Dunbar a sandbox near the cots scheduled 00:00 for
24 hours (month byte 00 and FF), Skeeter vanilla's sleep with no schedule.

--off takes the test packages off the recruits again (the records stay, unused).

    python esp_ai_test.py in.esp out.esp [--off]
"""
import re, struct, sys, zlib
from esplib import *

SANDBOX = 0x00107AEA
src, dst = sys.argv[1:3]
off = "--off" in sys.argv
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
fid4 = lambda f: struct.pack("<I", f)
u32 = lambda b: struct.unpack("<I", b[:4])[0]
added = 0


def master(fid, typ):
    d = open("C:/Steam/steamapps/common/Fallout 4/Data/Fallout4.esm", "rb").read()
    for m in re.finditer(re.escape(typ.encode()), d):
        p = m.start()
        if struct.unpack_from("<I", d, p + 12)[0] == fid:
            sz, fl = struct.unpack_from("<II", d, p + 4)
            b = d[p + 24:p + 24 + sz]
            return zlib.decompress(b[4:]) if fl & 0x40000 else b


def package(name, near=None, psdt=None, base=SANDBOX):
    global nxt, added
    if name in by_edid:
        return by_edid[name]
    out = []
    for t, v in sublist(master(base, "PACK")):
        if t == b"EDID":
            v = name.encode() + b"\0"
        elif t == b"PLDT" and near:
            v = struct.pack("<IIiI", 0, near, 1000 if base == SANDBOX else 400, 0)
        elif t == b"PSDT" and psdt:
            v = bytes.fromhex(psdt)
        out.append((t, v))
    body = pack_subs(out)
    hdr = bytearray(recs[0x01008B42].raw[:24])
    hdr[0:4] = b"PACK"
    struct.pack_into("<III", hdr, 4, len(body), 0, 0x01000000 | nxt)
    nxt += 1
    added += 1
    r = Rec(bytes(hdr) + body)
    [n for n in top if isinstance(n, Group) and n.label == b"PACK"][0].kids.append(r)
    return r


vic_cot = [r for r in recs.values() if r.type == "REFR" and dict(sublist(r.body()))[b"NAME"] == fid4(by_edid["DevilsRecruitCot"].fid)
           and dict(sublist(r.body())).get(b"XOWN", b"")[:4] == fid4(by_edid["DevilsRecruitVic"].fid)][0]
copy_, near_ = package("DevilsTestSandboxCopy"), package("DevilsTestSandboxNear", vic_cot.fid)
# Round two: scheduled 00:00 for 24 hours (month byte FF and 00), and sleep with no schedule.
day_ff = package("DevilsTestSandboxDayFF", vic_cot.fid, "ffff0000ff000000a0050000")
day_00 = package("DevilsTestSandboxDay00", vic_cot.fid, "00ff0000ff000000a0050000")
sleep_ = package("DevilsTestSleepAlways", vic_cot.fid, "00ff00ffff00000000000000", base=0x00002F77)
TEST = {"DevilsRecruitVic": day_00.fid, "DevilsRecruitDunbar": day_ff.fid, "DevilsRecruitSkeeter": sleep_.fid}
ALL = {SANDBOX, copy_.fid, near_.fid, day_ff.fid, day_00.fid, sleep_.fid}
for name, pack in TEST.items():
    npc = by_edid[name]
    s = sublist(npc.body())
    s = [(t, v) for t, v in s if not (t == b"PKID" and u32(v) in ALL)]
    if not off:
        k = [i for i, (t, v) in enumerate(s) if t == b"PKID"][0]
        s.insert(k, (b"PKID", fid4(pack)))
    npc.set_body(pack_subs(s))
    print(name, [f"{u32(v):08X}" for t, v in s if t == b"PKID"])
tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
