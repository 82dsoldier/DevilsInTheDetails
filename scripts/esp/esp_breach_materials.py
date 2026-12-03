"""The breach takes materials, not junk (the author, 2026-12-03: "Instead of 10 junk, let's make it
5 wood, 5 iron (or steel) and 2 rubber"; the game has no iron, so steel).

  - The barrier's script (DevilsBreachPatch) gets the components c_Wood, c_Steel, c_Rubber in
    place of the junk lists; it counts and takes them as a workbench does (GetComponentCount,
    RemoveComponents: scrap, or junk broken down, the leftovers given back).
  - The junk lists (DevilsJunk00..) go, and their FLST group.
  - Objective 20: "Patch the breach (5 wood, 5 steel, 2 rubber)".

    python esp_breach_materials.py in.esp out.esp
"""
import struct, sys
from esplib import *
import vmadlib

WOOD, STEEL, RUBBER = 0x0001FAC2, 0x0001FABD, 0x0001FAB9
OBJ_20 = "Patch the breach (5 wood, 5 steel, 2 rubber)"

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsJunk00" in by_edid, "already done"
prop_obj = lambda name, fid: [name, 1, 1, struct.pack("<HhI", 0, -1, fid)]

barrier = by_edid["DevilsBreachBarrier"]
s = sublist(barrier.body())
v, fmt, scripts, rest = vmadlib.parse(dict(s)[b"VMAD"])
for sc in scripts:
    if sc[0] == "DevilsBreachPatch":
        sc[2] = [p for p in sc[2] if p[0] != "JunkLists"] + [
            prop_obj("Wood", WOOD), prop_obj("Steel", STEEL), prop_obj("Rubber", RUBBER)]
barrier.set_body(pack_subs([(t, vmadlib.build(v, fmt, scripts, rest) if t == b"VMAD" else x) for t, x in s]))

quest = by_edid["DevilsBreach"]
s = sublist(quest.body())
i20 = [i for i, (t, x) in enumerate(s) if t == b"QOBJ" and struct.unpack("<H", x)[0] == 20][0]
nn = i20 + [t for t, _ in s[i20:]].index(b"NNAM")
s[nn] = (b"NNAM", OBJ_20.encode("cp1252") + b"\0")
quest.set_body(pack_subs(s))

flst = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == b"FLST"][0]
assert all(edid(r).startswith("DevilsJunk") for r in flst.kids), "other form lists in the FLST group"
removed = len(flst.kids) + 1
top.remove(flst)

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec - removed, nxt) if t == b"HEDR" else x) for t, x in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"barrier {barrier.fid:08X}: wood, steel, rubber; objective 20 \"{OBJ_20}\"; {removed - 1} junk lists removed")
