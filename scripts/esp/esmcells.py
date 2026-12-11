"""Interior cells of Fallout4.esm: yield (cell_fid, cell_edid, ref_type, ref_fid, ref_body)."""
import struct, zlib, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from esplib import sublist
D = open("C:/Steam/steamapps/common/Fallout 4/Data/Fallout4.esm", "rb").read()
def body(p):
    sz, fl = struct.unpack_from("<II", D, p + 4)
    b = D[p + 24:p + 24 + sz]
    return zlib.decompress(b[4:]) if fl & 0x40000 else b
def interior():
    p = 0
    while D[p + 8:p + 12] != b"CELL" or D[p:p+4] != b"GRUP":
        p += struct.unpack_from("<I", D, p + 4)[0] if D[p:p+4] == b"GRUP" else 24 + struct.unpack_from("<I", D, p + 4)[0]
    end = p + struct.unpack_from("<I", D, p + 4)[0]; p += 24
    cell = edid = None
    while p < end:
        sz = struct.unpack_from("<I", D, p + 4)[0]
        if D[p:p+4] == b"GRUP":
            gt = struct.unpack_from("<i", D, p + 12)[0]
            if gt in (2, 3, 6, 8, 9): p += 24; continue
            p += sz; continue
        t = D[p:p+4].decode(); fid = struct.unpack_from("<I", D, p + 12)[0]
        b = body(p)
        if t == "CELL":
            cell = fid; edid = dict(sublist(b)).get(b"EDID", b"").rstrip(b"\0").decode("latin1")
        else:
            yield cell, edid, t, fid, b
        p += 24 + sz
