"""Paths, source URLs and site constants for Muniscopio."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
DATA = ROOT / "data"
SITE = ROOT / "site"
DIST = ROOT / "dist"

SITE_NAME = "Muniscopio"
TAGLINE = "España en movimiento"
BASE_URL = "https://muniscopio.databites.tech"

# Cloudflare Workers Free: 20,000 files per deployment, 25 MiB per file.
MAX_FILES = 19_000
MAX_FILE_BYTES = 25 * 1024 * 1024

URLS = {
    "geo": "https://cdn.jsdelivr.net/npm/es-atlas@0.6.0/es/municipalities.json",
    "padron": "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/29005.csv",
    "renta": "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/30824.csv",
    "sepe": "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Paro_por_municipios_{year}_csv.csv",
}
SEPE_FIRST_YEAR = 2006

SOURCES = {
    "padron": "INE, Cifras oficiales de población de los municipios españoles (revisión del Padrón municipal a 1 de enero)",
    "renta": "INE, Atlas de Distribución de Renta de los Hogares",
    "sepe": "SEPE, paro registrado por municipios",
    "geo": "Instituto Geográfico Nacional, límites municipales (vía es-atlas)",
}

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
MONTHS_SHORT = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
