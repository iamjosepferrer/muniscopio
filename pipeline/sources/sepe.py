"""Registered unemployment by municipality and month (SEPE), one CSV per year from 2006.

Counts under 5 are published as '<5'. They are stored as missing, with total_lt5 = True
when the total itself is suppressed, so the site can print '<5' and never a guess.
"""
import datetime as dt

import pandas as pd

from config import DATA, SEPE_FIRST_YEAR, URLS
from fetch import download

DIR = DATA / "sepe"
COLS = ["month", "month_name", "ccaa_code", "ccaa", "prov_code", "prov", "code", "name", "total",
        "m_u25", "m_25_44", "m_45", "w_u25", "w_25_44", "w_45",
        "agriculture", "industry", "construction", "services", "no_prior_job"]
NUM = COLS[8:]


def parse_year(year: int, max_age_days: float) -> pd.DataFrame | None:
    path = download(URLS["sepe"].format(year=year), f"sepe_{year}.csv", max_age_days=max_age_days, optional=True)
    if path is None:
        return None
    df = pd.read_csv(path, sep=";", dtype=str, encoding="latin1", skiprows=2, names=COLS, usecols=range(len(COLS)))
    df = df[df["month"].str.fullmatch(r"\s*\d{6}\s*", na=False)].copy()
    df["month"] = df["month"].str.strip().astype(int)
    df["code"] = df["code"].str.strip().str.zfill(5)
    df["total_lt5"] = df["total"].str.strip().eq("<5")
    for c in NUM:
        df[c] = pd.to_numeric(df[c].str.strip(), errors="coerce").astype("Int32")
    df["men"] = (df["m_u25"] + df["m_25_44"] + df["m_45"]).astype("Int32")
    df["women"] = (df["w_u25"] + df["w_25_44"] + df["w_45"]).astype("Int32")
    df["under25"] = (df["m_u25"] + df["w_u25"]).astype("Int32")
    keep = ["code", "month", "total", "total_lt5", "men", "women", "under25",
            "agriculture", "industry", "construction", "services", "no_prior_job"]
    return df[keep].sort_values(["month", "code"])


def parse(full: bool = False) -> None:
    """Add missing years; always refresh the current year (and the previous one in January)."""
    DIR.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    fresh = {today.year, today.year - 1} if today.month == 1 else {today.year}
    for year in range(SEPE_FIRST_YEAR, today.year + 1):
        out = DIR / f"{year}.parquet"
        if out.exists() and year not in fresh and not full:
            continue
        df = parse_year(year, max_age_days=0.5 if year in fresh else 3650)
        if df is None or df.empty:
            continue
        df.to_parquet(out, index=False)
        print(f"  [sepe] {year}: {df.month.nunique()} months, {df.code.nunique():,} municipalities")


def load() -> pd.DataFrame:
    return pd.concat([pd.read_parquet(p) for p in sorted(DIR.glob("*.parquet"))], ignore_index=True)
