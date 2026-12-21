"""Fetch Terrarium elevation tiles (AWS open data) for a lon/lat box and save a mosaic as .npy."""
import math, sys, io, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image

lon0, lat0, lon1, lat1, z = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
out = Path(sys.argv[6]); tiles = out.parent / "dem_tiles"; tiles.mkdir(exist_ok=True)

def tx(lon): return (lon + 180) / 360 * 2**z
def ty(lat):
    r = math.radians(lat); return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2**z
x0, x1 = int(tx(lon0)), int(tx(lon1)); y0, y1 = int(ty(lat1)), int(ty(lat0))
rows = []
for y in range(y0, y1 + 1):
    row = []
    for x in range(x0, x1 + 1):
        f = tiles / f"{z}_{x}_{y}.png"
        if not f.exists():
            req = urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
                                         headers={"User-Agent": "dem-fetch/1.0"})
            f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        a = np.asarray(Image.open(f).convert("RGB")).astype(np.float64)
        row.append(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)
    rows.append(np.hstack(row))
m = np.vstack(rows)
# crop to the exact box (Web Mercator pixel coords)
px = lambda lon: (tx(lon) - x0) * 256
py = lambda lat: (ty(lat) - y0) * 256
c = m[int(py(lat1)):int(py(lat0)), int(px(lon0)):int(px(lon1))]
np.save(out, c)
print("tiles", (x1 - x0 + 1) * (y1 - y0 + 1), "crop", c.shape, "elev m", round(c.min()), round(c.max()))
