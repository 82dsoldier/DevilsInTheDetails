"""Take only the navmesh from a CK save: its NAVM records (changed, new and deleted) and the
navmesh info map (NAVI), into the last good plugin, leaving everything else as it was.

A CK save rewrites far more than the navmesh it was opened for. The one that joined the recruiting
station's floor to the ramp (2026-12-07) also rewrote 494 LAND records, every templated NPC's race
field, and dropped the neutral choice's topics from the leak's DevilsLeakDecide scene; a CK save
once dropped every landscape after World LOD. So keep the good plugin and graft the navmesh on.

    python esp_take_navmesh.py good.esp cksaved.esp out.esp
"""
import struct, sys
from esplib import *

good_p, ck_p, dst = sys.argv[1:4]
good = parse(open(good_p, "rb").read())
ck = parse(open(ck_p, "rb").read())
u32 = lambda b: struct.unpack("<I", b[:4])[0]


def navs(top):
    """{fid: (record, the cell it belongs to)} for every NAVM, and {cell fid: its children group of
    the same type the NAVMs sit in} (temporary children, type 9)."""
    out, holders = {}, {}
    for n, sib, idx, parents in walk(top):
        if isinstance(n, Rec) and n.type == "NAVM":
            g = parents[-1]
            out[n.fid] = (n, u32(g.label), g.gtype)
        if isinstance(n, Group) and n.gtype in (8, 9):
            holders[(u32(n.label), n.gtype)] = n
    return out, holders


gn, gh = navs(good)
cn, ch = navs(ck)
changed = added = removed = 0
for fid, (rec, cell, gtype) in cn.items():
    if fid in gn:
        old, ocell, ogtype = gn[fid]
        if (ocell, ogtype) != (cell, gtype):
            raise SystemExit(f"NAVM {fid:08X} moved cell: {ocell:08X} -> {cell:08X}")
        if old.raw != rec.raw:
            old.raw = bytearray(rec.raw)
            changed += 1
    else:
        holder = gh.get((cell, gtype))
        if holder is None:
            raise SystemExit(f"new NAVM {fid:08X}: cell {cell:08X} has no group type {gtype} in the good plugin")
        holder.kids.append(Rec(bytes(rec.raw)))
        added += 1
for fid, (rec, cell, gtype) in gn.items():
    if fid not in cn:
        gh[(cell, gtype)].kids.remove(rec)
        removed += 1

# The navmesh info map: the CK's, whole.
navi_ck = [n for n, *_ in walk(ck) if isinstance(n, Rec) and n.type == "NAVI"]
navi_good = [n for n, *_ in walk(good) if isinstance(n, Rec) and n.type == "NAVI"]
assert len(navi_ck) == len(navi_good) == 1
navi_good[0].raw = bytearray(navi_ck[0].raw)

# Record count and next form ID: the CK's new NAVMs took IDs.
tes4 = good[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
_, _, cnxt = struct.unpack("<fiI", dict(sublist(ck[0].body()))[b"HEDR"])
tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added - removed, max(nxt, cnxt)) if t == b"HEDR" else v)
                         for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in good))
print(f"NAVM: {changed} changed, {added} new, {removed} removed; NAVI taken; next ID {max(nxt, cnxt):06X}")
