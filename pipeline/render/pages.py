"""Static report pages: one per municipality, one index per province, sitemap and robots."""
import datetime as dt

import numpy as np

from config import BASE_URL, DIST, MONTHS_SHORT, SITE_NAME, SOURCES, TAGLINE
from render import charts, narrative
from render.fmt import esc, eur, missing, month_label, num, ordinal, pct
from sources import geo

CREDIT = ('<p class="credit">A <a href="https://databites.tech/">databites.tech</a> project, made with ❤️ by '
          '<a href="https://www.linkedin.com/in/iamjosepferrer/">Josep Ferrer</a></p>')


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wdth,wght@12..96,75..100,400..800'
         '&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">')


DIST_COLS = {"pop": True, "density": True, "pop_chg10": False, "net_pc": False, "paro_per100": False, "season_amp": False}


def drow(label, value, col, r, ctx) -> str:
    """One indicator against every municipality: value, distribution with this one marked, percentile."""
    p = ctx["pct"][col][r.name]
    h = ctx["dists"][col]
    ptxt = "" if missing(p) else f"P{min(99, int(round(p))):d}"
    return (f'<div class="drow"><span class="dl">{label}</span><span class="dv">{value}</span>'
            f'{charts.dist(h, None if missing(r[col]) else float(r[col]))}<span class="dp">{ptxt}</span></div>')


def shell(title, description, path, body) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="canonical" href="{BASE_URL}{path}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="article">
{FONTS}
<link rel="stylesheet" href="/css/tokens.css">
<link rel="stylesheet" href="/css/report.css">
<script>document.documentElement.dataset.theme=localStorage.getItem("theme")||(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark")</script>
</head>
<body>
<header class="top"><a class="brand" href="/">Muni<i>scopio</i></a><span class="tag">{TAGLINE}</span>{CREDIT}</header>
<main>
{body}
</main>
</body>
</html>
"""


def source(key, period, today) -> str:
    return f'<p class="src">Fuente: {SOURCES[key]}. Periodo: {period}. Datos descargados el {today}.</p>'


def kpi(label, value, note="") -> str:
    note = f'<span class="kpi-note">{note}</span>' if note else ""
    return f'<div class="kpi"><span class="kpi-label">{label}</span><span class="kpi-value">{value}</span>{note}</div>'


def trend(v) -> str:
    if missing(v):
        return ""
    cls = "trend-up" if v > 0 else "trend-dn" if v < 0 else ""
    return f'<span class="{cls}">{pct(v)}</span>'


def paro_text(r) -> str:
    return "&lt;5" if r["paro_lt5"] else num(r["paro"])


def municipality(M, i, peers, rings, today, ctx) -> str:
    m = M.m
    r = m.iloc[i]
    year, month = int(M.years[-1]), int(M.months[-1])
    inc_year = int(M.inc_years[-1])
    prov, spain = M.prov[r["prov"]], M.spain
    pidx = peers[i]
    peer_median = float(np.nanmedian(m["net_pc"].to_numpy()[pidx])) if np.isfinite(m["net_pc"].to_numpy()[pidx]).any() else np.nan

    tags = narrative.traits(r, year, ctx["pct"]["net_pc"][i])
    tags = "".join(f'<span class="tag-t">{esc(t)}</span>' for t in tags)
    head = f"""<nav class="crumbs"><a href="/">{SITE_NAME}</a> / <a href="/{r['prov_slug']}/">{esc(r['prov_name'])}</a></nav>
<header class="ficha lockup"><div><p class="kicker">Ficha municipal</p><h1>{esc(r['name'])}</h1></div>{charts.outline(rings)}</header>
<p class="meta"><span>Provincia de {esc(r['prov_name'])}</span><span>INE <code>{r['code']}</code></span><span>{num(r['area_km2'], 1)} km²</span></p>
{f'<div class="tags">{tags}</div>' if tags else ''}
<p class="lead">{narrative.summary(r, year)}</p>
<div class="kpis">
{kpi('Población', num(r['pop']), f'1 de enero de {year}')}
{kpi('En diez años', trend(r['pop_chg10']) or 'sin dato', f'{year - 10} a {year}')}
{kpi('Renta neta por persona', eur(r['net_pc']), str(inc_year))}
{kpi('Paro registrado', paro_text(r), month_label(month))}
</div>"""

    # trajectory: index 100 at the first year with data
    f = int(np.argmax(np.isfinite(M.pop[:, i])))
    base = M.pop[f, i]
    idx = lambda a: np.where(np.arange(len(a)) >= f, a / a[f] * 100, np.nan)
    ys = [{"y": idx(spain["pop"]), "cls": "ctx2", "label": "España"},
          {"y": idx(prov["pop"]), "cls": "ctx", "label": "Provincia"},
          {"y": M.pop[:, i] / base * 100, "cls": "me", "label": r["name"]}]
    last = len(M.years) - 1
    xl = {k: int(y) for k, y in enumerate(M.years) if k in (f, last) or (y % 10 == 0 and k - f > 4 and last - k > 4)}
    sec_pop = f"""<section><h2>Trayectoria</h2>
<p>{narrative.trajectory(r, year)}</p>
{charts.line(ys, xl, f'Población, índice {int(M.years[f])} = 100')}
{source('padron', f'{int(M.years[f])} a {year}', today)}</section>"""

    # monthly pulse
    paro = M.paro[:, i]
    sec_paro = ""
    if np.isfinite(paro).sum() >= 24:
        nm = len(M.months)
        xl = {k: int(mm // 100) for k, mm in enumerate(M.months)
              if mm % 100 == 1 and (mm // 100) % 5 == 0 and 30 < k < nm - 30}
        xl[0], xl[len(M.months) - 1] = int(M.months[0] // 100), MONTHS_SHORT[month % 100 - 1] + " " + str(month // 100)
        chart = charts.line([{"y": paro, "cls": "me", "label": r["name"], "gaps": True}], xl,
                            "Personas en paro registrado, cada mes", zero=True)
        seas = narrative.season(r, M.season_years)
        seas_chart = ""
        if seas and not missing(r["season_amp"]):
            seas_chart = charts.bars(M.season[:, i], MONTHS_SHORT, "Paro de cada mes, media anual = 100",
                                     highlight=(int(r["season_peak"]) - 1, int(r["season_low"]) - 1))
        note = ""
        if (M.paro_lt5[:, i]).any():
            note = '<p class="note">Los meses con menos de 5 personas no tienen cifra publicada y aparecen como huecos.</p>'
        sec_paro = f"""<section><h2>Pulso mensual</h2>
<p>{narrative.pulse(r, month)}</p>
{chart}{note}
{f'<h3>Cómo cambia a lo largo del año</h3><p>{seas}</p>{seas_chart}' if seas else ''}
{source('sepe', f'{month_label(int(M.months[0]))} a {month_label(month)}', today)}</section>"""
    else:
        sec_paro = f"""<section><h2>Pulso mensual</h2><p>{narrative.pulse(r, month)}</p>
<p class="note">Con tan pocas personas en paro no hay serie mensual que mostrar.</p>
{source('sepe', month_label(month), today)}</section>"""

    # income
    inc = M.inc["net_pc"][:, i]
    sec_inc = f"<section><h2>Renta</h2><p>{narrative.income(r, inc_year, peer_median)}</p>"
    if np.isfinite(inc).sum() >= 2:
        peer_line = np.nanmedian(M.inc["net_pc"][:, pidx], axis=1)
        xl = {k: int(y) for k, y in enumerate(M.inc_years) if k % 3 == 0 or k == len(M.inc_years) - 1}
        sec_inc += charts.line([{"y": peer_line, "cls": "ctx", "label": "Similares"},
                                {"y": inc, "cls": "me", "label": r["name"]}], xl,
                               "Euros por persona y año")
        sec_inc += '<p class="note">Renta neta media, sin descontar la inflación. «Similares» es la mediana de sus diez municipios similares.</p>'
    sec_inc += source("renta", f"{int(M.inc_years[0])} a {inc_year}", today) + "</section>"

    # peers
    rows = [("me", r)] + [("", m.iloc[j]) for j in pidx]
    body = "".join(
        f'<tr class="{cls}"><td>{esc(p["name"]) if cls else f"""<a href="{p["path"]}">{esc(p["name"])}</a>"""}'
        f'<span class="sub">{esc(p["prov_name"])}</span></td><td>{num(p["pop"])}</td><td>{pct(p["pop_chg10"])}</td>'
        f'<td>{eur(p["net_pc"])}</td><td>{num(p["paro_per100"], 1)}</td></tr>' for cls, p in rows)
    sec_peers = f"""<section><h2>Municipios similares</h2>
<p>Los diez municipios de España que más se le parecen por tamaño, densidad, evolución de la población, renta y paro.</p>
<div class="scroll"><table><thead><tr><th>Municipio</th><th>Población</th><th>En diez años</th><th>Renta neta por persona</th><th>Paro por 100 hab.</th></tr></thead>
<tbody>{body}</tbody></table></div></section>"""

    def rk(label, col):
        return (f'<tr><td>{label}</td><td>{ordinal(r[col + "_rkp"], r[col + "_np"])}</td>'
                f'<td>{ordinal(r[col + "_rk"], r[col + "_n"])}</td></tr>')
    sec_rank = f"""<section><h2>Posición</h2>
<p>Cada barra es un grupo de municipios de España; la verde es la de {esc(r['name'])}. P indica el percentil: P78 significa que el 78 % de los municipios tiene un valor más bajo.</p>
<div class="drows">
{drow('Habitantes', num(r['pop']), 'pop', r, ctx)}
{drow('Habitantes por km²', num(r['density'], 1), 'density', r, ctx)}
{drow('Variación en diez años', pct(r['pop_chg10']), 'pop_chg10', r, ctx)}
{drow('Renta neta por persona', eur(r['net_pc']), 'net_pc', r, ctx)}
{drow('Paro por 100 habitantes', num(r['paro_per100'], 1), 'paro_per100', r, ctx)}
{drow('Estacionalidad del paro', num(r['season_amp']), 'season_amp', r, ctx)}
</div>
<div class="scroll"><table><thead><tr><th>Puesto, 1 = valor más alto</th><th>En la provincia</th><th>En España</th></tr></thead><tbody>
{rk('Población', 'pop')}{rk('Crecimiento en diez años', 'pop_chg10')}{rk('Renta neta por persona', 'net_pc')}{rk('Paro por 100 habitantes', 'paro_per100')}
</tbody></table></div></section>"""

    foot = f"""<section class="method"><h2>Fuentes y método</h2>
<p>Todas las cifras proceden de fuentes oficiales y se actualizan de forma automática. Los valores que la fuente no publica
aparecen como «sin dato» o «&lt;5» y nunca se estiman. <a href="/metodologia/">Cómo se calcula cada indicador</a>.</p>
<p><a href="/#m={r['code']}">Ver {esc(r['name'])} en el mapa</a></p></section>"""

    title = f"{r['name']} ({r['prov_name']}): población, renta y paro | {SITE_NAME}"
    desc = f"{narrative.summary(r, year)} {narrative.pulse(r, month)}"
    return shell(title, desc, r["path"], head + sec_pop + sec_paro + sec_inc + sec_peers + sec_rank + foot)


def province(M, code) -> str:
    m = M.m[M.m.prov == code].sort_values("pop", ascending=False)
    name, slug = m.prov_name.iloc[0], m.prov_slug.iloc[0]
    rows = "".join(f'<tr><td><a href="{p.path}">{esc(p.name)}</a></td><td>{num(p.pop)}</td><td>{pct(p.pop_chg10)}</td>'
                   f'<td>{eur(p.net_pc)}</td></tr>' for p in m.itertuples())
    body = f"""<nav class="crumbs"><a href="/">{SITE_NAME}</a></nav>
<h1>Provincia de {esc(name)}</h1>
<p class="lead">{num(len(m))} municipios y {num(m['pop'].sum())} habitantes a 1 de enero de {int(M.years[-1])}.</p>
<div class="scroll"><table><thead><tr><th>Municipio</th><th>Población</th><th>En diez años</th><th>Renta neta por persona</th></tr></thead>
<tbody>{rows}</tbody></table></div>"""
    return shell(f"Municipios de la provincia de {name} | {SITE_NAME}",
                 f"Los {len(m)} municipios de la provincia de {name}: población, evolución y renta.", f"/{slug}/", body)


def write(M, peers, only=None) -> int:
    today = dt.date.today().strftime("%d/%m/%Y")
    rings = geo.load_rings()
    from render.mapdata import _hist
    m = M.m
    ctx = {"dists": {c: _hist(m[c], lg) for c, lg in DIST_COLS.items()},
           "pct": {c: (m[c].rank(pct=True) * 100).to_numpy() for c in DIST_COLS}}
    count = 0
    for i, r in enumerate(M.m.itertuples()):
        if only and r.code not in only:
            continue
        out = DIST / r.path.strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(municipality(M, i, peers, rings.get(r.code, []), today, ctx), encoding="utf-8")
        count += 1
    for code in sorted(M.m.prov.unique()):
        slug = M.m.loc[M.m.prov == code, "prov_slug"].iloc[0]
        (DIST / slug).mkdir(parents=True, exist_ok=True)
        (DIST / slug / "index.html").write_text(province(M, code), encoding="utf-8")
    urls = ["/", "/metodologia/"] + sorted("/" + s + "/" for s in M.m.prov_slug.unique()) + M.m.path.tolist()
    lastmod = dt.date.today().isoformat()
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{BASE_URL}{u}</loc><lastmod>{lastmod}</lastmod></url>\n" for u in urls) + "</urlset>\n",
        encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    print(f"  [pages] {count:,} municipal pages, {M.m.prov.nunique()} province pages")
    return count
