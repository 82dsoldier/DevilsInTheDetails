"""Sergeant Airborne's lines corrected (the author, 2026-11-30: "it should be 'Move like you have a
purpose!'"). Each (old, new) pair replaces a response's text wherever it is; the voice lists in
out/voice/ are updated too (the voice files are silent, so they don't change). Safe to run again.

    python esp_airborne_lines.py in.esp out.esp
"""
import json, sys
from pathlib import Path
from esplib import *

FIXES = [("Get in your rig, get up those steps and into my door. Move like you've got somewhere to be.",
          "Get in your rig, get up those steps and into my door. Move like you have a purpose!")]

src, dst = sys.argv[1:3]
top = parse(open(src, "rb").read())
fix = {old.encode("cp1252") + b"\0": new.encode("cp1252") + b"\0" for old, new in FIXES}
n = 0
for r, *_ in walk(top):
    if isinstance(r, Rec) and r.type == "INFO":
        s = sublist(r.body())
        t = [(k, fix.get(v, v) if k == b"NAM1" else v) for k, v in s]
        if t != s:
            r.set_body(pack_subs(t))
            n += 1
open(dst, "wb").write(b"".join(x.bytes() for x in top))
for f in Path("C:/source/repos/BraggMap/out/voice").glob("lines*.json"):
    j = json.loads(f.read_text())
    changed = False
    for line in j["lines"]:
        for old, new in FIXES:
            if line["text"] == old:
                line["text"], changed = new, True
    if changed:
        f.write_text(json.dumps(j, indent=1))
        print(f"  {f.name} updated")
print(f"{n} responses corrected")
