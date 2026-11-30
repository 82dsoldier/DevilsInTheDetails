"""The tower door made one use (the author, 2026-11-30: pressing "Step Out" twice was confusing):
its prompt is "Jump", and the script (DevilsTowerDoor) has him yell and go on the one press.
Safe to run again.

    python esp_tower_jump.py in.esp out.esp
"""
import struct, sys
from esplib import *

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
door = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "ACTI" and edid(n) == "DevilsTowerDoorExit"][0]
door.set_body(pack_subs([(t, b"Jump\0" if t == b"ATTX" else v) for t, v in sublist(door.body())]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"tower door {door.fid:08X}: prompt Jump")
