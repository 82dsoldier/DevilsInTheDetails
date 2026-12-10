"""Draw the Hanscom vault's floor plan (VAULT_HANSCOM.md), and check it: no room overlaps another, every
door is on a wall its two rooms share, and every room can be reached from the vault door.

    python scripts/make_vault_plan.py docs/vault_hanscom_plan.png

Units are the vault kit's tiles: 256 game units, about 3.7 m. North is up.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

# number: (name, x0, y0, x1, y1, kind)
ROOMS = {
    1: ("Vault door", 10, 0, 14, 4, "way"),
    2: ("Entry hall", 11, 4, 13, 8, "way"),
    3: ("Watch office", 8, 5, 11, 8, "work"),
    4: ("Overseer's office", 13, 5, 17, 8, "work"),
    5: ("Common room", 8, 8, 17, 13, "way"),
    6: ("Officers' hall", 17, 9, 26, 10, "way"),
    7: ("General's suite", 17, 5, 21, 9, "off"),
    8: ("Colonels' quarters", 21, 5, 26, 9, "off"),
    9: ("Committee room", 17, 10, 21, 13, "off"),
    10: ("Air Force lounge", 21, 10, 26, 13, "off"),
    11: ("North hall", 2, 13, 24, 14, "way"),
    12: ("Dining hall", 11, 14, 17, 18, "work"),
    13: ("Kitchen", 17, 14, 21, 18, "work"),
    14: ("Ration warehouse", 11, 18, 21, 24, "work"),
    15: ("NCO quarters", 2, 14, 7, 18, "nco"),
    16: ("Sick bay", 7, 14, 11, 18, "end"),
    17: ("Hydroponics", 21, 14, 26, 19, "end"),
    18: ("Housekeeping", 4, 9, 8, 12, "end"),
    19: ("Back hall", 5, 8, 6, 9, "way"),
    20: ("Communications", 2, 4, 8, 8, "end"),
}
# (room, room, x, y, kind): the middle of the door. key = locked; inside = opens only from the second room
DOORS = [(1, 2, 12, 4, ""), (2, 3, 11, 6.5, ""), (2, 4, 13, 6.5, ""), (2, 5, 12, 8, ""), (5, 6, 17, 9.5, ""),
         (6, 7, 19, 9, ""), (6, 8, 23.5, 9, ""), (6, 9, 19, 10, ""), (6, 10, 23.5, 10, ""), (5, 11, 12.5, 13, ""),
         (11, 12, 14, 14, ""), (12, 13, 17, 16, ""), (13, 14, 19, 18, ""), (11, 15, 4.5, 14, ""),
         (11, 16, 9, 14, ""), (11, 17, 22.5, 14, ""), (5, 18, 8, 10.5, "key"), (18, 19, 5.5, 9, ""),
         (19, 20, 5.5, 8, ""), (3, 20, 8, 6.5, "inside")]
FILL = {"way": "#e9e6dc", "work": "#cfdde6", "off": "#e6d6a8", "nco": "#c5d6b0", "end": "#e2bfb5"}
LEGEND = [("off", "Officers"), ("nco", "NCOs"), ("work", "Shared"), ("end", "Where it stops being funny"), ("way", "Halls")]


def check():
    ids = list(ROOMS)
    for i, a in enumerate(ids):
        _, ax0, ay0, ax1, ay1, _ = ROOMS[a]
        for b in ids[i + 1:]:
            _, bx0, by0, bx1, by1, _ = ROOMS[b]
            assert not (ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1), f"{a} overlaps {b}"
    for a, b, x, y, _ in DOORS:
        up = y == int(y) and all(y in (ROOMS[r][2], ROOMS[r][4]) for r in (a, b))
        for r in (a, b):
            _, x0, y0, x1, y1, _ = ROOMS[r]
            on = (y in (y0, y1) and x0 <= x - .5 and x + .5 <= x1) if up else (x in (x0, x1) and y0 <= y - .5 and y + .5 <= y1)
            assert on, f"door {a}-{b} isn't on a wall of {r}"
    seen, todo = {1}, [1]
    while todo:
        r = todo.pop()
        for a, b, *_rest, kind in DOORS:
            if kind != "inside" and r in (a, b):
                o = b if r == a else a
                if o not in seen:
                    seen.add(o); todo.append(o)
    assert seen == set(ROOMS), f"can't reach {set(ROOMS) - seen}"


def draw(out):
    S, M = 62, 60
    W, H = 28 * S + 2 * M - 2 * S, 24 * S + 2 * M + 130
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    font = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", n)
    X = lambda x: M + x * S
    Y = lambda y: M + (24 - y) * S
    for n, (name, x0, y0, x1, y1, kind) in ROOMS.items():
        d.rectangle([X(x0), Y(y1), X(x1), Y(y0)], fill=FILL[kind], outline="#222", width=5)
    for a, b, x, y, kind in DOORS:
        c = {"": "white", "key": "#c62828", "inside": "#1565c0"}[kind]
        flat = y in (ROOMS[a][2], ROOMS[a][4]) and y in (ROOMS[b][2], ROOMS[b][4])
        dx, dy = (.42, .1) if flat else (.1, .42)
        d.rectangle([X(x - dx), Y(y + dy), X(x + dx), Y(y - dy)], fill=c, outline="#222", width=2)
    d.line([X(12.5), Y(12.8), X(12.5), Y(8.2)], fill="#b8860b", width=5)  # the tape
    for n, (name, x0, y0, x1, y1, kind) in ROOMS.items():
        cx, cy = X((x0 + x1) / 2), Y((y0 + y1) / 2)
        if n == 5:
            cx = X(10.2)
        small = x1 - x0 < 2 or y1 - y0 < 2 or x1 - x0 == 2
        if small:
            t = f"{n}" if x1 - x0 < 3 else f"{n}  {name}"
            if n == 11:
                cx = X(7)
            if n == 6:
                cx = X(21.2)
            d.text((cx, cy), t, font=font(24, True), fill="#111", anchor="mm")
        else:
            d.text((cx, cy - 17), str(n), font=font(32, True), fill="#111", anchor="mm")
            words = name.split(" "); lines = [name] if d.textlength(name, font(23)) < (x1 - x0) * S - 16 else words
            for i, l in enumerate(lines):
                d.text((cx, cy + 15 + 25 * i), l, font=font(23), fill="#111", anchor="mm")
    d.text((X(12.7), Y(9)), "the tape", font=font(20), fill="#7a5a00", anchor="lm")
    y = H - 105; x = M
    for k, t in LEGEND:
        d.rectangle([x, y, x + 28, y + 28], fill=FILL[k], outline="#222", width=2)
        d.text((x + 38, y + 14), t, font=font(23), fill="#111", anchor="lm"); x += 75 + d.textlength(t, font(23))
    y += 48; x = M
    for c, t in (("#c62828", "Locked: the key is in the sick bay (16)"), ("#1565c0", "Shortcut: opens from communications (20)")):
        d.rectangle([x, y, x + 28, y + 28], fill=c, outline="#222", width=2)
        d.text((x + 38, y + 14), t, font=font(23), fill="#111", anchor="lm"); x += 75 + d.textlength(t, font(23))
    d.line([W - M - 5 * S, y + 22, W - M, y + 22], fill="#111", width=4)
    d.text((W - M - 2.5 * S, y + 4), "5 tiles, about 18 m", font=font(20), fill="#111", anchor="mm")
    im.save(out)


if __name__ == "__main__":
    check()
    draw(sys.argv[1])
    print(len(ROOMS), "rooms,", sum((r[3] - r[1]) * (r[4] - r[2]) for r in ROOMS.values()), "tiles of floor; plan is sound")
