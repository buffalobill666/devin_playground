"""run1 — first verdict: does native velocity coupling give a
bounded, persistently, directionally moving cluster?"""
import json
import numpy as np
from engine import CFG, run


def msd_exponent(path):
    """log-log slope of MSD vs lag over mid-lags."""
    M = len(path)
    lags, msd = [], []
    for tau in range(2, min(M // 2, 41)):
        d = path[tau:] - path[:-tau]
        lags.append(tau)
        msd.append(np.mean(d[:, 0] ** 2 + d[:, 1] ** 2))
    a = np.polyfit(np.log(lags), np.log(msd), 1)[0]
    return a, lags, msd


def cm_speed(path, dt):
    d = np.diff(path, axis=0)
    return np.median(np.hypot(d[:, 0], d[:, 1])) / dt


def report(name, cfg, frames, path, dt):
    sizes = [f['s1'] for f in frames]
    ncl = [f['ncl'] for f in frames]
    a, _, _ = msd_exponent(path) if len(path) > 20 else (np.nan, [], [])
    spd = cm_speed(path, dt) if len(path) > 2 else np.nan
    out = dict(
        name=name,
        largest_median=float(np.median(sizes)),
        largest_max=int(max(sizes)),
        ncl_median=float(np.median(ncl)),
        msd_alpha=round(float(a), 3),
        cm_speed=round(float(spd), 4),
        cm_speed_frac=round(float(spd / cfg['v0']), 4),
        path_len=int(len(path)),
    )
    print(json.dumps(out))
    return out


RUNS = [
    ("align_e02", dict(wa=1.0, wc=0.3, wr=0.8, eta=0.2)),
    ("align_e05", dict(wa=1.0, wc=0.3, wr=0.8, eta=0.5)),
    ("align_only", dict(wa=1.0, wc=0.0, wr=0.8, eta=0.2)),
    ("null_coh", dict(wa=0.0, wc=0.3, wr=0.8, eta=0.5)),
]

if __name__ == '__main__':
    results = []
    for name, over in RUNS:
        cfg = dict(CFG, **over)
        frames, path = run(cfg, warmup=300, measure=700, sample=5, seed=7)
        results.append(report(name, cfg, frames, path, 5))
    with open('run1_results.json', 'w') as f:
        json.dump(results, f, indent=1)
