"""The Hanscom vault is Vault 66: its gear door and the gear room's sign say so, not 114 (the room
and the door were copied from Vault 114 by esp_vault_test.py).

  - DevilsVaultGearDoor66Swap (MSWP): the gear door's VaultNumber111.BGSM -> ours, VaultNumber66
    (vanilla's VaultGearDoor114Swap does the same for 114)
  - DevilsVltGearDoor66 (ACTI): VltGearDoor114 as it is but with that swap; the gear door's ref
    rebased onto it (its ref keeps its form ID, so the console's GearDoor property still holds)
  - DevilsVaultGearRoom66 (MSWP): Vault 114's VaultDamageTheme01, which the room's ref already
    carries, plus the welcome sign's VltSignWelcome01_114.BGSM -> ours, VltSignWelcome01_66 (a ref
    takes one swap, so the two are one); the room's ref points at it

The materials and textures are scripts/make_vault_number.py's. Run once:

    python esp_vault_number.py in.esp out.esp
"""
import struct, sys
from esplib import *
from esmrec import esm_body

CELL_EDID = "DevilsHanscomVault"
GEAR_DOOR_114 = 0x000C01CA                 # VltGearDoor114
GEAR_ROOM = 0x0009B08A                     # VltGearDoorRoom01
DOOR_SWAP_114 = 0x00225B65                 # VaultGearDoor114Swap
DAMAGE_THEME = 0x00231E90                  # VaultDamageTheme01, on Vault 114's gear room
MAT = "DevilsInTheDetails\\Vault\\"

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
tes4 = top[0]
th = sublist(tes4.body())
ver, nrec, nxt = struct.unpack("<fiI", dict(th)[b"HEDR"])
recs = {n.fid: n for n, *_ in walk(top) if isinstance(n, Rec)}
edid = lambda r: dict(sublist(r.body())).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
by_edid = {edid(r): r for r in recs.values()}
assert "DevilsVltGearDoor66" not in by_edid, "already done"
z = lambda s: s.encode("cp1252") + b"\0"
fid4 = lambda f: struct.pack("<I", f)
added = 0
template = by_edid["DevilsVaultConsole"]   # a record of ours, for the header's version fields


def new_rec(typ, subs_):
    global nxt, added
    fid = 0x01000000 | nxt
    nxt += 1
    body = pack_subs(subs_)
    hdr = bytearray(template.raw[:24])
    hdr[0:4] = typ.encode()
    struct.pack_into("<III", hdr, 4, len(body), 0, fid)
    added += 1
    return Rec(bytes(hdr) + body)


def top_group(label):
    g = [n for n in top if isinstance(n, Group) and n.gtype == 0 and n.label == label]
    if g:
        return g[0]
    global added
    hdr = bytearray(24)
    hdr[0:4], hdr[8:12] = b"GRUP", label
    added += 1
    g = Group(bytes(hdr), [])
    top.append(g)                          # esp_group_order.py puts it in its place
    return g


# The swaps
_, b = esm_body("MSWP", DOOR_SWAP_114)
door_swap = new_rec("MSWP", [(b"EDID", z("DevilsVaultGearDoor66Swap"))] + [
    (t, z(MAT + "VaultNumber66.BGSM") if t == b"SNAM" else v) for t, v in sublist(b) if t != b"EDID"])
_, b = esm_body("MSWP", DAMAGE_THEME)
room_swap = new_rec("MSWP", [(b"EDID", z("DevilsVaultGearRoom66"))] + [
    (t, v) for t, v in sublist(b) if t != b"EDID"] + [
    (b"BNAM", z("interiors\\Vault\\VltSignWelcome01_114.BGSM")),
    (b"SNAM", z(MAT + "VltSignWelcome01_66.BGSM"))])
top_group(b"MSWP").kids += [door_swap, room_swap]

# The gear door's base
_, b = esm_body("ACTI", GEAR_DOOR_114)
door_base = new_rec("ACTI", [(b"EDID", z("DevilsVltGearDoor66"))] + [
    (t, fid4(door_swap.fid) if t == b"MODS" else v) for t, v in sublist(b) if t != b"EDID"])
top_group(b"ACTI").kids.append(door_base)

# The refs, in the vault's cell
cell = by_edid[CELL_EDID]
done = {}
in_cell = False
for n, sibs, i, parents in walk(top):
    if not isinstance(n, Group) or n.gtype not in (8, 9, 10):
        continue
    if struct.unpack_from("<I", n.hdr, 8)[0] != cell.fid:
        continue
    for r in n.kids:
        if not isinstance(r, Rec) or r.type != "REFR":
            continue
        s = sublist(r.body())
        base = struct.unpack("<I", dict(s)[b"NAME"])[0]
        if base == GEAR_DOOR_114:
            r.set_body(pack_subs([(t, fid4(door_base.fid) if t == b"NAME" else v) for t, v in s]))
            done["door"] = r.fid
        elif base == GEAR_ROOM:
            assert any(t == b"XMSP" for t, _ in s), "the room's ref has lost vanilla's swap"
            r.set_body(pack_subs([(t, fid4(room_swap.fid) if t == b"XMSP" else v) for t, v in s]))
            done["room"] = r.fid
assert set(done) == {"door", "room"}, done

tes4.set_body(pack_subs([(tt, struct.pack("<fiI", ver, nrec + added, nxt) if tt == b"HEDR" else v) for tt, v in th]))
open(dst, "wb").write(b"".join(n.bytes() for n in top))
print(f"DevilsVaultGearDoor66Swap {door_swap.fid:08X}, DevilsVaultGearRoom66 {room_swap.fid:08X}, "
      f"DevilsVltGearDoor66 {door_base.fid:08X}; gear door ref {done['door']:08X} rebased, "
      f"room ref {done['room']:08X} swapped")
