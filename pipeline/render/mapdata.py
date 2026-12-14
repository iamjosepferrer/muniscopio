"""Compact files for the map: one index of municipalities, one file per variable."""
import json
import shutil

import numpy as np

from config import DIST
from sources import geo

PCT = {"pop": "pop", "chg10": "pop_chg10", "net_pc": "net_pc", "paro100": "paro_per100", "season": "season_amp", "density": "density"}


def variables(M):
    y, m = M.years, M.m
    from_2006 = y >= y[0] + 10
    chg10 = np.full_like(M.pop, np.nan)
    chg10[10:] = (M.pop[10:] / M.pop[:-10] - 1) * 100
    span = f"{M.season_years[0]} a {M.season_years[-1]}"
    return [
        dict(id="pop_chg10", cat="Población", label="Variación de la población en diez años", label_en="Population change over ten years",
             unit="%", dec=1, scale="diverging", mode="diverging", years=y[from_2006], data=chg10[from_2006]),
        dict(id="pop_streak", cat="Población", label="Años seguidos ganando o perdiendo población", label_en="Consecutive years gaining or losing population",
             unit="años", dec=0, scale="diverging", mode="diverging", years=[int(y[-1])], data=m.pop_streak.to_numpy(float)[None]),
        dict(id="pop", cat="Población", label="Habitantes", label_en="Residents", unit="", dec=0, scale="blue", mode="log",
             years=y, data=M.pop),
        dict(id="density", cat="Población", label="Habitantes por km²", label_en="Residents per km²", unit="", dec=1, scale="blue",
             mode="log", years=y, data=M.pop / m.area_km2.to_numpy()),
        dict(id="paro_per100", cat="Empleo", label="Paro registrado por 100 habitantes, media del año",
             label_en="Registered unemployed per 100 residents, yearly mean", unit="", dec=1, scale="plum", mode="quantile",
             years=M.paro_years, data=M.paro_year_rate),
        dict(id="season_amp", cat="Empleo", label=f"Estacionalidad del paro ({span})", label_en=f"Seasonality of unemployment ({span})",
             unit="puntos", dec=0, scale="tide", mode="quantile", years=[int(M.season_years[-1])], data=m.season_amp.to_numpy(float)[None]),
        dict(id="net_pc", cat="Renta", label="Renta neta media por persona", label_en="Net income per person", unit="€", dec=0,
             scale="ochre", mode="log", years=M.inc_years, data=M.inc["net_pc"]),
        dict(id="net_hh", cat="Renta", label="Renta neta media por hogar", label_en="Net income per household", unit="€", dec=0,
             scale="ochre", mode="log", years=M.inc_years, data=M.inc["net_hh"]),
        dict(id="median_cu", cat="Renta", label="Mediana de la renta por unidad de consumo", label_en="Median income per consumption unit",
             unit="€", dec=0, scale="ochre", mode="log", years=M.inc_years, data=M.inc["median_cu"]),
    ]


def _hist(x, log, bins=32):
    """Distribution of one indicator across municipalities, for the small histograms in the interface."""
    x = np.asarray(x, dtype=float)
    f = np.isfinite(x) & ((x > 0) if log else True)
    t = np.log10(x[f]) if log else x[f]
    lo, hi = np.percentile(t, [1, 99])
    c, _ = np.histogram(np.clip(t, lo, hi), bins=bins, range=(lo, hi))
    return {"c": c.tolist(), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "log": bool(log)}


def _clean(a, dec):
    return [None if not np.isfinite(v) else (int(round(v)) if dec == 0 else round(float(v), dec)) for v in a]


def write(M) -> None:
    out = DIST / "data"
    (out / "v").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(geo.TOPO, out / "geo.topo.json")
    m = M.m
    dump = lambda obj, path: path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    dump({"codes": m.code.tolist(), "names": m.name.tolist(), "prov": m.prov_name.tolist(), "paths": m.path.tolist(),
          "lon": m.lon.tolist(), "lat": m.lat.tolist(), "pop": _clean(m["pop"], 0), "chg10": _clean(m.pop_chg10, 1),
          "net_pc": _clean(m.net_pc, 0), "paro": _clean(m.paro, 0), "paro_lt5": m.paro_lt5.astype(int).tolist(),
          "paro100": _clean(m.paro_per100, 1), "season": _clean(m.season_amp, 0), "density": _clean(m.density, 1),
          "streak": [int(x) for x in m.pop_streak], "peak": (m.pop_peak_year == M.years[-1]).astype(int).tolist(),
          "pct": {k: _clean(m[c].rank(pct=True) * 100, 0) for k, c in PCT.items()},
          "dist": {k: _hist(m[c], k in ("pop", "density")) for k, c in PCT.items()},
          "median": {k: (None if not np.isfinite(m[c].median()) else round(float(m[c].median()), 1)) for k, c in PCT.items()},
          "pop_year": int(M.years[-1]), "inc_year": int(M.inc_years[-1]), "paro_month": int(M.months[-1])}, out / "munis.json")
    meta = []
    for v in variables(M):
        years = [int(x) for x in v["years"]]
        dump({"years": years, "values": [_clean(row, v["dec"]) for row in v["data"]]}, out / "v" / f"{v['id']}.json")
        meta.append({k: v[k] for k in ("id", "cat", "label", "label_en", "unit", "dec", "scale", "mode")}
                    | {"years": years, "hist": _hist(v["data"][-1], v["mode"] == "log")})
    dump(meta, out / "vars.json")
    print(f"  [map] {len(meta)} variables")
