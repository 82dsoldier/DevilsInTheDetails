"""Hanscom's locations, the way the Commonwealth is cut into towns (the author, 2026-12-03).

  - Hanscom Field (DevilsHanscomLocation), top-level, as Far Harbor's and Nuka-World's are: the
    Pip-Boy shows the map of the worldspace whose location is the top of the one you're in, so
    under the Commonwealth's (the first try) it showed the Commonwealth's map, the arrow at
    Hanscom's coordinates on it (the author, 2026-12-03). And it carries LocTypeWorld, as the
    Commonwealth's, Far Harbor's and Nuka-World's world locations do: without it the Pip-Boy
    found no world above Hanscom and still fell back to the Commonwealth's map and name. It's the worldspace's location (WRLD
    XLCN), and every cell's that no area below takes (the gate, the derelicts, the margin and
    the filler ring).
  - Its areas, by whole cells (a location can't be drawn finer than a cell, 4096 units):
      Hangar 1715         the ramp, the bird and the hangar: the settlement to be
      Recruiting Station  Brannock's
      Jump School         the school and the 34-foot tower
      The DRMO            the yard, and the south fence below it with the breach
  - An encounter zone each (ECZN; cells' XEZN): from level 5, no cap, so Hanscom's fights keep up
    with the player whenever they come. The Devils' own ground (the hangar, the recruiting station,
    the jump school) never resets: what's left there stays.
  - Map markers (persistent, hidden until found, fast travel once found): Hanscom Field just
    inside the gate, Hangar 1715, the Recruiting Station, the DRMO. Each location's MNAM is its
    marker. The Jump School shares the Recruiting Station's (they're 100 m apart).

    python esp_locations.py in.esp out.esp
"""
import math, struct, sys
from esplib import *
from landh import load_heights, height_at

HANSCOM = 0x0100A22E
TEMPLATE = 0x01008B42
MAP_MARKER = 0x00000010
BORDER_REGION = "DevilsHanscomBorder"
LOC_SET_MILITARY, LOC_SET_AIRPORT, LOC_SET_SALVAGE = 0x000581CF, 0x000581D0, 0x00058209
LOC_TYPE_WORLD = 0x00249F16                       # the Pip-Boy shows the map of the world location above you
MILITARY, AIRFIELD, JUNKYARD = 7, 16, 36          # map marker types (TNAM), as Fort Hagen's, Big John's
NEVER_RESETS = 0x01
MIN_LEVEL, MAX_LEVEL = 5, 0                       # 0: no cap

# edid, name, keywords, cells (x0, x1, y0, y1, inclusive; None: whatever no area takes), zone flags,
# marker (x, y, heading degrees, type, discovery radius) or None
PARENT = ("DevilsHanscomLocation", "Hanscom Field", [LOC_TYPE_WORLD, LOC_SET_MILITARY, LOC_SET_AIRPORT], None, 0,
          (15700.0, -43600.0, 0.0, MILITARY, 2000.0))          # just inside the gate, facing in
AREAS = [
    ("DevilsHangarLocation", "Hangar 1715", [LOC_SET_AIRPORT], (-1, 3, -8, -5), NEVER_RESETS,
     (6764.0, -16800.0, 180.0, AIRFIELD, 2500.0)),             # on the ramp, facing the hangar door
    ("DevilsRecruitingLocation", "Recruiting Station", [LOC_SET_MILITARY], (4, 7, -8, -5), NEVER_RESETS,
     (27716.0, -19600.0, 180.0, MILITARY, 1500.0)),            # past Brannock, facing the station
    ("DevilsJumpSchoolLocation", "Jump School", [LOC_SET_MILITARY], (8, 9, -8, -5), NEVER_RESETS, None),
    ("DevilsDRMOLocation", "The DRMO", [LOC_SET_SALVAGE], (4, 9, -11, -9), 0,
     (29945.0, -31800.0, 180.0, JUNKYARD, 3000.0)),            # north of the yard, facing it
]
CELL_ORDER = ("EDID FULL DATA VISI RVIS PCMB XCLC XCLL CNAM ZNAM LTMP LNAM XCLW XNAM XCLR XLCN XWCN XWCU "
              "XCWT XOWN XRNK XILL XILW XWEM XCCM XCAS XEZN XCMO XCIM XGDR XPRI").split()
GROUP_ORDER = ("GMST KYWD LCRT AACT TRNS CMPO TXST GLOB DMGT CLAS FACT HDPT EYES RACE SOUN ASPC MGEF "
               "LTEX ENCH SPEL ACTI TACT ARMO BOOK CONT DOOR INGR LIGH MISC STAT SCOL MSTT GRAS TREE "
               "FLOR FURN WEAP AMMO NPC_ PLYR LVLN KEYM ALCH IDLM NOTE PROJ HAZD BNDS TERM LVLI WTHR "
               "CLMT SPGD RFCT REGN NAVI CELL WRLD QUST IDLE PACK CSTY LSCR LVSP ANIO WATR EFSH EXPL "
               "DEBR IMGS IMAD FLST PERK BPTD ADDN AVIF CAMS CPTH VTYP MATT IPCT IPDS ARMA ECZN LCTN "
               "MESG DOBJ DFOB LGTM MUSC FSTP FSTS SMBN SMQN SMEN DLBR MUST DLVW EQUP RELA SCEN ASTP "
               "OTFT ARTO MATO MOVT SNDR SNCT SOPM COLL CLFM REVB PKIN RFGP AMDL LAYR COBJ OMOD MSWP "
               "ZOOM INNR KSSM AECH SCCO AORU SCSN STAG NOCM LENS GDRY OVIS").split()

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert PARENT[0] not in by_edid, "already done"
added = 0
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)


def new_fid():
    global nxt
    f = 0x01000000 | nxt
    nxt += 1
    return f


def new_rec(typ, fid, subs_, flags=0):
    global added
    body = pack_subs(subs_)
    hdr = bytearray(recs[TEMPLATE].raw[:24])
    hdr[0:4] = typ.encode()
    struct.pack_into("<III", hdr, 4, len(body), flags, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def group(label):
    g = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if g:
        return g[0]
    global added
    hdr = bytearray(24)
    hdr[0:4], hdr[8:12] = b"GRUP", label
    g = Group(bytes(hdr), [])
    rank = GROUP_ORDER.index(label.decode())
    at = [i for i, n in enumerate(top) if isinstance(n, Group) and n.gtype == 0
          and n.label.decode() in GROUP_ORDER and GROUP_ORDER.index(n.label.decode()) > rank]
    top.insert(at[0] if at else len(top), g)
    added += 1
    return g


def put(subs_, tag, value, order):
    """subs_ with tag set to value, in its place by order."""
    assert tag not in [t for t, _ in subs_], f"{tag} already there"
    rank = order.index(tag.decode())
    for i, (t, _) in enumerate(subs_):
        assert t.decode("latin1") in order, f"unknown {t} in the order"
        if order.index(t.decode("latin1")) > rank:
            return subs_[:i] + [(tag, value)] + subs_[i:]
    return subs_ + [(tag, value)]


# --- Hanscom's cells ------------------------------------------------------------------------------
g1 = [n for n, *_ in walk(top) if isinstance(n, Group) and n.gtype == 1 and struct.unpack("<I", n.label)[0] == HANSCOM][0]
border = by_edid[BORDER_REGION].fid
cells = {}            # (x, y): CELL record
for n, *_ in walk(g1.kids):
    if isinstance(n, Rec) and n.type == "CELL" and not n.flags & 0x400:
        d = dict(sublist(n.body()))
        cells[struct.unpack_from("<ii", d[b"XCLC"])] = n
on_map = set()
for xy, n in cells.items():
    xclr = dict(sublist(n.body())).get(b"XCLR", b"")
    if border in struct.unpack(f"<{len(xclr) // 4}I", xclr):
        on_map.add(xy)
xs, ys = [x for x, _ in on_map], [y for _, y in on_map]
print(f"{len(cells)} cells, {len(on_map)} on the map (x {min(xs)} to {max(xs)}, y {min(ys)} to {max(ys)})")

hs = load_heights(top, HANSCOM)
pcell = [k for k in g1.kids if isinstance(k, Rec) and k.type == "CELL" and k.flags & 0x400][0]
g6 = [k for k in g1.kids if isinstance(k, Group) and k.gtype == 6 and struct.unpack("<I", k.label)[0] == pcell.fid][0]
g8 = [k for k in g6.kids if isinstance(k, Group) and k.gtype == 8][0]


def marker(name, m):
    x, y, heading, typ, radius = m
    r = new_rec("REFR", new_fid(), [
        (b"NAME", fid4(MAP_MARKER)), (b"XRDS", struct.pack("<f", radius)), (b"XMRK", b""),
        (b"FNAM", b"\0"), (b"FULL", z(name)), (b"TNAM", struct.pack("<BB", typ, 0)),
        (b"DATA", struct.pack("<6f", x, y, height_at(hs, x, y) + 64.0, 0.0, 0.0, math.radians(heading)))],
        0x400)
    g8.kids.append(r)
    return r


lctn_g, eczn_g = group(b"LCTN"), group(b"ECZN")


def location(spec, parent):
    e, name, kws, _, zone_flags, m = spec
    fid = new_fid()
    s = [(b"EDID", z(e)), (b"FULL", z(name)), (b"KSIZ", struct.pack("<I", len(kws))),
         (b"KWDA", struct.pack(f"<{len(kws)}I", *kws))] + ([(b"PNAM", fid4(parent))] if parent else [])
    mk = marker(name, m) if m else None
    if mk:
        s.append((b"MNAM", fid4(mk.fid)))
    s += [(b"RNAM", struct.pack("<f", 0.0)), (b"ANAM", struct.pack("<f", 1.0))]
    lctn_g.kids.append(new_rec("LCTN", fid, s))
    zone = new_fid()
    eczn_g.kids.append(new_rec("ECZN", zone, [
        (b"EDID", z(e.replace("Location", "Zone"))),
        (b"DATA", struct.pack("<IIbbBb", 0, fid, 0, MIN_LEVEL, zone_flags, MAX_LEVEL))]))
    return fid, zone, mk


parent_loc, parent_zone, _ = location(PARENT, None)
owner = {}
for spec in AREAS:
    loc, zone, mk = location(spec, parent_loc)
    x0, x1, y0, y1 = spec[3]
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            assert (x, y) in on_map and (x, y) not in owner, f"{spec[1]}: cell {x},{y}"
            owner[(x, y)] = (loc, zone, spec[1])

counts = {}
for xy, n in cells.items():
    loc, zone, name = owner.get(xy, (parent_loc, parent_zone, PARENT[1]))
    counts[name] = counts.get(name, 0) + 1
    s = put(sublist(n.body()), b"XLCN", fid4(loc), CELL_ORDER)
    s = put(s, b"XEZN", fid4(zone), CELL_ORDER)
    n.set_body(pack_subs(s))

wrld = recs[HANSCOM]
s = sublist(wrld.body())
at = [t for t, _ in s].index(b"FULL") + 1
assert b"XLCN" not in dict(s)
wrld.set_body(pack_subs(s[:at] + [(b"XLCN", fid4(parent_loc))] + s[at:]))

tes4.set_body(pack_subs([(t, struct.pack("<fiI", ver, nrec + added, nxt) if t == b"HEDR" else v) for t, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"{PARENT[1]} {parent_loc:08X}; " + ", ".join(f"{k} {v} cells" for k, v in counts.items()) + f"; {added} records")
