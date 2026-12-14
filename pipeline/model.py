"""Joins the parquet store into aligned arrays and derives every indicator the site shows."""
import json
import re
import unicodedata
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from config import DATA
from sources import geo, sepe


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def province_names() -> dict[str, str]:
    t = json.loads(geo.TOPO.read_text(encoding="utf-8"))
    return {g["id"]: g["properties"]["name"] for g in t["objects"]["provinces"]["geometries"] if g.get("id")}


def pct(new, old):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((old > 0) & np.isfinite(new), (new / old - 1) * 100, np.nan)


def rank_desc(values: np.ndarray, groups: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Rank 1 = highest. Returns (rank, group size); NaN where the value is missing."""
    s = pd.Series(values)
    if groups is None:
        return s.rank(ascending=False, method="min").to_numpy(), np.full(len(s), s.notna().sum())
    g = pd.Series(groups)
    return (s.groupby(g).rank(ascending=False, method="min").to_numpy(),
            s.notna().groupby(g).transform("sum").to_numpy())


@dataclass
class Model:
    m: pd.DataFrame                      # one row per municipality, indexed 0..n-1
    years: np.ndarray                    # padron years
    pop: np.ndarray                      # [year, muni]
    inc_years: np.ndarray
    inc: dict[str, np.ndarray]           # id -> [year, muni]
    months: np.ndarray                   # YYYYMM
    paro: np.ndarray                     # [month, muni], NaN when missing or suppressed
    paro_lt5: np.ndarray                 # [month, muni] bool
    paro_latest: pd.DataFrame            # breakdown for the latest month, aligned to m
    season: np.ndarray                   # [12, muni] monthly profile, 100 = annual mean
    season_years: list[int]
    paro_year_rate: np.ndarray           # [year, muni] annual mean per 100 residents
    paro_years: np.ndarray
    prov: dict = field(default_factory=dict)   # code -> aggregates
    spain: dict = field(default_factory=dict)


def build() -> Model:
    warnings.filterwarnings("ignore", category=RuntimeWarning)   # all-missing slices are expected
    pad = pd.read_parquet(DATA / "padron.parquet")
    g = pd.read_parquet(DATA / "geo.parquet").set_index("code")
    latest_year = int(pad.year.max())
    alive = pad[pad.year == latest_year].set_index("code")
    codes = sorted(c for c in alive.index if c in g.index)
    missing = sorted(set(alive.index) - set(g.index))
    if missing:
        print(f"  [model] {len(missing)} municipalities without a boundary are left out: {', '.join(missing[:8])}")
    pnames = province_names()

    m = pd.DataFrame({"code": codes})
    m["name"] = alive.loc[codes, "name"].to_numpy()
    m["prov"] = m.code.str[:2]
    m["prov_name"] = m.prov.map(pnames)
    m["prov_slug"] = m.prov_name.map(slugify)
    m["slug"] = m.name.map(slugify)
    dup = m.duplicated(["prov_slug", "slug"], keep=False)
    m.loc[dup, "slug"] = m.loc[dup, "slug"] + "-" + m.loc[dup, "code"]
    m["path"] = "/" + m.prov_slug + "/" + m.slug + "/"
    m[["area_km2", "lon", "lat"]] = g.loc[codes, ["area_km2", "lon", "lat"]].to_numpy()
    idx = {c: i for i, c in enumerate(codes)}
    n = len(m)

    # population
    years = np.arange(pad.year.min(), latest_year + 1)          # 1997 has no official figure and stays empty
    pop = np.full((len(years), n), np.nan)
    pp = pad[pad.code.isin(idx)]
    pop[np.searchsorted(years, pp.year), pp.code.map(idx)] = pp.total.astype(float)
    for col in ("men", "women"):
        m[col] = alive.loc[codes, col].astype(float).to_numpy()
    last = pop[-1]
    m["pop"] = last
    m["density"] = last / m.area_km2
    m["pop_chg1"] = pct(last, pop[-2])
    m["pop_chg10"] = pct(last, pop[-11])
    first_i = np.argmax(np.isfinite(pop), axis=0)
    m["pop_first_year"] = years[first_i]
    m["pop_chg_all"] = pct(last, pop[first_i, np.arange(n)])
    peak_i = np.nanargmax(pop, axis=0)
    m["pop_peak_year"] = years[peak_i]
    m["pop_peak"] = pop[peak_i, np.arange(n)]
    # consecutive years rising (+) or falling (-) up to the latest figure
    filled = pd.DataFrame(pop).ffill().to_numpy()
    sign = np.sign(np.diff(filled, axis=0))[np.isin(years[1:], pad.year.unique())]
    streak = np.zeros(n, dtype=int)
    running = np.ones(n, dtype=bool)
    for row in sign[::-1]:
        running &= (row == sign[-1]) & (row != 0)
        streak += running
    m["pop_streak"] = streak * sign[-1]

    # income
    ren = pd.read_parquet(DATA / "renta.parquet")
    ren = ren[ren.code.isin(idx)]
    inc_years = np.array(sorted(ren.year.unique()))
    inc = {}
    for k in ("net_pc", "net_hh", "median_cu"):
        a = np.full((len(inc_years), n), np.nan)
        a[np.searchsorted(inc_years, ren.year), ren.code.map(idx)] = ren[k].to_numpy(dtype=float)
        inc[k] = a
        m[k] = a[-1]
    m["net_pc_chg"] = pct(inc["net_pc"][-1], inc["net_pc"][0])

    # registered unemployment
    sp = sepe.load()
    sp = sp[sp.code.isin(idx)]
    months = np.array(sorted(sp.month.unique()))
    mi, ci = np.searchsorted(months, sp.month), sp.code.map(idx).to_numpy()
    paro = np.full((len(months), n), np.nan)
    paro[mi, ci] = sp.total.astype(float).to_numpy()
    lt5 = np.zeros((len(months), n), dtype=bool)
    lt5[mi, ci] = sp.total_lt5.to_numpy()
    latest = sp[sp.month == months[-1]].set_index("code").reindex(codes).reset_index(drop=True)
    m["paro"] = paro[-1]
    m["paro_lt5"] = lt5[-1]
    prev = np.where(months == months[-1] - 100)[0]
    m["paro_yoy"] = pct(paro[-1], paro[prev[0]]) if len(prev) else np.nan
    m["paro_per100"] = paro[-1] / last * 100

    myear, mmon = months // 100, months % 100
    complete = [int(y) for y in np.unique(myear) if (myear == y).sum() == 12]
    season_years = complete[-5:]
    prof = np.stack([np.nanmean(paro[np.isin(myear, season_years) & (mmon == k)], axis=0) for k in range(1, 13)])
    mean = np.nanmean(prof, axis=0)
    ok = (mean >= 20) & np.isfinite(prof).all(axis=0)      # tiny counts are noise, not seasonality
    season = np.where(ok, prof / mean * 100, np.nan)
    m["season_amp"] = np.where(ok, season.max(axis=0) - season.min(axis=0), np.nan)
    m["season_peak"] = np.where(ok, season.argmax(axis=0) + 1, 0)
    m["season_low"] = np.where(ok, season.argmin(axis=0) + 1, 0)

    paro_years = np.unique(myear)
    rate = np.full((len(paro_years), n), np.nan)
    for j, y in enumerate(paro_years):
        yi = np.where(years == min(y, years[-1]))[0][0]
        rate[j] = np.nanmean(paro[myear == y], axis=0) / pop[yi] * 100

    # ranks
    for col in ("pop", "pop_chg10", "net_pc", "paro_per100", "density", "season_amp"):
        m[f"{col}_rk"], m[f"{col}_n"] = rank_desc(m[col].to_numpy())
        m[f"{col}_rkp"], m[f"{col}_np"] = rank_desc(m[col].to_numpy(), m.prov.to_numpy())

    model = Model(m, years, pop, inc_years, inc, months, paro, lt5, latest, season, season_years, rate, paro_years)

    # province and national reference series (sums of published municipal figures)
    def agg(mask):
        p = np.where(np.isfinite(pop[:, mask]).any(axis=1), np.nansum(pop[:, mask], axis=1), np.nan)
        return {"pop": p, "paro": np.nansum(paro[:, mask], axis=1),
                "net_pc": np.nanmedian(inc["net_pc"][:, mask], axis=1),
                "paro_per100": np.nansum(paro[-1, mask]) / np.nansum(last[mask]) * 100}
    model.spain = agg(np.ones(n, dtype=bool))
    for code in sorted(m.prov.unique()):
        model.prov[code] = agg((m.prov == code).to_numpy())
    print(f"  [model] {n:,} municipalities, population {years[0]} to {years[-1]}, "
          f"unemployment {months[0]} to {months[-1]}, income {inc_years[0]} to {inc_years[-1]}")
    return model
