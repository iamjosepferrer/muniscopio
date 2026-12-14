"""Cached downloads. A file is fetched again only when it is older than max_age_days."""
import time
from pathlib import Path

import requests

from config import CACHE

HEADERS = {"User-Agent": "muniscopio-pipeline (+https://databites.tech)"}


def download(url: str, name: str, max_age_days: float = 25, optional: bool = False) -> Path | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / name
    if path.exists() and (time.time() - path.stat().st_mtime) < max_age_days * 86400:
        print(f"  [cache] {name}")
        return path
    print(f"  [download] {name} ...", end=" ", flush=True)
    with requests.get(url, headers=HEADERS, timeout=900, stream=True) as r:
        if optional and r.status_code == 404:
            print("not published yet")
            return None
        r.raise_for_status()
        if optional and "text/html" in r.headers.get("content-type", ""):
            print("not published yet")
            return None
        tmp = path.with_suffix(path.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.replace(path)
    print(f"{path.stat().st_size / 1e6:.1f} MB")
    return path
