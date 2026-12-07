"""Every scheduled package of the plugin's own, its schedule's first byte (the month) 0.

With FF there a scheduled package never runs (tested 2026-12-07: a sandbox scheduled 00:00 for 24
hours ran with 00 and never with FF; Fallout4.esm has both, and it was copied from vanilla's
DefaultSleepNoLock24x8). esp_leak_night.py and esp_leak_walks.py wrote FF; they write 0 now.
Also takes esp_ai_test.py's test packages off the recruits and out of the plugin. Safe to rerun.

    python esp_package_month.py in.esp out.esp
"""
import struct, sys
from esplib import *

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
u32 = lambda b: struct.unpack("<I", b[:4])[0]
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
recs = [n for n, *_ in walk(top) if isinstance(n, Rec)]
test = {r.fid for r in recs if r.type == "PACK" and edid(r).startswith("DevilsTest")}
for r in recs:
    if r.type == "PACK" and r.fid not in test:
        s = sublist(r.body())
        d = dict(s)
        ps = d.get(b"PSDT")
        if ps and ps[0] == 0xFF and struct.unpack_from("<i", ps, 8)[0] > 0:
            r.set_body(pack_subs([(t, b"\0" + v[1:] if t == b"PSDT" else v) for t, v in s]))
            print(f"{r.fid:08X} {edid(r)}: month byte 0")
    if r.type == "NPC_":
        s = sublist(r.body())
        keep = [(t, v) for t, v in s if not (t == b"PKID" and u32(v) in test)]
        if len(keep) != len(s):
            r.set_body(pack_subs(keep))
            print(f"{edid(r)}: test package off")
g = [n for n in top if isinstance(n, Group) and n.label == b"PACK"][0]
gone = [k for k in g.kids if isinstance(k, Rec) and k.fid in test]
g.kids = [k for k in g.kids if k not in gone]
tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec - len(gone), nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"{len(gone)} test packages removed")
