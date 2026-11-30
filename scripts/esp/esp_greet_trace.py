"""A diagnostic (2026-11-30): DevilsGreetTrace on every greeting of the plugin's quests, to log
how Brannock's and Sergeant Airborne's conversations start when the player walks up (they start
without his pressing E). Safe to run again; `--remove` takes it off.

    python esp_greet_trace.py in.esp out.esp [--remove]
"""
import struct, sys
from esplib import *
import vmadlib

src, dst = sys.argv[1:3]
remove = "--remove" in sys.argv
top = parse(open(src, "rb").read())
gree = {n.fid for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "DIAL"
        and dict(sublist(n.body())).get(b"SNAM") == b"GREE"}
n = 0
for g, *_ in walk(top):
    if not (isinstance(g, Group) and g.gtype == 7 and struct.unpack("<I", g.label)[0] in gree):
        continue
    for r in g.kids:
        s = sublist(r.body())
        d = dict(s)
        if b"VMAD" in d:
            ver, fmt, scripts, rest = vmadlib.parse(d[b"VMAD"])
        else:
            ver, fmt, scripts, rest = 6, 2, [], b""
        scripts = [x for x in scripts if x[0] != "DevilsGreetTrace"]
        if not remove:
            scripts.append(["DevilsGreetTrace", 0, []])
        vm = vmadlib.build(ver, fmt, scripts, rest) if scripts or rest else None
        s = [x for x in s if x[0] != b"VMAD"]
        if vm:
            s = [(b"VMAD", vm)] + s
        r.set_body(pack_subs(s))
        n += 1
open(dst, "wb").write(b"".join(x.bytes() for x in top))
print(f"{n} greetings {'untraced' if remove else 'traced'}")
