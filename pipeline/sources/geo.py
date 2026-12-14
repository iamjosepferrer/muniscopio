"""Municipal boundaries: decode the TopoJSON once, keep area and centroid per municipality."""
import json
import shutil

import numpy as np
import pandas as pd
from pyproj import Geod

from config import DATA, URLS
from fetch import download

GEOD = Geod(ellps="GRS80")
TOPO = DATA / "geo" / "municipalities.topo.json"


def fetch():
    path = download(URLS["geo"], "municipalities.topo.json", max_age_days=365)
    TOPO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, TOPO)


def load_rings() -> dict[str, list[np.ndarray]]:
    """INE code -> list of outer rings as (n, 2) arrays of lon, lat."""
    t = json.loads(TOPO.read_text(encoding="utf-8"))
    sx, sy = t["transform"]["scale"]
    tx, ty = t["transform"]["translate"]
    arcs = [np.cumsum(np.array(a, dtype=float), axis=0) * (sx, sy) + (tx, ty) for a in t["arcs"]]

    def ring(idx):
        parts = []
        for i in idx:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            parts.append(a if not parts else a[1:])
        return np.vstack(parts)

    out = {}
    for g in t["objects"]["municipalities"]["geometries"]:
        code = g.get("id")
        if not code or "arcs" not in g:
            continue
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        out.setdefault(code, []).extend(ring(p[0]) for p in polys)
    return out


def parse() -> pd.DataFrame:
    rows = []
    for code, rings in load_rings().items():
        areas = [abs(GEOD.polygon_area_perimeter(r[:, 0], r[:, 1])[0]) / 1e6 for r in rings]
        big = rings[int(np.argmax(areas))]
        rows.append({"code": code, "area_km2": round(sum(areas), 3),
                     "lon": round(float(big[:, 0].mean()), 4), "lat": round(float(big[:, 1].mean()), 4)})
    df = pd.DataFrame(rows).sort_values("code")
    df.to_parquet(DATA / "geo.parquet", index=False)
    print(f"  [geo] {len(df):,} shapes")
    return df
