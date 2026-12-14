# Muniscopio

España en movimiento: how every Spanish municipality behaves over time.

A map with one variable at a time and a year slider, plus one static report page per municipality (population trajectory, monthly unemployment pulse and its seasonality, income, ten most similar municipalities, rankings).

## Layout

```
pipeline/   Python: sources -> parquet store -> model -> static site
  sources/  one module per source (geo, padron, renta, sepe)
  render/   pages, charts, sentences, peers, map data
  model.py  joins the store and derives every indicator
  checks.py fails the build on Cloudflare limits or implausible data
data/       parquet store (written by the pipeline, committed by the scheduled run)
site/       hand-written static files (map page, styles, method page)
dist/       build output, never committed
```

## Run

```bash
cd pipeline
pip install -r requirements.txt
python run.py              # refresh sources and build everything into ../dist
python run.py --no-fetch   # rebuild from the parquet store
python run.py --sample     # a handful of pages for a quick preview
cd ../dist && python -m http.server 8000
```

The first run downloads about 600 MB (the INE income table is 390 MB) and takes a few minutes. Later runs only fetch what changed.

## Sources

| Data | Source | Frequency |
|---|---|---|
| Population since 1996 | INE, Padrón municipal, table 29005 | yearly |
| Household income since 2015 | INE, Atlas de Distribución de Renta de los Hogares, table 30824 | yearly |
| Registered unemployment since 2006 | SEPE, paro registrado por municipios | monthly |
| Boundaries | IGN via es-atlas 0.6.0 | on new editions |

## Deploy

Cloudflare Workers with static assets, free plan: at most 20,000 files and 25 MiB per file. The build writes about 8,200 files and `checks.py` stops it at 19,000.

`.github/workflows/update.yml` runs on the 6th of each month and on demand: it refreshes the sources, builds, deploys with wrangler and commits the updated parquet store. It needs two repository secrets, `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

Manual deploy: `python pipeline/run.py && npx wrangler deploy` from the repo root.

Set `BASE_URL` in `pipeline/config.py` to the final domain before the first deploy (canonical links and sitemap use it).
