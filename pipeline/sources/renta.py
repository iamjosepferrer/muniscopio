"""Household income by municipality (INE ADRH). The table also carries districts and tracts; only municipal rows are kept."""
import pandas as pd

from config import DATA, URLS
from fetch import download

OUT = DATA / "renta.parquet"
INDICATORS = {
    "Renta neta media por persona": "net_pc",
    "Renta neta media por hogar": "net_hh",
    "Mediana de la renta por unidad de consumo": "median_cu",
}


def fetch():
    return download(URLS["renta"], "renta_30824.csv", max_age_days=60)


def parse() -> pd.DataFrame:
    parts = []
    for chunk in pd.read_csv(fetch(), sep=";", dtype=str, encoding="utf-8-sig", chunksize=500_000):
        chunk.columns = ["mun", "dis", "sec", "ind", "year", "value"]
        parts.append(chunk[chunk["dis"].isna() & chunk["sec"].isna() & chunk["ind"].isin(INDICATORS)])
    df = pd.concat(parts)
    df["code"] = df["mun"].str[:5]
    df["year"] = df["year"].astype(int)
    df["ind"] = df["ind"].map(INDICATORS)
    df["value"] = pd.to_numeric(df["value"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                                errors="coerce")
    wide = (df.pivot_table(index=["code", "year"], columns="ind", values="value", aggfunc="first")
              .reset_index().sort_values(["code", "year"]))
    wide.columns.name = None
    wide.to_parquet(OUT, index=False)
    print(f"  [renta] {wide.code.nunique():,} municipalities, {wide.year.min()} to {wide.year.max()}")
    return wide
