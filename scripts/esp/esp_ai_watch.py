"""Debugging: put DevilsAIWatch.psc (logs each actor's running package) on Brannock and the four
recruits, or with --off take it off again. Leaves their other scripts alone.

    python esp_ai_watch.py in.esp out.esp [--off]
"""
import struct, sys
from esplib import *
import vmadlib

GAMEHOUR = 0x00000038
NAMES = ["DevilsBrannock", "DevilsRecruitKessler", "DevilsRecruitVic", "DevilsRecruitDunbar", "DevilsRecruitSkeeter"]
src, dst = sys.argv[1:3]
off = "--off" in sys.argv
top = parse(open(src, "rb").read())
recs = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "NPC_"]
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
for r in recs:
    if edid(r) not in NAMES:
        continue
    s = sublist(r.body())
    v = dict(s).get(b"VMAD")
    ver, fmt, scripts, rest = vmadlib.parse(v) if v else (6, 2, [], b"")
    scripts = [x for x in scripts if x[0] != "DevilsAIWatch"]
    if not off:
        scripts.append(["DevilsAIWatch", 0, [["GameHour", 1, 1, struct.pack("<HhI", 0, -1, GAMEHOUR)]]])
    s = [(t, x) for t, x in s if t != b"VMAD"]
    if scripts:
        s.insert(1, (b"VMAD", vmadlib.build(ver, fmt, scripts, rest)))
    r.set_body(pack_subs(s))
    print(edid(r), [x[0] for x in scripts])
open(dst, "wb").write(b"".join(n.bytes() for n in top))
