// Muniscopio map. View state lives in the URL hash: v (variable), y (year), z, c (centre), m (municipality), f (pattern), lang, th (theme).
(async function () {
  const SCALES = {
    ochre: ['#f3e3c3', '#e0b36a', '#c17f2a', '#8a4b12'],
    blue: ['#dbe6f0', '#a3c0dc', '#5f8fc0', '#2c5b93'],
    plum: ['#f0dbe4', '#d9a3bd', '#b5628c', '#7c2f5c'],
    tide: ['#d9ece8', '#9fd0c6', '#4fa597', '#1f6f66'],
    diverging: ['#b5651d', '#e3b778', '#d9d6cc', '#9db7d6', '#2f5f9e'],
  };
  const ICONS = {
    'Población': '<path d="M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6M16 4.3a3.5 3.5 0 010 6.4M18 14.4c2.1.8 3.5 2.7 3.5 5.6"/>',
    'Empleo': '<rect x="3" y="7.5" width="18" height="12" rx="1"/><path d="M8.5 7.5V5a1 1 0 011-1h5a1 1 0 011 1v2.5M3 13h18"/>',
    'Renta': '<rect x="3" y="6" width="18" height="13" rx="1"/><path d="M3 10h18M16 14.5h2"/>',
    'Patrones': '<path d="M2.5 13h4l2.5-7 4 13 2.5-6h6"/>',
  };
  const T = {
    es: { tag: 'España en movimiento', desc: 'Cómo se comporta cada municipio de España, año a año y mes a mes.', search: 'Busca tu municipio', year: 'Año',
      featured: 'Más altos y más bajos, municipios de más de 1.000 habitantes', nodata: 'sin dato', reset: 'Quitar filtro', report: 'Ver el informe completo',
      to: ' a ', muni: 'Municipio', code: 'Código INE', pos: 'Frente a todos los municipios de España. La marca central es la mediana.', more: 'más que el',
      figures: 'Cifras clave', median: 'Mediana de España', over: 'En el tiempo', cats: { 'Patrones': 'Patrones' },
      ficha: 'Ficha municipal', prov: 'Provincia de', portrait: 'Retrato', portraitSub: 'frente a los municipios de España', copy: 'Copiar enlace', copied: 'Copiado',
      kpi: { pop: 'Habitantes', chg10: 'En diez años', net_pc: 'Renta neta por persona', paro: 'Paro registrado' },
      tr: { peak: 'Máximo histórico de población', gain: n => `Gana población desde hace ${n} años`, lose: n => `Pierde población desde hace ${n} años`, boom: 'Crecimiento fuerte en diez años', drain: 'Despoblación intensa', seasonHi: 'Paro muy estacional', season: 'Paro estacional', rich: 'Renta en el 10 % más alto', poor: 'Renta en el 10 % más bajo', city: 'Gran ciudad', tiny: 'Menos de 500 habitantes' },
      rows: { pop: 'Habitantes', chg10: 'Variación en diez años', net_pc: 'Renta neta por persona', paro100: 'Paro por 100 habitantes', season: 'Estacionalidad del paro', density: 'Habitantes por km²' },
      find: { pop: ['tiene más habitantes que', 'tiene menos habitantes que'], chg10: ['ha crecido más en diez años que', 'ha perdido más población en diez años que'],
        net_pc: ['tiene más renta por persona que', 'tiene menos renta por persona que'], paro100: ['tiene más paro por habitante que', 'tiene menos paro por habitante que'],
        season: ['tiene un paro más estacional que', 'tiene un paro más estable durante el año que'] }, of: 'de los municipios de España' },
    en: { tag: 'Spain on the move', desc: 'How every Spanish municipality behaves, year by year and month by month.', search: 'Find your municipality', year: 'Year',
      featured: 'Highest and lowest, municipalities above 1,000 residents', nodata: 'no data', reset: 'Clear filter', report: 'Open the full report',
      to: ' to ', muni: 'Municipality', code: 'INE code', pos: 'Against every municipality in Spain. The centre mark is the median.', more: 'above',
      figures: 'Key figures', median: 'Median of Spain', over: 'Over time', cats: { 'Población': 'People', 'Empleo': 'Work', 'Renta': 'Income', 'Patrones': 'Patterns' },
      ficha: 'Municipal profile', prov: 'Province of', portrait: 'Portrait', portraitSub: 'against every municipality in Spain', copy: 'Copy link', copied: 'Copied',
      kpi: { pop: 'Residents', chg10: 'Ten-year change', net_pc: 'Net income per person', paro: 'Registered unemployed' },
      tr: { peak: 'Highest population on record', gain: n => `Gaining people for ${n} years`, lose: n => `Losing people for ${n} years`, boom: 'Strong ten-year growth', drain: 'Steep population loss', seasonHi: 'Highly seasonal unemployment', season: 'Seasonal unemployment', rich: 'Income in the top 10%', poor: 'Income in the bottom 10%', city: 'Large city', tiny: 'Under 500 residents' },
      rows: { pop: 'Residents', chg10: 'Ten-year change', net_pc: 'Net income per person', paro100: 'Unemployed per 100 residents', season: 'Seasonality of unemployment', density: 'Residents per km²' },
      find: { pop: ['has more residents than', 'has fewer residents than'], chg10: ['has grown more in ten years than', 'has lost more people in ten years than'],
        net_pc: ['has a higher income per person than', 'has a lower income per person than'], paro100: ['has more unemployment per resident than', 'has less unemployment per resident than'],
        season: ['has more seasonal unemployment than', 'has steadier unemployment through the year than'] }, of: 'of municipalities in Spain' },
  };
  const PATTERNS = [
    { id: 'shrinking', v: 'pop_streak', test: x => x <= -10, es: 'Diez años o más perdiendo población', en: 'Ten or more years losing people' },
    { id: 'booming', v: 'pop_chg10', test: x => x >= 20, es: 'Crecen más de un 20 % en diez años', en: 'Grew more than 20% in ten years' },
    { id: 'seasonal', v: 'season_amp', test: x => x >= 40, es: 'Paro muy estacional', en: 'Highly seasonal unemployment' },
  ];

  const $ = id => document.getElementById(id);
  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const hash = new URLSearchParams(location.hash.slice(1));
  const theme = document.documentElement.dataset.theme;
  const state = { v: hash.get('v') || 'pop_chg10', y: +hash.get('y') || null, m: hash.get('m'), f: hash.get('f'), lang: hash.get('lang') === 'en' ? 'en' : 'es', cat: null };
  const [munis, vars, topo] = await Promise.all(['munis', 'vars', 'geo.topo'].map(f => fetch(`/data/${f}.json`).then(r => r.json())));
  const index = new Map(munis.codes.map((c, i) => [c, i]));
  const cache = {};
  const NO_DATA = css('--nodata'), FILL = theme === 'light' ? 0.88 : 0.8;
  let playing = null;
  let steps = [], offSteps = new Set(), values = [], map, selected = null;

  const L = () => T[state.lang];
  const varCfg = () => vars.find(v => v.id === state.v) || vars[0];
  const label = v => state.lang === 'en' ? v.label_en : v.label;
  const nf = (x, dec = 0) => x == null ? L().nodata : x.toLocaleString(state.lang === 'en' ? 'en-GB' : 'es-ES', { minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: 'always' });
  const unit = u => state.lang === 'en' ? ({ 'años': 'years', 'puntos': 'points' }[u] || u) : u;
  const fmt = (x, v) => x == null ? L().nodata : nf(x, v.dec) + (v.unit === '%' ? ' %' : v.unit ? ' ' + unit(v.unit) : '');
  const signed = (x, dec) => x == null ? L().nodata : (x > 0 ? '+' : '') + nf(x, dec) + ' %';
  const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const load = async id => cache[id] || (cache[id] = await fetch(`/data/v/${id}.json`).then(r => r.json()));

  function makeSteps(vals, v) {
    const xs = vals.filter(x => x != null).sort((a, b) => a - b);
    if (!xs.length) return [];
    const n = 5, color = chroma.scale(SCALES[v.scale]).mode('lab').domain([0, n - 1]);
    const q = p => xs[Math.min(xs.length - 1, Math.floor(p * xs.length))];
    let edges;
    if (v.mode === 'log') {
      const lo = Math.log(Math.max(q(0.02), 1e-9)), hi = Math.log(q(0.98));
      edges = Array.from({ length: n + 1 }, (_, i) => Math.exp(lo + (hi - lo) * i / n));
    } else if (v.mode === 'diverging') {
      const a = Math.max(Math.abs(q(0.05)), Math.abs(q(0.95))) || 1;
      edges = [-a, -a * 0.6, -a * 0.2, a * 0.2, a * 0.6, a];
    } else edges = Array.from({ length: n + 1 }, (_, i) => q(i / n));
    edges[0] = -Infinity; edges[n] = Infinity;
    return Array.from({ length: n }, (_, i) => ({ min: edges[i], max: edges[i + 1], color: color(i).hex(), i }));
  }
  const stepOf = x => steps.find(s => x >= s.min && x < s.max) || steps[steps.length - 1];

  function writeHash() {
    const c = map.getCenter(), p = new URLSearchParams();
    p.set('v', state.v); if (state.y) p.set('y', state.y);
    p.set('z', map.getZoom().toFixed(2)); p.set('c', `${c.lat.toFixed(4)},${c.lng.toFixed(4)}`);
    if (state.m) p.set('m', state.m); if (state.f) p.set('f', state.f);
    if (state.lang === 'en') p.set('lang', 'en'); if (theme === 'light') p.set('th', 'light');
    history.replaceState(null, '', '#' + p.toString());
  }

  async function paint() {
    const v = varCfg(), d = await load(v.id);
    if (!d.years.includes(state.y)) state.y = d.years[d.years.length - 1];
    values = d.values[d.years.indexOf(state.y)];
    steps = makeSteps(values, v);
    const pattern = PATTERNS.find(p => p.id === state.f && p.v === v.id);
    munis.codes.forEach((code, i) => {
      const x = values[i];
      let color = NO_DATA, opacity = FILL;
      if (x != null) {
        const s = stepOf(x); color = s.color;
        if (offSteps.has(s.i) || (pattern && !pattern.test(x))) opacity = 0.07;
      }
      map.setFeatureState({ source: 'munis', id: code }, { color, opacity });
    });
    if (!state.cat) state.cat = state.f ? 'Patrones' : v.cat;
    drawCats(); drawVars(); drawYear(d); drawLegend(v); drawFeatured(v); writeHash();
    if (state.m) drawDetail();
  }

  function drawCats() {
    const cats = [...new Set(vars.map(v => v.cat)), 'Patrones'];
    const active = state.open ? state.cat : (state.f ? 'Patrones' : varCfg().cat);
    $('cats').innerHTML = cats.map(c => `<button class="cat${c === active ? ' on' : ''}" data-c="${c}">${L().cats[c] || c}</button>`).join('');
  }
  function drawVars() {
    const v = varCfg(), p = PATTERNS.find(x => x.id === state.f);
    $('kicker').textContent = (L().cats[state.f ? 'Patrones' : v.cat] || v.cat) + (v.years.length > 1 || !state.f ? ', ' + state.y : '');
    $('title').textContent = p ? p[state.lang] : label(v);
    const list = $('var-list'), open = !!state.open;
    list.hidden = !open; $('title-btn').setAttribute('aria-expanded', open);
    if (!open) return;
    if (state.cat === 'Patrones') {
      list.innerHTML = PATTERNS.map((x, k) => `<button class="var-btn${x.id === state.f ? ' on' : ''}" data-f="${x.id}"><span class="n">${String(k + 1).padStart(2, '0')}</span><span>${x[state.lang]}</span><span class="var-years"></span></button>`).join('');
      return;
    }
    list.innerHTML = vars.filter(x => x.cat === state.cat).map((x, k) => {
      const yrs = x.years.length > 1 ? x.years[0] + L().to + x.years[x.years.length - 1] : x.years[0];
      return `<button class="var-btn${x.id === state.v && !state.f ? ' on' : ''}" data-v="${x.id}"><span class="n">${String(k + 1).padStart(2, '0')}</span><span>${label(x)}</span><span class="var-years">${yrs}</span></button>`;
    }).join('');
  }
  function drawYear(d) {
    const el = $('ruler'), ys = d.years;
    if (ys.length < 2) { el.innerHTML = `<p class="ruler-one">${state.lang === 'en' ? 'Single year of data' : 'Un solo año de datos'}: ${ys[0]}</p>`; return; }
    const n = ys.length - 1, step = n > 15 ? 5 : n > 6 ? 2 : 1, ai = ys.indexOf(state.y);
    el.innerHTML = `<button id="play" aria-label="Reproducir"><svg viewBox="0 0 14 14">${playing ? '<rect x="2" y="1" width="3.5" height="12"/><rect x="8.5" y="1" width="3.5" height="12"/>' : '<path d="M3 1.5l9.5 5.5L3 12.5z"/>'}</svg></button>
      <div class="track">${ys.map((y, k) => { const lab = k === 0 || k === n || (y % step === 0 && !(n > 15 && Math.abs(k - ai) === 1));
        return `<button class="yr${lab ? ' l' : ''}${k === 0 || k === n ? ' e' : ''}${y === state.y ? ' on' : ''}" data-y="${y}" style="left:${(k / n * 100).toFixed(2)}%"><i></i>${lab || y === state.y ? `<span>${y}</span>` : ''}</button>`; }).join('')}</div>`;
  }
  function drawLegend(v) {
    const r = s => s.min === -Infinity ? '< ' + nf(s.max, v.dec) : '≥ ' + nf(s.min, v.dec);
    $('legend').innerHTML = `<div class="legend-top"><span>${v.unit ? unit(v.unit) : (state.lang === 'en' ? 'value' : 'valor')}${v.years.length > 1 ? ', ' + state.y : ''}</span><span>${offSteps.size ? '' : (state.lang === 'en' ? 'click a group to filter' : 'pulsa un grupo para filtrar')}</span></div>
      <div class="legend-steps">${steps.map(s => `<button class="legend-step${offSteps.has(s.i) ? ' off' : ''}" data-s="${s.i}"><div class="legend-swatch" style="background:${s.color}"></div><div class="legend-range">${r(s)}</div></button>`).join('')}</div>
      ${offSteps.size ? `<button class="legend-reset">${L().reset}</button>` : ''}`;
  }
  function drawFeatured(v) {
    const rows = munis.codes.map((c, i) => ({ c, i, x: values[i] })).filter(r => r.x != null && munis.pop[r.i] >= 1000).sort((a, b) => b.x - a.x);
    const item = r => `<button class="featured-item" data-m="${r.c}"><span>${munis.names[r.i]}</span><span>${fmt(r.x, v)}</span></button>`;
    $('featured').innerHTML = rows.slice(0, 4).map(item).join('') + '<div class="featured-sep"></div>' + rows.slice(-4).map(item).join('');
  }



  function distSvg(d, val, w = 160, h = 26) {
    const n = d.c.length, mx = Math.max(...d.c) || 1, bw = w / n;
    let pos = null;
    if (val != null && (!d.log || val > 0)) pos = Math.min(1, Math.max(0, ((d.log ? Math.log10(val) : val) - d.lo) / ((d.hi - d.lo) || 1)));
    const hb = pos == null ? -1 : Math.min(n - 1, Math.floor(pos * n));
    let s = `<svg class="dist" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">`;
    d.c.forEach((c, k) => { const bh = Math.max(1, c / mx * (h - 4)); s += `<rect x="${(k * bw + .5).toFixed(1)}" y="${(h - bh).toFixed(1)}" width="${(bw - 1).toFixed(1)}" height="${bh.toFixed(1)}"${k === hb ? ' class="on"' : ''}/>`; });
    if (pos != null) s += `<line class="mk" x1="${(pos * w).toFixed(1)}" x2="${(pos * w).toFixed(1)}" y1="0" y2="${h}"/>`;
    return s + '</svg>';
  }
  function ticks(size, inset) {
    const c = size / 2; let s = '';
    for (let a = 0; a < 360; a += 10) {
      const r1 = c - inset, r2 = c - inset - (a % 90 === 0 ? 7 : 4), t = a * Math.PI / 180;
      s += `<line${a % 90 === 0 ? ' class="k"' : ''} x1="${(c + r1 * Math.sin(t)).toFixed(1)}" y1="${(c - r1 * Math.cos(t)).toFixed(1)}" x2="${(c + r2 * Math.sin(t)).toFixed(1)}" y2="${(c - r2 * Math.cos(t)).toFixed(1)}"/>`;
    }
    return s;
  }
  function traits(i) {
    const t = [], tr = L().tr, s = munis.streak[i], c = munis.chg10[i], se = munis.season[i], pi = munis.pct.net_pc[i], p = munis.pop[i];
    if (munis.peak[i]) t.push(tr.peak);
    if (s >= 3) t.push(tr.gain(s)); else if (s <= -3) t.push(tr.lose(-s));
    if (c != null && c >= 20) t.push(tr.boom); else if (c != null && c <= -15) t.push(tr.drain);
    if (se != null && se >= 40) t.push(tr.seasonHi); else if (se != null && se >= 20) t.push(tr.season);
    if (pi != null && pi >= 90) t.push(tr.rich); else if (pi != null && pi <= 10) t.push(tr.poor);
    if (p >= 100000) t.push(tr.city); else if (p < 500) t.push(tr.tiny);
    return t.slice(0, 4);
  }
  async function drawDetail() {
    const i = index.get(state.m), el = $('detail');
    if (i == null) { el.hidden = true; return; }
    const v = varCfg(), d = await load(v.id), series = d.values.map(row => row[i]);
    const raw = { pop: munis.pop[i], chg10: munis.chg10[i], net_pc: munis.net_pc[i], paro100: munis.paro100[i], season: munis.season[i], density: munis.density[i] };
    const shown = { pop: nf(raw.pop), chg10: signed(raw.chg10, 1), net_pc: raw.net_pc == null ? L().nodata : nf(raw.net_pc) + ' €',
      paro100: nf(raw.paro100, 1), season: nf(raw.season), density: nf(raw.density, 1) };
    const drow = k => { const p = munis.pct[k][i];
      return `<div class="drow"><span class="dl">${L().rows[k]}</span><span class="dv">${shown[k]}</span>${distSvg(munis.dist[k], raw[k], 120, 22)}<span class="dp">${p == null ? '' : 'P' + Math.min(99, p)}</span></div>`; };
    const pts = series.map((y, k) => [k, y]).filter(p => p[1] != null);
    let spark = '';
    if (pts.length > 1) {
      const ys = pts.map(p => p[1]), lo = Math.min(...ys), hi = Math.max(...ys), sp = hi - lo || 1;
      const path = pts.map((p, k) => `${k ? 'L' : 'M'}${(p[0] / (series.length - 1) * 296 + 2).toFixed(1)},${(64 - (p[1] - lo) / sp * 58).toFixed(1)}`).join(' ');
      spark = `<div class="d-h"><h3>${L().over}</h3><span>${label(v)}</span></div><svg class="spark" viewBox="0 0 300 70" preserveAspectRatio="none"><path d="${path}"/></svg>
        <div class="spark-years"><span>${d.years[pts[0][0]]}: ${fmt(pts[0][1], v)}</span><span>${d.years[pts[pts.length - 1][0]]}: ${fmt(pts[pts.length - 1][1], v)}</span></div>`;
    }
    const kpi = (k, val) => `<div class="d-kpi"><small>${L().kpi[k]}</small><b>${val}</b></div>`;
    const tags = traits(i), chg = raw.chg10, cls = chg > 0 ? 'trend-up' : chg < 0 ? 'trend-dn' : '';
    el.innerHTML = `<div class="d-bar"><span class="k">${L().ficha}</span><button id="copy">${L().copy}</button><button id="csv">CSV</button><button id="detail-close" aria-label="Cerrar">✕</button></div>
      <div class="d-head lockup"><h2>${munis.names[i]}</h2></div>
      <p class="d-meta"><span>${L().prov} ${munis.prov[i]}</span><span>INE <span class="mono">${state.m}</span></span></p>
      <div class="d-body">${tags.length ? `<div class="tags">${tags.map(t => `<span class="tag-t">${t}</span>`).join('')}</div>` : ''}
      <div class="d-kpis">${kpi('pop', nf(raw.pop))}${kpi('chg10', `<span class="${cls}">${signed(chg, 1)}</span>`)}${kpi('net_pc', shown.net_pc)}${kpi('paro', munis.paro_lt5[i] ? '&lt;5' : nf(munis.paro[i]))}</div>
      <div class="d-h"><h3>${L().portrait}</h3><span>${L().portraitSub}</span></div>
      ${['chg10', 'net_pc', 'paro100', 'season', 'density', 'pop'].map(drow).join('')}
      ${spark}<a class="cta" href="${munis.paths[i]}">${L().report}</a></div>`;
    el.hidden = false; map.resize(); placeLens();
    $('detail-close').onclick = () => { select(null); el.hidden = true; map.resize(); writeHash(); };
    $('copy').onclick = e => { navigator.clipboard && navigator.clipboard.writeText(location.href); e.target.textContent = L().copied; };
    $('csv').onclick = () => {
      const csv = 'codigo_ine,municipio,variable,anio,valor\n' + d.years.map((y, k) => `${state.m},"${munis.names[i]}",${v.id},${y},${series[k] ?? ''}`).join('\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = `${state.m}_${v.id}.csv`; a.click();
    };
  }

  // the selection on the map: a scope ring that follows the municipality
  function ticks(size, inset) {
    const c = size / 2; let s = '';
    for (let a = 0; a < 360; a += 10) {
      const r1 = c - inset, r2 = c - inset - (a % 90 === 0 ? 7 : 4), t = a * Math.PI / 180;
      s += `<line${a % 90 === 0 ? ' class="k"' : ''} x1="${(c + r1 * Math.sin(t)).toFixed(1)}" y1="${(c - r1 * Math.cos(t)).toFixed(1)}" x2="${(c + r2 * Math.sin(t)).toFixed(1)}" y2="${(c - r2 * Math.cos(t)).toFixed(1)}"/>`;
    }
    return s;
  }
  const lens = $('lens');
  lens.querySelector('svg').innerHTML = `<circle cx="60" cy="60" r="44"/>${ticks(120, 12)}`;
  function placeLens() {
    if (!state.m || !map) { lens.hidden = true; return; }
    const i = index.get(state.m), p = map.project([munis.lon[i], munis.lat[i]]);
    lens.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`; lens.hidden = false;
  }

  function select(code, fly) {
    if (selected) map.setFeatureState({ source: 'munis', id: selected }, { sel: false });
    selected = code; state.m = code;
    if (!code) { placeLens(); return; }
    map.setFeatureState({ source: 'munis', id: code }, { sel: true });
    const i = index.get(code);
    if (fly && i != null) map.flyTo({ center: [munis.lon[i], munis.lat[i]], zoom: Math.max(map.getZoom(), 9.5) });
    placeLens(); drawDetail(); writeHash();
  }

  function applyLang() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll('[data-t]').forEach(e => e.textContent = L()[e.dataset.t]);
    document.querySelectorAll('[data-ph]').forEach(e => e.placeholder = L()[e.dataset.ph]);
    $('lang').textContent = state.lang === 'es' ? 'EN' : 'ES';
  }

  // map: basemap under the data, place names above it
  const blank = { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': css('--bg') } }] };
  const styleUrl = `https://api.protomaps.com/styles/v4/${theme === 'light' ? 'white' : 'black'}/es.json?key=94c1fe33310f3dfe`;
  const style = await fetch(styleUrl).then(r => r.ok ? r.json() : blank).catch(() => blank);
  const centre = (hash.get('c') || '40.2,-3.6').split(',').map(Number);
  map = new maplibregl.Map({ container: 'map', style, center: [centre[1], centre[0]], zoom: +hash.get('z') || 5.3, minZoom: 4, maxZoom: 14, attributionControl: { compact: true } });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
  await new Promise(res => map.on('load', res));
  const firstLabel = (map.getStyle().layers.find(l => l.type === 'symbol') || {}).id;
  const geo = topojson.feature(topo, topo.objects.municipalities);
  geo.features = geo.features.filter(f => index.has(f.id));
  geo.features.forEach(f => f.properties.code = f.id);
  map.addSource('munis', { type: 'geojson', data: geo, promoteId: 'code' });
  map.addSource('provs', { type: 'geojson', data: topojson.mesh(topo, topo.objects.provinces) });
  map.addLayer({ id: 'munis-fill', type: 'fill', source: 'munis', paint: {
    'fill-color': ['coalesce', ['feature-state', 'color'], NO_DATA], 'fill-opacity': ['coalesce', ['feature-state', 'opacity'], FILL], 'fill-outline-color': 'rgba(0,0,0,0)' } }, firstLabel);
  map.addLayer({ id: 'provs-line', type: 'line', source: 'provs', paint: { 'line-color': css('--bg'), 'line-opacity': 0.55, 'line-width': 0.8 } }, firstLabel);
  map.addLayer({ id: 'munis-sel', type: 'line', source: 'munis', paint: {
    'line-color': css('--ink'), 'line-width': ['case', ['boolean', ['feature-state', 'sel'], false], 2.5, 0] } });

  const tip = $('tooltip');
  map.on('mousemove', 'munis-fill', e => {
    const i = index.get(e.features[0].id), v = varCfg();
    map.getCanvas().style.cursor = 'pointer';
    tip.innerHTML = `<div class="tooltip-name">${munis.names[i]}</div><div class="tooltip-value">${fmt(values[i], v)}</div><div class="tooltip-label">${label(v)}${v.years.length > 1 ? ', ' + state.y : ''}</div>`;
    tip.style.display = 'block'; tip.style.left = e.point.x + 14 + 'px'; tip.style.top = e.point.y + 14 + 'px';
  });
  map.on('mouseleave', 'munis-fill', () => { tip.style.display = 'none'; map.getCanvas().style.cursor = ''; });
  map.on('click', 'munis-fill', e => select(e.features[0].id));
  map.on('move', placeLens);
  map.on('moveend', writeHash);

  // controls
  $('cats').onclick = e => { const b = e.target.closest('[data-c]'); if (!b) return;
    state.open = !(state.open && state.cat === b.dataset.c); state.cat = b.dataset.c; drawCats(); drawVars(); };
  $('title-btn').onclick = () => { state.open = !state.open; state.cat = state.f ? 'Patrones' : varCfg().cat; drawCats(); drawVars(); };
  $('var-list').onclick = e => {
    const b = e.target.closest('[data-v],[data-f]'); if (!b) return;
    offSteps.clear(); state.open = false;
    if (b.dataset.v) { state.v = b.dataset.v; state.f = null; }
    else { const p = PATTERNS.find(x => x.id === b.dataset.f); if (state.f === p.id) state.f = null; else { state.f = p.id; state.v = p.v; state.y = null; } }
    paint();
  };
  $('ruler').onclick = e => {
    const y = e.target.closest('[data-y]');
    if (y) { stop(); state.y = +y.dataset.y; paint(); return; }
    if (e.target.closest('#play')) {
      if (playing) { stop(); drawYear(cache[varCfg().id]); return; }
      const ys = cache[varCfg().id].years;
      if (state.y === ys[ys.length - 1]) state.y = ys[0];
      playing = setInterval(() => { const k = ys.indexOf(state.y); if (k >= ys.length - 1) { stop(); paint(); return; } state.y = ys[k + 1]; paint(); }, 700);
      paint();
    }
  };
  function stop() { if (playing) { clearInterval(playing); playing = null; } }
  $('legend').onclick = e => { const s = e.target.closest('[data-s]');
    if (s) { const i = +s.dataset.s; offSteps.has(i) ? offSteps.delete(i) : offSteps.add(i); paint(); }
    else if (e.target.closest('.legend-reset')) { offSteps.clear(); paint(); } };
  $('featured').onclick = e => { const b = e.target.closest('[data-m]'); if (b) select(b.dataset.m, true); };
  $('lang').onclick = () => { state.lang = state.lang === 'es' ? 'en' : 'es'; applyLang(); paint(); };
  $('theme').onclick = () => { const next = theme === 'light' ? 'dark' : 'light'; try { localStorage.setItem('theme', next); } catch (e) {}
    const p = new URLSearchParams(location.hash.slice(1)); next === 'light' ? p.set('th', 'light') : p.delete('th'); location.hash = p.toString(); location.reload(); };
  const names = munis.names.map(norm);
  $('search').oninput = e => {
    const q = norm(e.target.value.trim()), box = $('results');
    if (q.length < 2) { box.style.display = 'none'; return; }
    const hits = []; names.forEach((n, i) => { if (n.includes(q)) hits.push(i); });
    hits.sort((a, b) => (names[b].startsWith(q) - names[a].startsWith(q)) || munis.pop[b] - munis.pop[a]);
    box.innerHTML = hits.slice(0, 8).map(i => `<button data-m="${munis.codes[i]}"><span>${munis.names[i]}</span><small>${munis.prov[i]}</small></button>`).join('');
    box.style.display = hits.length ? 'block' : 'none';
  };
  $('results').onclick = e => { const b = e.target.closest('[data-m]'); if (b) { select(b.dataset.m, true); $('results').style.display = 'none'; $('search').value = ''; } };

  document.addEventListener('keydown', e => { if (e.key === '/' && document.activeElement !== $('search')) { e.preventDefault(); $('search').focus(); } });
  applyLang();
  await paint();
  if (state.m) select(state.m, !hash.get('c'));
})();
