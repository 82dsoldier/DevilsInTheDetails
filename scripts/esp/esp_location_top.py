"""Hanscom Field becomes a top-level location (the author, 2026-12-03): under the Commonwealth's,
the Pip-Boy showed the Commonwealth's map in Hanscom (it shows the map of the worldspace whose
location is the top of the one you're in, as Far Harbor's and Nuka-World's are). Drops its parent
(PNAM), and gives it LocTypeWorld, as the Commonwealth's, Far Harbor's and Nuka-World's world
locations have: without it the Pip-Boy still fell back to the Commonwealth's map and name.
esp_locations.py does both now; this fixes a plugin built before. Safe to run again.

    python esp_location_top.py in.esp out.esp
"""
import struct, sys
from esplib import *

LOC_TYPE_WORLD = 0x00249F16

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
loc = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "LCTN"
       and dict(sublist(n.body())).get(b"EDID") == b"DevilsHanscomLocation\0"][0]
s = sublist(loc.body())
had = any(t == b"PNAM" for t, _ in s)
s = [(t, v) for t, v in s if t != b"PNAM"]
d = dict(s)
kws = list(struct.unpack(f"<{len(d[b'KWDA']) // 4}I", d[b"KWDA"]))
world = LOC_TYPE_WORLD in kws
if not world:
    kws.insert(0, LOC_TYPE_WORLD)
s = [(t, struct.pack("<I", len(kws)) if t == b"KSIZ" else struct.pack(f"<{len(kws)}I", *kws) if t == b"KWDA" else v)
     for t, v in s]
loc.set_body(pack_subs(s))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"DevilsHanscomLocation {loc.fid:08X}: " + ("parent dropped" if had else "already top-level")
      + ("; LocTypeWorld already" if world else "; LocTypeWorld added"))
