"""Ten most similar municipalities: nearest neighbours on standardised structural features."""
import numpy as np

FEATURES = ["pop", "density", "pop_chg10", "net_pc", "paro_per100", "season_amp"]
LOG = {"pop", "density"}
K = 10


def compute(m) -> np.ndarray:
    cols = []
    for f in FEATURES:
        x = m[f].to_numpy(dtype=float)
        if f in LOG:
            x = np.log10(np.clip(x, 1e-3, None))
        x = np.where(np.isfinite(x), x, np.nanmedian(x))       # neutral value for distance only
        if f not in LOG:
            x = np.clip(x, *np.percentile(x, [1, 99]))
        cols.append((x - x.mean()) / (x.std() or 1))
    z = np.stack(cols, axis=1).astype(np.float32)
    z[:, 0] *= 4                                              # size matters most when comparing places
    out = np.empty((len(z), K), dtype=np.int32)
    for start in range(0, len(z), 1024):
        d = ((z[start:start + 1024, None, :] - z[None, :, :]) ** 2).sum(axis=2)
        d[np.arange(d.shape[0]), np.arange(start, start + d.shape[0])] = np.inf
        out[start:start + 1024] = np.argsort(d, axis=1)[:, :K]
    return out
