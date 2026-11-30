"""Build assets/klondike/maps/*.jpg: the journey map's close-ups, from two 1897 maps.

Developer tool, not part of the game: needs python3-numpy and python3-pil (apt). The
game only loads the finished JPEGs; nothing is filtered while playing.

    python3 tools/make_klondike_maps.py SOURCES

SOURCES/ holds the two scans from Wikimedia Commons, under their Commons file names
(spaces as underscores), listed in SOURCE_FILES below. CREDITS.md has their links.

How: each map gets control points, the pixel where it printed a town whose real
latitude and longitude we know (read off the scans by eye). A thin-plate spline through
them takes every screen pixel of a close-up (regions.py) to a pixel of the old map, so
the map's own towns, rivers and coast land where the game draws its routes, even where
the 1897 surveyors were a degree out. Stanford's map (finer, and the north) is laid
over the Century Atlas (the prairies). Then one style for all: sepia ink on paper,
lightened so the routes drawn on top stand out, a hint of blue for water, paper grain
and darker, worn edges. Fixed random seeds: every run gives the same files.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dobrowney.games.klondike import regions  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
OUT = ROOT / "assets" / "klondike" / "maps"

SOURCE_FILES = {
    "stanford": "Stanford's_Map,_shewing_the_position_of_the_Yukon_goldfields,_north_west_"
                "territories,_dominion_of_Canada,_1897_-_btv1b53029513k.jpg",
    "century": "The_century_atlas._Manitoba,_British_Columba_and_the_Northwest_"
               "Territories_(12797058734).jpg",
}

# (name, latitude, longitude, x, y on the scan)
POINTS = {
    "stanford": [
        ("Dawson City", 64.06, -139.43, 4920, 2293), ("Fort Selkirk", 62.78, -137.38, 5041, 2644),
        ("Stewart River", 63.31, -139.43, 4853, 2489), ("Miles Canyon", 60.67, -135.03, 5266, 3157),
        ("Lake Bennett", 59.85, -134.99, 5226, 3324), ("Chilkoot Pass", 59.70, -135.24, 5194, 3399),
        ("White Pass", 59.62, -135.14, 5226, 3431), ("Dyea", 59.51, -135.36, 5190, 3455),
        ("Skagway", 59.46, -135.31, 5210, 3478), ("Hootalinqua", 61.58, -134.90, 5313, 2913),
        ("Lake Laberge", 61.20, -135.20, 5258, 3008), ("Teslin Lake", 60.17, -132.72, 5571, 3282),
        ("Telegraph Creek", 57.90, -131.16, 5668, 3814), ("Wrangell", 56.47, -132.38, 5500, 4207),
        ("Dease Lake", 58.44, -130.01, 5856, 3555), ("Fort McPherson", 67.43, -134.88, 5575, 1437),
        ("Fort Good Hope", 66.26, -128.63, 6065, 1697), ("Fort Norman", 64.90, -125.57, 6505, 1903),
        ("Fort Simpson", 61.86, -121.35, 6884, 2558), ("Fort Liard", 60.24, -123.47, 6692, 3069),
        ("Fort Providence", 61.35, -117.65, 7365, 2626), ("Fort St. John", 56.25, -120.85, 7016, 4025),
        ("Peace River Crossing", 56.23, -117.29, 7529, 3939),
        ("Fort Vermilion", 58.39, -116.00, 7605, 3279), ("Fort McLeod", 54.99, -123.03, 6770, 4371),
        ("Lesser Slave Lake", 55.40, -115.50, 7761, 4055),
        ("New Westminster", 49.21, -122.91, 6938, 5831), ("Quesnel", 52.98, -122.49, 6924, 4876),
        ("Ashcroft", 50.72, -121.28, 7067, 5367), ("Lytton", 50.23, -121.58, 7057, 5529),
        ("Fort George", 53.91, -122.75, 6900, 4633), ("Fort Yukon", 66.56, -145.27, 4470, 1695),
        ("Circle City", 65.83, -144.06, 4564, 1936), ("Mount St. Elias", 60.29, -140.93, 4491, 3259),
        ("Mount Wrangell", 62.00, -144.00, 4266, 2895),
    ],
    "century": [
        ("Winnipeg", 49.90, -97.14, 2280, 1375), ("Brandon", 49.85, -99.95, 2100, 1405),
        ("Regina", 50.45, -104.61, 1840, 1425), ("Saskatoon", 52.13, -106.67, 1687, 1272),
        ("Prince Albert", 53.20, -105.75, 1708, 1110), ("Grand Forks", 47.92, -97.03, 2250, 1515),
        ("Edmonton", 53.54, -113.49, 1293, 1126), ("Calgary", 51.05, -114.07, 1276, 1350),
        ("Athabasca Landing", 54.72, -113.29, 1283, 1046), ("Red Deer", 52.27, -113.81, 1289, 1246),
        ("Lac la Biche", 54.77, -111.97, 1357, 989), ("Lesser Slave Lake", 55.40, -115.50, 1161, 937),
        ("Fort Simpson", 61.86, -121.35, 948, 306), ("Fort Liard", 60.24, -123.47, 808, 436),
        ("Fort Providence", 61.35, -117.65, 1012, 407), ("Fort Resolution", 61.17, -113.67, 1274, 390),
        ("Fort Smith", 60.00, -111.90, 1290, 542), ("Fort Chipewyan", 58.72, -111.15, 1413, 695),
        ("Fort Vermilion", 58.39, -116.00, 1060, 645), ("Fort Nelson", 58.81, -122.70, 752, 594),
        ("Hay River", 60.82, -115.80, 1192, 439), ("Fort St. John", 56.25, -120.85, 901, 843),
        ("Hudson's Hope", 56.03, -121.90, 850, 856), ("Dunvegan", 55.92, -118.60, 1017, 881),
        ("Quesnel", 52.98, -122.49, 770, 1132), ("Ashcroft", 50.72, -121.28, 796, 1357),
        ("Clinton", 51.09, -121.59, 792, 1326), ("Vancouver", 49.28, -123.12, 695, 1487),
        ("New Westminster", 49.21, -122.91, 727, 1499), ("Lytton", 50.23, -121.58, 806, 1404),
        ("Hope", 49.38, -121.44, 803, 1484),
    ],
}

# the printed map inside each scan (x0, y0, x1, y1): beyond it is margin and title
INSIDE = {"stanford": (330, 400, 7800, 6180), "century": (40, 40, 2460, 1715)}
FEATHER = {"stanford": 120, "century": 50}       # soft edges, in scan pixels
ON_TOP = ["century", "stanford"]                  # drawn in this order

PAPER = np.array([236, 222, 190], np.float32)
INK = np.array([88, 64, 42], np.float32)
WATER = np.array([196, 206, 196], np.float32)
LIGHTEN = 0.20          # ink only goes 80% of the way from paper to INK
SMOOTH = 2e-4           # spline smoothing: tolerates small errors in the readings


# ---- the warp --------------------------------------------------------------------------
def _uv(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Degrees to a roughly even plane (longitude squeezed at 58 degrees north)."""
    return np.stack([(lon + 125) * 0.53, lat - 58], -1)


class ThinPlate:
    """A thin-plate spline from (lat, lon) to scan pixels through the control points."""

    def __init__(self, pts):
        lat = np.array([p[1] for p in pts]); lon = np.array([p[2] for p in pts])
        xy = np.array([[p[3], p[4]] for p in pts], np.float64)
        self.c = _uv(lat, lon)
        n = len(pts)
        k = self._kernel(self.c[:, None, :] - self.c[None, :, :]) + SMOOTH * np.eye(n) * n
        p = np.hstack([np.ones((n, 1)), self.c])
        a = np.zeros((n + 3, n + 3))
        a[:n, :n], a[:n, n:], a[n:, :n] = k, p, p.T
        b = np.zeros((n + 3, 2))
        b[:n] = xy
        self.w = np.linalg.solve(a, b)

    @staticmethod
    def _kernel(d: np.ndarray) -> np.ndarray:
        r2 = (d ** 2).sum(-1)
        return np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)) / 2, 0.0)

    def __call__(self, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        uv = _uv(lat, lon).reshape(-1, 2)
        out = np.empty((len(uv), 2))
        for i in range(0, len(uv), 20000):                  # in chunks: memory
            q = uv[i:i + 20000]
            k = self._kernel(q[:, None, :] - self.c[None, :, :])
            out[i:i + 20000] = k @ self.w[:-3] + self.w[-3] + q @ self.w[-2:]
        return out.reshape(lat.shape + (2,))


def sample(img: np.ndarray, xy: np.ndarray) -> np.ndarray:
    """Bilinear sample of img (h, w, c) at float pixel positions xy (..., 2)."""
    h, w = img.shape[:2]
    x = np.clip(xy[..., 0], 0, w - 1.001); y = np.clip(xy[..., 1], 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def inside_weight(key: str, xy: np.ndarray) -> np.ndarray:
    x0, y0, x1, y1 = INSIDE[key]
    d = np.minimum.reduce([xy[..., 0] - x0, x1 - xy[..., 0], xy[..., 1] - y0, y1 - xy[..., 1]])
    return np.clip(d / FEATHER[key], 0, 1)


# ---- the look ----------------------------------------------------------------------------
def tone(rgb: np.ndarray) -> np.ndarray:
    """Any old map in the same sepia: how dark it is decides how much ink."""
    lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 98)
    t = np.clip((lum - lo) / max(hi - lo, 1), 0, 1)[..., None]
    t = LIGHTEN + (1 - LIGHTEN) * t                       # 1 = paper, LIGHTEN = full ink
    out = INK + (PAPER - INK) * t
    blue = np.clip((rgb[..., 2] - rgb[..., 0]) / 40.0, 0, 1)[..., None] * 0.6
    return out * (1 - blue) + WATER * t * blue


def paper(size: tuple[int, int], seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Grain and stains (added) and worn edges (multiplied), for one image."""
    rng = np.random.default_rng(seed)
    w, h = size
    grain = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(1.2))
    blot = Image.fromarray((rng.random((h // 16, w // 16)) * 255).astype(np.uint8)).resize(
        (w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18))
    add = (np.asarray(grain, np.float32) - 128) * 0.10 + (np.asarray(blot, np.float32) - 128) * 0.12
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32)
    wear = 1 - 0.22 * np.clip(1 - edge / 70, 0, 1) ** 2
    return add[..., None], wear[..., None]


def build(region: regions.Region, maps: dict, splines: dict, seed: int) -> Image.Image:
    proj = regions.Projection(region)
    w, h = regions.MAP_SIZE
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    lat, lon = proj.latlon(xs + 0.5, ys + 0.5)
    out = np.broadcast_to(PAPER, (h, w, 3)).astype(np.float32).copy()
    for key in ON_TOP:
        xy = splines[key](lat, lon)
        a = inside_weight(key, xy)[..., None]
        if a.max() == 0:
            continue
        rgb = sample(maps[key], xy)
        out = out * (1 - a) + tone(rgb) * a
    add, wear = paper((w, h), seed)
    out = np.clip((out + add) * wear, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def main(src: Path) -> None:
    maps = {k: np.asarray(Image.open(src / f).convert("RGB"), np.float32)
            for k, f in SOURCE_FILES.items()}
    splines = {k: ThinPlate(POINTS[k]) for k in maps}
    OUT.mkdir(parents=True, exist_ok=True)
    for i, region in enumerate([regions.WHOLE] + regions.REGIONS):
        img = build(region, maps, splines, seed=1897 + i)
        path = OUT / f"{region.key}.jpg"
        img.save(path, quality=84, optimize=True)
        print(f"{path.name}  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
