"""The Hanscom vault's number, 66 (the 66th Air Base Wing's: NUMBER below, any digits will do),
for its gear door and the "Vault 114" sign in its gear room (the room and the door are copied
from Vault 114; scripts/esp/esp_vault_test.py).

  Door   vanilla paints the number on the gear door through a material swap:
         VaultNumber111.BGSM -> VaultNumber114.BGSM, a 256 x 256 texture whose colour is flat
         and whose alpha is the number, in a condensed DIN face, worn. Laid out in vanilla's
         slots (114's three, 95's two).
  Sign   VltSignWelcome01_114, 1024 x 256: white letters on a lighter blue drop shadow over
         blue, the alpha a cracked-paint mask over letters and shadow (a decal). The digits sit
         where Vault 95's do; their shadows are drawn again from the new faces.

The digits are vanilla's own where a vanilla vault has them (1, 4, 5, 7, 8, 9), the 6 a 9 turned
over; any other is drawn in Bahnschrift Condensed (Windows' DIN), sized by its 5 against
vanilla's 5. A digit used twice on the door is worn differently the second time. Wear for
anything new (the door's speckles, the sign's cracks) is vanilla's own: the alpha over its
letters' clean shapes, moved across.

Vanilla's files are read from the game's archives when this runs, so none are in this
repository.

    python scripts/make_vault_number.py [--install "<Fallout 4>/Data"]

Writes out/vault_number/mod/Textures/DevilsInTheDetails/Vault/{VaultNumber66,
VltSignWelcome01_66}_d.dds and Materials/DevilsInTheDetails/Vault/ the same names .BGSM, and
previews of both in out/vault_number. The plugin's material swaps (scripts/esp/esp_vault_number.py)
point at the materials.
"""
import argparse
import glob
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ba2                                                        # noqa: E402
from ddsutil import save_dds                                      # noqa: E402
from make_heightmap import out_dir                                # noqa: E402

DATA = Path("C:/Steam/steamapps/common/Fallout 4/Data")
MOD_PATH = "DevilsInTheDetails/Vault"
NUMBER = "66"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"


def texture(name):
    for a in sorted(glob.glob(str(DATA / "Fallout4 - Textures*.ba2"))):
        try:
            return ba2.texture(a, "Textures/" + name)
        except FileNotFoundError:
            pass
    raise FileNotFoundError(name)


def material(name, texture_swaps):
    """A vanilla BGSM with texture paths swapped. Strings in a BGSM are a 32-bit length, then
    the text with a closing zero."""
    b = ba2.read(str(DATA / "Fallout4 - Materials.ba2"), "Materials/" + name)
    for old, new in texture_swaps.items():
        o, n = old.encode() + b"\0", new.encode() + b"\0"
        k = b.lower().find(o.lower())
        assert k >= 4 and struct.unpack_from("<I", b, k - 4)[0] == len(o), f"{old} not in {name}"
        b = b[:k - 4] + struct.pack("<I", len(n)) + n + b[k + len(o):]
    return b


def cols(mask):
    """(first, last) of each run of columns that has any of the mask in it."""
    c = np.where(mask.any(0))[0]
    runs, s = [], c[0]
    for a, b in zip(c, c[1:]):
        if b != a + 1:
            runs.append((s, a))
            s = b
    return runs + [(s, c[-1])]


def closed(mask, k):
    """The mask with holes up to k pixels filled (its clean shape under the wear)."""
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    return np.array(im.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))) > 127


def wear(alpha, clean, target, shifts):
    """Wear (0..1) for each pixel of target: vanilla's alpha over its clean shape, read at the
    first shift (dy, dx) that lands inside a clean letter."""
    ratio = np.where(clean, alpha / 255.0, np.nan)
    out = np.full(target.shape, np.nan)
    h, w = target.shape
    for dy, dx in shifts:
        src = np.full(target.shape, np.nan)
        ys, yd = slice(max(0, dy), min(h, h + dy)), slice(max(0, -dy), min(h, h - dy))
        xs, xd = slice(max(0, dx), min(w, w + dx)), slice(max(0, -dx), min(w, w - dx))
        src[yd, xd] = ratio[ys, xs]
        fill = np.isnan(out) & ~np.isnan(src)
        out[fill] = src[fill]
    return np.nan_to_num(out, nan=1.0)


def glyph(ch, variation, height_of_5, width_of_5=None):
    """A Bahnschrift glyph's coverage (0..1), scaled as its 5 would be to height_of_5 tall (and
    width_of_5 wide, if given)."""
    f = ImageFont.truetype(FONT, 400)
    f.set_variation_by_name(variation)

    def draw(c):
        im = Image.new("L", (600, 600), 0)
        ImageDraw.Draw(im).text((50, 0), c, font=f, fill=255)
        return im.crop(im.getbbox())
    five, g = draw("5"), draw(ch)
    sy = height_of_5 / five.height
    sx = width_of_5 / five.width if width_of_5 else sy
    return np.array(g.resize((round(g.width * sx), round(g.height * sy)), Image.LANCZOS)) / 255.0


DOOR_SOURCES = ("114", "111", "75", "81", "95")                 # vanilla's door numbers
SIGN_SOURCES = ("114", "75", "95")                              # and signs (01_114, 04_75, 02_95)
SIGN_FILES = {"114": "VltSignWelcome01_114", "75": "VltSignWelcome04_75", "95": "VltSignWelcome02_95"}


def vanilla_digits(sources, load, mask_of):
    """Each digit vanilla has, as an array cut from the first number that has it, plus a 6 (a 9
    turned over). load(n) is number n's array, mask_of(a) its letters' mask."""
    got = {}
    for n in sources:
        a = load(n)
        runs = [r for r in cols(mask_of(a)) if r[0] > 650 or a.shape[1] == 256]
        for ch, (c0, c1) in zip(n, runs[-len(n):]):
            got.setdefault(ch, a[:, c0:c1 + 1])
    if "6" not in got and "9" in got:
        got["6"] = got["9"][::-1, ::-1]
    return got


def door_number():
    """The door's 256 x 256 texture: flat colour, the number in the alpha."""
    v114 = texture("Interiors/Vault/Vault111/VaultNumber114_d.dds")
    top, bottom = 7, 134                                        # every vanilla number's rows
    load = lambda n: np.array(texture(f"Interiors/Vault/Vault111/VaultNumber{n}_d.dds").getchannel("A")).astype(float)[top:bottom]
    have = vanilla_digits(DOOR_SOURCES, load, lambda a: a > 128)
    # Wear for a drawn digit: every vanilla door number's alpha over its clean shape, the digit
    # laid on each glyph in turn.
    srcs = []
    for n in DOOR_SOURCES:
        a = load(n)
        for c0, c1 in cols(a > 128):
            srcs.append((a[:, c0:c1 + 1], closed(a[:, c0:c1 + 1] > 40, 7)))

    def drawn(ch):
        g = glyph(ch, b"SemiBold Condensed", bottom - top, have["5"].shape[1])
        worn = np.full(g.shape, np.nan)
        for a, cl in srcs:
            h, w = min(g.shape[0], a.shape[0]), min(g.shape[1], a.shape[1])
            r = np.full(g.shape, np.nan)
            r[:h, :w] = np.where(cl[:h, :w], a[:h, :w] / 255.0, np.nan)
            fill = np.isnan(worn) & ~np.isnan(r)
            worn[fill] = r[fill]
        return g * np.nan_to_num(worn, nan=1.0) * 255

    def rewear(g, k):
        """A vanilla digit again, worn differently: its clean shape, with the wear of the k'th
        other vanilla glyphs (each fills what those before it didn't cover)."""
        clean = closed(g > 40, 7) * 255.0
        worn = np.full(g.shape, np.nan)
        # the wide glyphs (the 1s have little to give), each inside its own edge, so no outline
        # comes across
        wide = sorted(srcs, key=lambda s: -s[0].shape[1])[:6]
        wide = wide[k % len(wide):] + wide[:k % len(wide)]
        for a, cl in wide:
            cl = np.array(Image.fromarray(cl.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 127
            h, w = min(g.shape[0], a.shape[0]), min(g.shape[1], a.shape[1])
            r = np.full(g.shape, np.nan)
            r[:h, :w] = np.where(cl[:h, :w], a[:h, :w] / 255.0, np.nan)
            fill = np.isnan(worn) & ~np.isnan(r)
            worn[fill] = r[fill]
        return clean * np.nan_to_num(worn, nan=1.0)

    glyphs, seen = [], {}
    for ch in NUMBER:
        k = seen[ch] = seen.get(ch, -1) + 1
        g = have[ch] if ch in have else drawn(ch)
        glyphs.append(g if k == 0 else rewear(g, k))
    # Vanilla's slots: 114's three, 95's two (each glyph centred in its slot)
    centres = {3: (52.5, 128.5, 204.0), 2: (91.0, 165.5), 1: (128.0,)}[len(NUMBER)]
    alpha = np.zeros((256, 256))
    for g, centre in zip(glyphs, centres):
        x0 = round(centre - g.shape[1] / 2)
        sl = (slice(top, top + g.shape[0]), slice(x0, x0 + g.shape[1]))
        alpha[sl] = np.maximum(alpha[sl], g)
    img = v114.copy()
    img.putalpha(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)))
    return img


def sign():
    """The gear room's sign, 1024 x 256: 'VAULT' and the number."""
    s114 = np.array(texture("Interiors/Vault/VltSignWelcome01_114_d.dds")).astype(float)
    s95 = np.array(texture("Interiors/Vault/VltSignWelcome02_95_d.dds")).astype(float)

    def faces(s):
        return np.clip((s[..., :3].min(2) - 110) / (225 - 110), 0, 1)   # white letters, 0..1

    def shadows(s):
        return (s[..., 0] < 150) & (s[..., 2] > 182)              # the lighter blue

    f114, f95 = faces(s114), faces(s95)
    face_rgb = np.median(s114[f114 > 0.99][:, :3], axis=0)
    shade_rgb = np.median(s114[shadows(s114) & (f114 == 0)][:, :3], axis=0)
    bg_rgb = np.median(s114[(f114 == 0) & ~shadows(s114)][:, :3], axis=0)
    # The shadow's offset: the shift of the faces that best covers the shadow.
    sh = shadows(s114)
    dy, dx = max(((dy, dx) for dy in range(0, 21) for dx in range(-20, 21)),
                 key=lambda d: (np.roll(np.roll(f114 > 0.5, d[0], 0), d[1], 1) & sh).sum())

    # The digits' rows and spacing are Vault 95's; the digits, faces only, any vanilla sign's.
    runs95 = [r for r in cols(f95 > 0.5) if r[0] > 650]
    rows = np.where((f95[:, runs95[0][0]:runs95[-1][1] + 1] > 0.5).any(1))[0]
    r0, r1 = rows[0], rows[-1] + 1
    gap = runs95[1][0] - runs95[0][1] - 1
    start = runs95[0][0]
    load = lambda n: faces(np.array(texture(f"Interiors/Vault/{SIGN_FILES[n]}_d.dds")).astype(float))[r0:r1]
    have = vanilla_digits(SIGN_SOURCES, load, lambda a: a > 0.5)
    digits = [have[ch] if ch in have else np.clip(glyph(ch, b"Bold Condensed", r1 - r0, have["5"].shape[1]), 0, 1)
              for ch in NUMBER]
    width = sum(d.shape[1] for d in digits) + gap * (len(digits) - 1)
    room = 1024 - 12 - abs(dx) - start                         # to the texture's edge, shadow and all
    sx = min(1.0, room / width)                                # narrowed only if it must be
    face = f114.copy()
    face[:, 650:] = 0                                          # 'VAULT' stays, '114' goes
    x = start
    for d in digits:
        w = round(d.shape[1] * sx)
        d = np.array(Image.fromarray((d * 255).astype(np.uint8)).resize((w, d.shape[0]), Image.LANCZOS)) / 255.0
        face[r0:r1, x:x + w] = np.maximum(face[r0:r1, x:x + w], d)
        x += w + round(gap * sx)
    shade = np.roll(np.roll(face, dy, 0), dx, 1) * (1 - face)

    rgb = bg_rgb * (1 - face - shade)[..., None] + shade_rgb * shade[..., None] + face_rgb * face[..., None]
    # Alpha: vanilla's cracked paint over 'VAULT' as it was; over the new digits, the cracks
    # from vanilla's letters, moved across.
    clean114 = closed(((f114 > 0.5) | shadows(s114)), 5)
    cover = closed((face > 0.02) | (shade > 0.02), 5)
    alpha = s114[..., 3].copy()
    alpha[:, 650:] = 0
    new = cover.copy()
    new[:, :650] = False
    shifts = [(oy, ox) for ox in range(-640, -40, 37) for oy in (0, 9, -9)]
    w = wear(s114[..., 3], clean114, new, shifts)
    alpha[new] = 255 * w[new]
    img = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    print(f"  sign: shadow offset ({dx}, {dy}), digits from x {start}, narrowed to {sx:.2f}, ending at x {x - round(gap * sx)}")
    return Image.fromarray(img, "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", help="the game's Data folder, to copy the files into")
    args = ap.parse_args()
    out = out_dir("vault_number")
    mod = out / "mod"
    tex_dir, mat_dir = mod / "Textures" / MOD_PATH, mod / "Materials" / MOD_PATH
    tex_dir.mkdir(parents=True, exist_ok=True)
    mat_dir.mkdir(parents=True, exist_ok=True)
    tex = MOD_PATH.replace("/", "\\")
    files = []

    door = door_number()
    f = tex_dir / f"VaultNumber{NUMBER}_d.dds"
    save_dds(door, f, "DXT5")
    files.append(f)
    f = mat_dir / f"VaultNumber{NUMBER}.BGSM"
    f.write_bytes(material("Interiors/Vault/Vault111/VaultNumber114.BGSM",
                           {"Interiors/Vault/Vault111/VaultNumber114_d.dds": f"{tex}\\VaultNumber{NUMBER}_d.dds"}))
    files.append(f)

    s = sign()
    f = tex_dir / f"VltSignWelcome01_{NUMBER}_d.dds"
    save_dds(s, f, "DXT5")
    files.append(f)
    f = mat_dir / f"VltSignWelcome01_{NUMBER}.BGSM"
    f.write_bytes(material("Interiors/Vault/VltSignWelcome01_114.BGSM",
                           {"Interiors/Vault/VltSignWelcome01_114_d.dds": f"{tex}\\VltSignWelcome01_{NUMBER}_d.dds"}))
    files.append(f)

    # Previews: each on grey, as the game would show it (alpha over the wall).
    for img, name in ((door, "door"), (s, "sign")):
        bg = Image.new("RGBA", img.size, (40, 40, 40, 255))
        Image.alpha_composite(bg, img).convert("RGB").save(out / f"{name}_preview.png")
    print(f"  wrote {len(files)} files under {mod}")
    if args.install:
        data = Path(args.install)
        for f in files:
            dest = data / f.relative_to(mod)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
        print(f"  installed {len(files)} files under {data}")


if __name__ == "__main__":
    main()
