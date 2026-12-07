"""Put the plugin's top groups in the game's order (Fallout4.esm's, as xEdit and the CK write them).

The game loads a world's persistent references as it reads the WRLD group, so a reference whose
base is in a group after it has nothing to point at and never shows: the recruits' footlockers
(CONT, appended at the end by esp_leak.py) didn't, while their cots (FURN, before WRLD) did
(tested 2026-12-07). Scripts that add a new group append it at the end; run this after them.
Safe to rerun.

    python esp_group_order.py in.esp out.esp
"""
import sys
from esplib import *

ORDER = ("GMST KYWD LCRT AACT TRNS CMPO TXST GLOB DMGT CLAS FACT HDPT EYES RACE SOUN ASPC MGEF LTEX "
         "ENCH SPEL ACTI TACT ARMO BOOK CONT DOOR INGR LIGH MISC STAT SCOL MSTT GRAS TREE FLOR FURN WEAP "
         "AMMO NPC_ PLYR LVLN KEYM ALCH IDLM NOTE PROJ HAZD BNDS TERM LVLI WTHR CLMT SPGD RFCT REGN NAVI "
         "CELL WRLD QUST IDLE PACK CSTY LSCR LVSP ANIO WATR EFSH EXPL DEBR IMGS IMAD FLST PERK BPTD ADDN "
         "AVIF CAMS CPTH VTYP MATT IPCT IPDS ARMA ECZN LCTN MESG DOBJ DFOB LGTM MUSC FSTP FSTS SMBN SMQN "
         "SMEN DLBR MUST DLVW EQUP RELA SCEN ASTP OTFT ARTO MATO MOVT SNDR SNCT SOPM COLL CLFM REVB PKIN "
         "RFGP AMDL LAYR COBJ OMOD MSWP ZOOM INNR KSSM AECH SCCO AORU SCSN STAG NOCM LENS GDRY OVIS").split()

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
head, groups = top[:1], top[1:]
labels = [g.label.decode() for g in groups]
unknown = [l for l in labels if l not in ORDER]
assert not unknown, f"not in the order: {unknown}"
groups.sort(key=lambda g: ORDER.index(g.label.decode()))
open(dst, "wb").write(b"".join(n.bytes() for n in head + groups))
print("was:", " ".join(labels))
print("now:", " ".join(g.label.decode() for g in groups))
