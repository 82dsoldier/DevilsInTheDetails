"""Hanscom Field back under the Commonwealth's location (the author, 2026-12-04), as its towns are.
It was made top-level, with LocTypeWorld, on the guess that the Pip-Boy picks its map by location;
it picks by worldspace (and needs the worldspace's LOD settings: scripts/make_hanscom_map.py), so
this puts back the parent (PNAM, after the keywords) and takes LocTypeWorld off. esp_locations.py
builds it this way now; this fixes a plugin built in between. Safe to run again.

    python esp_location_parent.py in.esp out.esp
"""
import struct, sys
from esplib import *

LOC_TYPE_WORLD = 0x00249F16
COMMONWEALTH = 0x00002CF0                         # CommonwealthLocation

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
loc = [n for n, *_ in walk(top) if isinstance(n, Rec) and n.type == "LCTN"
       and dict(sublist(n.body())).get(b"EDID") == b"DevilsHanscomLocation\0"][0]
s = [(t, v) for t, v in sublist(loc.body()) if t != b"PNAM"]
d = dict(s)
kws = [k for k in struct.unpack(f"<{len(d[b'KWDA']) // 4}I", d[b"KWDA"]) if k != LOC_TYPE_WORLD]
s = [(t, struct.pack("<I", len(kws)) if t == b"KSIZ" else struct.pack(f"<{len(kws)}I", *kws) if t == b"KWDA" else v)
     for t, v in s]
at = [t for t, _ in s].index(b"KWDA") + 1
s.insert(at, (b"PNAM", struct.pack("<I", COMMONWEALTH)))
loc.set_body(pack_subs(s))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"DevilsHanscomLocation {loc.fid:08X}: under CommonwealthLocation; keywords "
      + ", ".join(f"{k:08X}" for k in kws))
