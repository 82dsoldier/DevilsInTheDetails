"""Brannock's and Sergeant Airborne's greetings made to wait for the player to talk to them (the
author, 2026-11-30: they started their conversations as he walked up, even from a save that
never met them; the trace showed each greeting begin with the player about 2 m off and no
dialogue open). Each greeting gets the flag "Requires Player Activation" (INFO ENAM 0x0008), as
767 of vanilla's 4,115 greetings have it; without it the game had them greet him unprompted, and
the greeting's scene then pulled him into dialogue. Safe to run again.

    python esp_greet_activation.py in.esp out.esp
"""
import struct, sys
from esplib import *

REQUIRES_ACTIVATION = 0x0008
src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
gree = {n.fid for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "DIAL"
        and dict(sublist(n.body())).get(b"SNAM") == b"GREE"}
n = 0
for g, *_ in walk(top):
    if isinstance(g, Group) and g.gtype == 7 and struct.unpack("<I", g.label)[0] in gree:
        for r in g.kids:
            def flag(v):
                f, rest = struct.unpack("<H", v[:2])[0], v[2:]
                return struct.pack("<H", f | REQUIRES_ACTIVATION) + rest
            r.set_body(pack_subs([(t, flag(v) if t == b"ENAM" else v) for t, v in sublist(r.body())]))
            n += 1
open(dst, "wb").write(b"".join(x.bytes() for x in top))
print(f"{n} greetings need the player to talk first")
