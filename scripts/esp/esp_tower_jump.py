"""The tower door made one use (the author, 2026-11-30: pressing "Step Out" twice was confusing):
its prompt is "Jump", and the script (DevilsTowerDoor) has him yell and go on the one press. And
the ride's platform made bigger (make_tower.py: it covers where he stands to use the door), its
bounds from out/hanscom/tower.json; and the platform and its start marker put at the path's start,
now just over the deck (he stood on the deck, flush with it, and it slid away under him: tested
2026-11-30). And the yell is his name and roster number alone (the author: not "Roster number").
Safe to run again.

    python esp_tower_jump.py in.esp out.esp
"""
import json, struct, sys
from esplib import *

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
door = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "ACTI" and edid(n) == "DevilsTowerDoorExit"][0]
ride = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "ACTI" and edid(n) == "DevilsTowerRide"][0]
bounds = json.load(open("C:/source/repos/BraggMap/out/hanscom/tower.json"))["ride_bounds"]
ride.set_body(pack_subs([(t, struct.pack("<6h", *bounds) if t == b"OBND" else v) for t, v in sublist(ride.body())]))
tw = json.load(open("C:/source/repos/BraggMap/out/hanscom/tower.json"))
refs = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "REFR"]
base = lambda r: struct.unpack("<I", dict(sublist(r.body()))[b"NAME"])[0]
stat = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "STAT" and edid(n) == "DevilsTower34"][0]
tz = struct.unpack("<6f", dict(sublist([r for r in refs if base(r) == stat.fid][0].body()))[b"DATA"])[2]
start_z = tz + tw["path"]["start"][2]
for r in refs:
    if base(r) == ride.fid or edid(r) == "DevilsTowerRideStart":
        def put(v):
            x = list(struct.unpack("<6f", v))
            x[2] = start_z
            return struct.pack("<6f", *x)
        r.set_body(pack_subs([(t, put(v) if t == b"DATA" else v) for t, v in sublist(r.body())]))
        print(f"  {edid(r) or 'ride ref'} {r.fid:08X} at z {start_z:.1f}")
ROSTER = "B325"
yell = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "MESG" and edid(n) == "DevilsTowerYell"][0]
yell.set_body(pack_subs([(t, f'You: "<Alias=Player>! {ROSTER}!"'.encode("cp1252") + b"\0" if t == b"DESC" else v)
                         for t, v in sublist(yell.body())]))
door.set_body(pack_subs([(t, b"Jump\0" if t == b"ATTX" else v) for t, v in sublist(door.body())]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"tower door {door.fid:08X}: prompt Jump; ride {ride.fid:08X} bounds {bounds}")
