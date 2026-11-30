"""Build assets/klondike/scenes/*.jpg: the pictures for the cut-scenes (#11).

Developer tool, not part of the game: needs python3-numpy and python3-pil (apt).

    python3 tools/make_klondike_scenes.py SOURCES

SOURCES/ holds each picture named in klondike_scenes.json, from Wikimedia Commons (any
size: 4000 pixels wide is plenty, even for the long panoramas), saved under its Commons
file name with spaces as underscores. The crop boxes are fractions of the picture (0 to 1).
Each picture gets the same sepia as the portraits and the journey map, and is saved at
the size it is shown: a little bigger than the cut-scene's frame (cutscenes.FRAME), so
the game can pan across it without ever scaling a picture while it plays. It also prints
the table for CREDITS.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_klondike_portraits import local_name, tone  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "klondike" / "scenes"
FRAME = (960, 540)          # keep in step with dobrowney/games/klondike/cutscenes.py
ROOM = 1.15                 # pictures are at least this much bigger than the frame
MAX_W = 2600                # long panoramas: as wide as this, at most

# klondike_scenes.json (next to this script): for each picture, the Commons file, the crop
# box and what CREDITS.md says about it:
# {"cpr_train": {"file": "File:...jpg", "box": [x0, y0, x1, y1] (fractions), "page": url,
#                "by": photographer, "date": "1885", "licence": "Public domain"}, ...}
DATA = json.loads(Path(__file__).with_name("klondike_scenes.json").read_text())


def fit(w: int, h: int) -> tuple[int, int]:
    """The size to save: covers the frame with room to move, keeping the shape."""
    s = max(FRAME[0] * ROOM / w, FRAME[1] * ROOM / h)
    if w / h > 2.2:                             # a panorama: as tall as the frame and a bit
        s = FRAME[1] * 1.04 / h
    nw, nh = round(w * s), round(h * s)
    if nw > MAX_W:
        nw, nh = MAX_W, round(h * MAX_W / w)
        nh = max(nh, FRAME[1])
    return nw, nh


def main(src: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, d in sorted(DATA.items()):
        img = Image.open(src / local_name(d["file"])).convert("RGB")
        w, h = img.size
        x0, y0, x1, y1 = d["box"]
        img = img.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
        size = fit(*img.size)
        if size[0] / size[1] != img.size[0] / img.size[1]:        # trim to the saved shape
            cw = min(img.size[0], round(img.size[1] * size[0] / size[1]))
            ch = min(img.size[1], round(img.size[0] * size[1] / size[0]))
            img = img.crop(((img.size[0] - cw) // 2, (img.size[1] - ch) // 2,
                            (img.size[0] + cw) // 2, (img.size[1] + ch) // 2))
        img = tone(img.resize(size, Image.LANCZOS))
        path = OUT / f"{name}.jpg"
        img.save(path, quality=84, optimize=True)
        print(f"{path.name:26s} {size[0]}x{size[1]}  {path.stat().st_size // 1024} KB")
    print("\n| File | Picture | By | Date | Licence |")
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
