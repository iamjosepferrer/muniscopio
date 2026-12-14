"""Population by municipality and sex, 1 January of each year, from 1996."""
import pandas as pd

from config import DATA, URLS
from fetch import download

OUT = DATA / "padron.parquet"


def tidy_name(raw: str) -> str:
    """'Coruña, A' -> 'A Coruña'; 'Alacant/Alicante' stays as published."""
    parts = []
    for part in raw.split("/"):
        part = part.strip()
        if ", " in part:
            head, article = part.rsplit(", ", 1)
            joiner = "" if article.endswith("'") else " "
            part = f"{article}{joiner}{head}"
        parts.append(part)
    return "/".join(parts)


def fetch():
    return download(URLS["padron"], "padron_29005.csv")


def parse() -> pd.DataFrame:
    df = pd.read_csv(fetch(), sep=";", dtype=str, encoding="utf-8-sig")
    df.columns = ["mun", "sex", "year", "value"]
    df["code"] = df["mun"].str[:5]
    df["name"] = df["mun"].str[6:].map(tidy_name)
    df["year"] = df["year"].astype(int)
    df["value"] = pd.to_numeric(df["value"].str.replace(".", "", regex=False), errors="coerce")
    wide = (df.pivot_table(index=["code", "name", "year"], columns="sex", values="value", aggfunc="first")
              .rename(columns={"Total": "total", "Hombres": "men", "Mujeres": "women"})
              .reset_index().dropna(subset=["total"]))
    for c in ("total", "men", "women"):
        wide[c] = wide[c].astype("Int32")
    wide = wide[["code", "name", "year", "total", "men", "women"]].sort_values(["code", "year"])
    wide.to_parquet(OUT, index=False)
    print(f"  [padron] {wide.code.nunique():,} municipalities, {wide.year.min()} to {wide.year.max()}")
    return wide
