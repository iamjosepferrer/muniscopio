"""Muniscopio pipeline.

  python run.py              refresh sources, rebuild the whole site into ../dist
  python run.py --no-fetch   rebuild from the parquet store only
  python run.py --only sepe  refresh one source (geo, padron, renta, sepe), then rebuild
  python run.py --sample     write a handful of municipal pages (quick preview)
"""
import argparse
import shutil

import checks
import model
from config import DATA, DIST, SITE
from render import mapdata, pages, peers
from sources import geo, padron, renta, sepe

SAMPLE = {"28079", "08019", "43123", "07040", "44001", "15030", "35016"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--only", choices=["geo", "padron", "renta", "sepe"])
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()

    DATA.mkdir(exist_ok=True)
    if not args.no_fetch:
        print("Sources")
        steps = {"geo": lambda: (geo.fetch(), geo.parse()), "padron": padron.parse, "renta": renta.parse, "sepe": sepe.parse}
        for name, step in steps.items():
            if args.only in (None, name):
                step()

    print("Build")
    M = model.build()
    P = peers.compute(M.m)
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(SITE, DIST)
    mapdata.write(M)
    pages.write(M, P, only=SAMPLE if args.sample else None)
    checks.run(M)


if __name__ == "__main__":
    main()
