"""Inline SVG charts for the report pages. Colours come from CSS classes, never from attributes."""
import numpy as np

from render.fmt import esc, num

W = 720


def _scale(lo, hi, a, b):
    span = (hi - lo) or 1
    return lambda v: a + (v - lo) / span * (b - a)


def _nice(lo, hi, n=4):
    span = (hi - lo) or abs(hi) or 1
    step = 10 ** np.floor(np.log10(span / n))
    for k in (1, 2, 2.5, 5, 10):
        if span / (step * k) <= n:
            step *= k
            break
    start = np.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + step * 0.5:
        ticks.append(float(v))
        v += step
    return ticks


def line(series, xlabels, unit, height=250, zero=False, fmt=num):
    """series: list of dicts {y: array, cls: css class, label: str}. x is the index of xlabels (dict idx -> text)."""
    ys = np.concatenate([np.asarray(s["y"], dtype=float) for s in series])
    ys = ys[np.isfinite(ys)]
    if ys.size == 0:
        return ""
    lo, hi = (min(0, ys.min()) if zero else ys.min()), ys.max()
    ticks = _nice(lo, hi)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    n = len(series[0]["y"])
    left, right, top, bottom = 8, 130, 40, 28
    sx = _scale(0, n - 1, left, W - right)
    sy = _scale(lo, hi, height - bottom, top)
    out = [f'<svg class="chart" viewBox="0 0 {W} {height}" role="img" aria-label="{esc(unit)}">',
           f'<text class="c-unit" x="{left}" y="14">{esc(unit)}</text>']
    for t in ticks:
        y = sy(t)
        out.append(f'<line class="c-grid" x1="{left}" x2="{W - right}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<text class="c-tick" x="{left}" y="{y - 4:.1f}">{fmt(t)}</text>')
    for i, text in xlabels.items():
        anchor = "start" if i == 0 else "end" if i == n - 1 else "middle"
        out.append(f'<text class="c-tick" x="{sx(i):.1f}" y="{height - 6}" text-anchor="{anchor}">{esc(str(text))}</text>')
    ends = []
    for s in series:
        y = np.asarray(s["y"], dtype=float)
        d, pen = [], "M"
        for i, v in enumerate(y):
            if np.isfinite(v):
                d.append(f"{pen}{sx(i):.1f},{sy(v):.1f}")
                pen = "L"
            elif s.get("gaps"):
                pen = "M"
        if not d:
            continue
        out.append(f'<path class="c-line {s["cls"]}" d="{" ".join(d)}"/>')
        last = int(np.max(np.nonzero(np.isfinite(y))))
        ends.append([sy(y[last]), sx(last), s])
    ends.sort(key=lambda e: e[0])
    for k in range(1, len(ends)):                      # keep end labels 14px apart
        if ends[k][0] - ends[k - 1][0] < 14:
            ends[k][0] = ends[k - 1][0] + 14
    for y, x, s in ends:
        out.append(f'<text class="c-end {s["cls"]}" x="{x + 8:.1f}" y="{y + 4:.1f}">{esc(s["label"])}</text>')
    out.append("</svg>")
    return "".join(out)


def bars(values, labels, unit, highlight=(), base=100, height=190):
    """Twelve monthly bars around a baseline (100 = annual mean)."""
    v = np.asarray(values, dtype=float)
    if not np.isfinite(v).all():
        return ""
    lo, hi = min(v.min(), base) - 4, max(v.max(), base) + 4
    left, top, bottom = 8, 30, 24
    sy = _scale(lo, hi, height - bottom, top)
    bw = (W - 2 * left) / len(v)
    out = [f'<svg class="chart" viewBox="0 0 {W} {height}" role="img" aria-label="{esc(unit)}">',
           f'<text class="c-unit" x="{left}" y="12">{esc(unit)}</text>']
    for i, x in enumerate(v):
        y0, y1 = sy(base), sy(x)
        cls = "c-bar hl" if i in highlight else "c-bar"
        cx = left + i * bw + bw / 2
        out.append(f'<rect class="{cls}" x="{left + i * bw + 5:.1f}" y="{min(y0, y1):.1f}" width="{bw - 10:.1f}" '
                   f'height="{max(abs(y1 - y0), 1):.1f}" rx="3"/>'
                   f'<text class="c-val" x="{cx:.1f}" y="{(y1 - 5 if x >= base else y1 + 13):.1f}" text-anchor="middle">{num(x)}</text>'
                   f'<text class="c-tick" x="{cx:.1f}" y="{height - 6}" text-anchor="middle">{esc(labels[i])}</text>')
    out.append(f'<line class="c-base" x1="{left}" x2="{W - left}" y1="{sy(base):.1f}" y2="{sy(base):.1f}"/></svg>')
    return "".join(out)


def outline(rings, size=88):
    """Small silhouette of the municipality."""
    if not rings:
        return ""
    k = np.cos(np.radians(np.mean([r[:, 1].mean() for r in rings])))
    pts = [np.column_stack((r[:, 0] * k, -r[:, 1])) for r in rings]
    allp = np.vstack(pts)
    lo, span = allp.min(axis=0), np.ptp(allp, axis=0).max() or 1
    off = (span - np.ptp(allp, axis=0)) / 2
    d = []
    for p in pts:
        q = (p - lo + off) / span * (size - 8) + 4
        d.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in q[:: max(1, len(q) // 160)]) + "Z")
    return f'<svg class="outline" viewBox="0 0 {size} {size}" aria-hidden="true"><path d="{"".join(d)}"/></svg>'


def lens(rings, size=120):
    """The brand device: the municipality's silhouette inside a scope ring with tick marks."""
    c = size / 2
    ticks = "".join(
        f'<line x1="{c + (c - 2) * np.sin(np.radians(a)):.1f}" y1="{c - (c - 2) * np.cos(np.radians(a)):.1f}" '
        f'x2="{c + (c - (9 if a % 90 == 0 else 5)) * np.sin(np.radians(a)):.1f}" y2="{c - (c - (9 if a % 90 == 0 else 5)) * np.cos(np.radians(a)):.1f}"/>'
        for a in range(0, 360, 10))
    shape = ""
    if rings:
        k = np.cos(np.radians(np.mean([r[:, 1].mean() for r in rings])))
        pts = [np.column_stack((r[:, 0] * k, -r[:, 1])) for r in rings]
        allp = np.vstack(pts)
        lo, ext = allp.min(axis=0), np.ptp(allp, axis=0)
        inner = size * 0.56
        sc = inner / (ext.max() or 1)
        off = (size - ext * sc) / 2
        shape = "".join("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in (p - lo) * sc + off) + "Z"
                        for p in pts if len(p) > 2)
        shape = f'<path class="shape" d="{shape}"/>'
    return (f'<svg class="lens" viewBox="0 0 {size} {size}" aria-hidden="true"><circle class="ring" cx="{c}" cy="{c}" r="{c - 1:.1f}"/>'
            f'<g class="ticks">{ticks}</g>{shape}</svg>')


def dist(h, value, w=160, height=26):
    """All municipalities as a small histogram, with this one's bin and position marked."""
    n, mx = len(h["c"]), max(h["c"]) or 1
    pos = None
    if value is not None and np.isfinite(value) and (not h["log"] or value > 0):
        t = np.log10(value) if h["log"] else value
        pos = min(1.0, max(0.0, (t - h["lo"]) / ((h["hi"] - h["lo"]) or 1)))
    hb = -1 if pos is None else min(n - 1, int(pos * n))
    bw = w / n
    bars = "".join(f'<rect x="{k * bw + .5:.1f}" y="{height - max(1, v / mx * (height - 4)):.1f}" width="{bw - 1:.1f}" '
                   f'height="{max(1, v / mx * (height - 4)):.1f}"{" class=" + chr(34) + "on" + chr(34) if k == hb else ""}/>'
                   for k, v in enumerate(h["c"]))
    mk = "" if pos is None else f'<line class="mk" x1="{pos * w:.1f}" x2="{pos * w:.1f}" y1="0" y2="{height}"/>'
    return f'<svg class="dist" viewBox="0 0 {w} {height}" preserveAspectRatio="none" aria-hidden="true">{bars}{mk}</svg>'
