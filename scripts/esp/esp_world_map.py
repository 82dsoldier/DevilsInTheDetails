"""A worldspace's Pip-Boy map (the author, 2026-12-03): its texture (ICON, under Textures\\, as
vanilla's "Interface\\Pip-Boy\\WorldMap_d.dds") and the cells it covers (MNAM: usable width and
height, 0 as vanilla's, then the north-west and south-east cells, inclusive). The map itself:
scripts/make_hanscom_map.py. Safe to run again (it sets both).

    python esp_world_map.py in.esp out.esp [world_edid icon nw_x nw_y se_x se_y]
"""
import struct, sys
from esplib import *

DEFAULT = ["DevilsHanscomWorld", "DevilsInTheDetails\\Interface\\Map\\HanscomMap.dds", "-4", "2", "15", "-17"]

src, dst = sys.argv[1:3]
world, icon, *corners = sys.argv[3:9] if len(sys.argv) > 3 else DEFAULT
nw_x, nw_y, se_x, se_y = map(int, corners)
assert se_x - nw_x == nw_y - se_y, "vanilla's maps are square"
top = parse(open(src, "rb").read())
wrld = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "WRLD"
        and dict(sublist(n.body())).get(b"EDID", b"").rstrip(b"\0").decode() == world][0]
s = [(t, v) for t, v in sublist(wrld.body()) if t != b"ICON"]
at = [t for t, _ in s].index(b"MNAM")
s[at] = (b"MNAM", struct.pack("<ii4h", 0, 0, nw_x, nw_y, se_x, se_y))
s.insert(at, (b"ICON", icon.encode("cp1252") + b"\0"))      # before MNAM, as the Commonwealth's
wrld.set_body(pack_subs(s))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"{world}: map {icon}, cells {nw_x},{nw_y} to {se_x},{se_y}")
