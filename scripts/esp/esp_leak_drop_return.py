"""Kessler walks to the drop and walks back (the author, 2026-12-09: "He should walk there and walk
back."). His drop package was a sandbox 150 round the mailbox for 90 minutes: he hung about it, and
on 2026-12-08 he wandered off the navmesh beside the jump school and was stuck there for good.

Now a global, DevilsKesslerDropDone, ends it: the package runs only while it's 0, and
DevilsLeakDrop.psc sets it to 1 as soon as he reaches the mailbox (leaving the note if it's due) and
re-evaluates his packages, so he goes back to his cot. The script sets it back to 0 outside the drop
hours, ready for the next night.

    python esp_leak_drop_return.py in.esp out.esp
"""
import struct, sys
from esplib import *
import vmadlib

TEMPLATE = 0x01008B42
GET_GLOBAL_VALUE = 74

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsKesslerDropDone" not in by_edid, "already done"
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)

body = pack_subs([(b"EDID", z("DevilsKesslerDropDone")), (b"FNAM", b"s"), (b"FLTV", struct.pack("<f", 0))])
hdr = bytearray(recs[TEMPLATE].raw[:24])
hdr[0:4] = b"GLOB"
gfid = 0x01000000 | nxt
nxt += 1
struct.pack_into("<III", hdr, 4, len(body), 0, gfid)
glob = Rec(bytes(hdr) + body)
[n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == b"GLOB"][0].kids.append(glob)

# The package: only while the global is 0 (the condition goes after PSDT, as vanilla's).
pack = by_edid["DevilsKesslerDrop"]
cond = (b"CTDA", struct.pack("<B3xfHHIIIIi", 0x00, 0.0, GET_GLOBAL_VALUE, 0, gfid, 0, 0, 0, -1))
s = []
for t, v in sublist(pack.body()):
    s.append((t, v))
    if t == b"PSDT":
        s.append(cond)
pack.set_body(pack_subs(s))

# His script: the global as property Done.
kessler = by_edid["DevilsRecruitKessler"]
s = sublist(kessler.body())
vver, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
sc = [x for x in scripts if x[0] == "DevilsLeakDrop"][0]
sc[2].append(["Done", 1, 1, struct.pack("<HhI", 0, -1, gfid)])
kessler.set_body(pack_subs([(t, vmadlib.build(vver, fmt, scripts, rest) if t == b"VMAD" else v) for t, v in s]))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + 1, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"GLOB DevilsKesslerDropDone {gfid:08X}; DevilsKesslerDrop runs only while it's 0; Kessler's script has it")
