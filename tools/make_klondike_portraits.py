"""Build assets/klondike/portraits/**.jpg from public-domain photographs of 1897-1900.

Developer tool, not part of the game: needs python3-numpy and python3-pil (apt).

    python3 tools/make_klondike_portraits.py SOURCES                  the game's look
    python3 tools/make_klondike_portraits.py SOURCES --look painted --out DIR
    python3 tools/make_klondike_portraits.py SOURCES --compare DIR    all looks, and
                                                                      DIR/compare.html

SOURCES/ holds each picture named in klondike_portraits.json, from Wikimedia Commons (any
size: 1920 pixels wide is plenty), saved under its Commons file name with spaces as
underscores. The crop boxes are fractions of the picture (0 to 1), so any size works.
Every picture is cut to head and shoulders, given the same sepia as the journey map, a
little contrast and slightly darker edges, and saved at 160 x 200. It also prints the
table for CREDITS.md.

Looks (#43): "sepia" (`tone`, in the game now), "painted" (hand-tinted: flat painted
shapes, a skin wash, coloured coats) and "pixel" (the painted colours in 40 x 50 big
pixels and 16 colours, like an old computer game). LOOK says which one the game uses.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "klondike" / "portraits"
SIZE = (160, 200)
PAPER = np.array([240, 228, 200], np.float32)
INK = np.array([52, 36, 22], np.float32)

# klondike_portraits.json (next to this script): for each picture, the Commons file, the
# crop box and what CREDITS.md says about it:
# {"people/clerk": {"file": "File:...jpg", "box": [x0, y0, x1, y1] (fractions), "page": url,
#                   "by": photographer, "date": "ca. 1899", "licence": "Public domain"}, ...}
DATA = json.loads(Path(__file__).with_name("klondike_portraits.json").read_text())
PICTURES = {k: (v["file"], tuple(v["box"])) for k, v in DATA.items()}


def local_name(title: str) -> str:
    return title.removeprefix("File:").replace(" ", "_")


def tone(img: Image.Image) -> Image.Image:
    gray = np.asarray(ImageOps.grayscale(img), np.float32)
    lo, hi = np.percentile(gray, 1.5), np.percentile(gray, 98.5)
    t = np.clip((gray - lo) / max(hi - lo, 1), 0, 1)[..., None]
    out = INK + (PAPER - INK) * t
    h, w = gray.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    out *= (1 - 0.18 * np.clip(d - 0.55, 0, 1) ** 1.5)[..., None]     # darker edges
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def stretch(img: Image.Image) -> np.ndarray:
    """The photo as grey 0..1, its darkest and lightest few percent clipped."""
    gray = np.asarray(ImageOps.grayscale(img), np.float32)
    lo, hi = np.percentile(gray, 1.5), np.percentile(gray, 98.5)
    return np.clip((gray - lo) / max(hi - lo, 1), 0, 1)


def blob(h: int, w: int, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    """A soft oval, 1 in the middle fading to 0 at the edge (fractions of the picture)."""
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx / w - cx) / rx, (yy / h - cy) / ry)
    return np.clip(1.4 - d, 0, 1) ** 1.2 / 1.4 ** 1.2


def ramp(t: np.ndarray, stops: list[tuple[float, tuple[int, int, int]]]) -> np.ndarray:
    """Colour each grey 0..1 along a list of (grey, colour) stops."""
    xs = [x for x, _ in stops]
    return np.stack([np.interp(t, xs, [c[i] for _, c in stops]) for i in range(3)], -1)


# ---- the painted, hand-tinted look --------------------------------------------------------
# Like the hand-coloured photographs of the time: flat, soft painted shapes with dark
# outlines, a warm skin wash over the face, colour in the coat, a pale wash behind; still
# brown in the shadows, on cream paper.
COATS = [(58, 74, 120), (62, 100, 70), (130, 56, 48), (104, 74, 48), (86, 66, 112)]
SKIN = np.array([240, 182, 146], np.float32)
CHEEK = np.array([222, 116, 104], np.float32)
SKY = np.array([206, 222, 214], np.float32)
WARM = [(0.0, (40, 28, 26)), (0.3, (104, 72, 52)), (0.65, (198, 162, 122)),
        (1.0, (248, 238, 214))]


def bilateral(t: np.ndarray, radius: int = 3, spread: float = 0.12) -> np.ndarray:
    """Smooth flat areas but keep the edges (eyes, mouth, the line of a coat)."""
    h, w = t.shape
    pad = np.pad(t, radius, mode="edge")
    total, weight = np.zeros_like(t), np.zeros_like(t)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            n = pad[radius + dy:radius + dy + h, radius + dx:radius + dx + w]
            k = np.exp(-(dx * dx + dy * dy) / (2 * (radius / 1.5) ** 2)
                       - (n - t) ** 2 / (2 * spread ** 2))
            total += n * k
            weight += k
    return total / weight


def edges_of(t: np.ndarray) -> np.ndarray:
    gy, gx = np.gradient(t)
    return np.hypot(gx, gy)


def local_detail(img: Image.Image, amount: float = 0.75) -> np.ndarray:
    """stretch(), with the small light and dark details (eyes, mouth) made stronger, so a
    dark or faded face keeps them through the painting."""
    t = stretch(img)
    wide = np.asarray(Image.fromarray((t * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    return np.clip(t + amount * (t - wide), 0, 1)


def painted(img: Image.Image, name: str = "") -> Image.Image:
    t = local_detail(img)
    for _ in range(4):
        t = bilateral(t, spread=0.1)
    x = t * 5
    f = np.clip((x - np.floor(x) - 0.3) / 0.4, 0, 1)
    bands = (np.floor(x) + f * f * (3 - 2 * f)) / 5            # flat shapes, soft borders
    t = np.clip(bands * 0.5 + t * 0.5, 0, 1)
    h, w = t.shape
    yy = np.mgrid[0:h, 0:w][0] / h
    out = ramp(t, WARM)
    a = lambda m: m[..., None]                                 # noqa: E731
    face = blob(h, w, 0.5, 0.38, 0.28, 0.25) * np.clip((t - 0.22) / 0.3, 0, 1)
    out = out * (1 - 0.7 * a(face)) + SKIN * (0.42 + 0.5 * a(t)) * 0.7 * a(face)
    cheeks = (blob(h, w, 0.40, 0.45, 0.06, 0.045) + blob(h, w, 0.60, 0.45, 0.06, 0.045)) * face
    out = out * (1 - 0.3 * a(cheeks)) + CHEEK * 0.3 * a(cheeks)
    coat = np.array(COATS[sum(map(ord, name)) % len(COATS)], np.float32)
    body = np.clip((yy - 0.6) / 0.15, 0, 1) * (1 - face)
    dark = np.clip((0.5 - t) / 0.3, 0, 1) * body
    out = out * (1 - 0.8 * a(dark)) + coat * (0.55 + 0.8 * a(t)) * 0.8 * a(dark)
    near = np.clip(blob(h, w, 0.5, 0.42, 0.36, 0.34) * 3, 0, 1)    # the face and around it
    back = np.clip((t - 0.62) / 0.2, 0, 1) * (1 - near) * np.clip((0.75 - yy) / 0.2, 0, 1)
    out = out * (1 - 0.6 * a(back)) + SKY * 0.6 * a(back)
    line = np.clip(edges_of(t) * 6 - 0.15, 0, 1)
    out *= 1 - 0.45 * a(line)                                  # painted outlines
    out += np.random.default_rng(sum(map(ord, name))).normal(0, 3, (h, w, 1))   # paper grain
    xx = np.mgrid[0:h, 0:w][1]
    d = np.hypot((xx - w / 2) / (w / 2), (yy * h - h / 2) / (h / 2))
    out *= a(1 - 0.2 * np.clip(d - 0.5, 0, 1) ** 1.5)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ---- the chunky pixel-art look --------------------------------------------------------------
# Like an old computer game: the painted colours in 40 x 50 big pixels, 16 colours, dark
# outlines.
PIXEL = (40, 50)
PALETTE = [(20, 14, 18), (56, 36, 30), (92, 60, 44), (134, 90, 62), (176, 124, 90),
           (214, 160, 122), (238, 192, 156), (248, 224, 192), (250, 242, 222),
           (44, 54, 98), (84, 112, 160), (54, 86, 62), (128, 46, 40), (198, 98, 84),
           (150, 138, 118), (204, 214, 202)]


def pixel(img: Image.Image, name: str = "") -> Image.Image:
    paint = painted(img.filter(ImageFilter.UnsharpMask(3, 160, 2)), name)
    small = paint.resize(PIXEL, Image.LANCZOS)
    pal = Image.new("P", (1, 1))
    pal.putpalette([v for c in PALETTE for v in c] + [0] * (768 - 3 * len(PALETTE)))
    small = np.asarray(small.quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB")).copy()
    lum = small.astype(np.float32).mean(-1)
    lo = np.asarray(ImageOps.grayscale(paint.resize(PIXEL, Image.BOX)), np.float32) / 255
    line = edges_of(lo) > 0.16
    small[line & (lum < 120)] = PALETTE[0]                     # outlines on the dark side
    return Image.fromarray(small).resize(SIZE, Image.NEAREST)


def crop(src: Path, title: str, box) -> Image.Image:
    img = Image.open(src / local_name(title)).convert("RGB")
    w, h = img.size
    return img.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))


LOOKS = {"sepia": lambda img, name: tone(img), "painted": painted, "pixel": pixel}
LOOK = "sepia"          # the look in the game now (#43: painted and pixel, to compare)


def build(src: Path, look: str = LOOK, out: Path = OUT, names=None) -> list[Path]:
    made = []
    for name in sorted(names or PICTURES):
        title, box = PICTURES[name]
        img = LOOKS[look](crop(src, title, box).resize(SIZE, Image.LANCZOS), name)
        path = out / f"{name}.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        if look == "pixel":             # sharp big pixels: no colour blurring
            img.save(path, quality=90, subsampling=0, optimize=True)
        else:
            img.save(path, quality=86, optimize=True)
        made.append(path)
    return made


def credits_table() -> None:
    print("| File | Photograph | By | Date | Licence |")
    print("| --- | --- | --- | --- | --- |")
    for name, d in sorted(DATA.items()):
        title = d["file"].removeprefix("File:").rsplit(".", 1)[0]
        title = title if len(title) < 70 else title[:67] + "..."
        print(f"| `{name}.jpg` | [{title}]({d['page']}) | {d['by'] or 'unknown'} | "
              f"{d['date'] or 'unknown'} | {d['licence']} |")


def compare_page(src: Path, out: Path) -> Path:
    """Every picture in every look, side by side, in OUT/<look>/ and OUT/compare.html."""
    for look in LOOKS:
        build(src, look, out / look)
    rows = []
    for name in sorted(PICTURES):
        cells = "".join(f'<td><img src="{look}/{name}.jpg" width="160" height="200"></td>'
                        for look in LOOKS)
        rows.append(f"<tr><th>{name}</th>{cells}</tr>")
    page = out / "compare.html"
    page.write_text(
        "<!doctype html><meta charset=utf-8><title>Klondike portraits: three looks</title>"
        "<style>body{font:16px Georgia,serif;background:#f0e4c8;color:#342416}"
        "td,th{padding:6px;text-align:center}th{text-align:right;font-weight:normal}"
        "img{image-rendering:pixelated}</style><h1>Klondike portraits: three looks</h1>"
        "<table><tr><th></th>" + "".join(f"<th>{look}</th>" for look in LOOKS) + "</tr>"
        + "".join(rows) + "</table>", encoding="utf-8")
    return page


def main(argv: list[str]) -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sources", type=Path)
    ap.add_argument("--look", choices=list(LOOKS), default=LOOK)
    ap.add_argument("--out", type=Path, default=OUT, help="where to save (default: the game)")
    ap.add_argument("--compare", type=Path, metavar="DIR",
                    help="make every look in DIR, with DIR/compare.html side by side")
    args = ap.parse_args(argv)
    if args.compare:
        print(compare_page(args.sources, args.compare))
        return
    print(f"{len(build(args.sources, args.look, args.out))} portraits ({args.look})\n")
    credits_table()


if __name__ == "__main__":
    main(sys.argv[1:])
