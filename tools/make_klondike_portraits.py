"""Build assets/klondike/portraits/**.jpg from public-domain photographs of 1897-1900.

Developer tool, not part of the game: needs python3-numpy and python3-pil (apt).

    python3 tools/make_klondike_portraits.py SOURCES

SOURCES/ holds each picture named in klondike_portraits.json, from Wikimedia Commons (any
size: 1920 pixels wide is plenty), saved under its Commons file name with spaces as
underscores. The crop boxes are fractions of the picture (0 to 1), so any size works.
Every picture is cut to head and shoulders, given the same sepia as the journey map, a
little contrast and slightly darker edges (STYLE: change `tone` to give them all another
look), and saved at 160 x 200. It also prints the table for CREDITS.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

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


def main(src: Path) -> None:
    for name, (title, box) in sorted(PICTURES.items()):
        img = Image.open(src / local_name(title)).convert("RGB")
        w, h = img.size
        img = img.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
        img = tone(img.resize(SIZE, Image.LANCZOS))
        path = OUT / f"{name}.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, quality=86, optimize=True)
    print(f"{len(PICTURES)} portraits\n")
    print("| File | Photograph | By | Date | Licence |")
    print("| --- | --- | --- | --- | --- |")
    for name, d in sorted(DATA.items()):
        title = d["file"].removeprefix("File:").rsplit(".", 1)[0]
        title = title if len(title) < 70 else title[:67] + "..."
        print(f"| `{name}.jpg` | [{title}]({d['page']}) | {d['by'] or 'unknown'} | "
              f"{d['date'] or 'unknown'} | {d['licence']} |")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
