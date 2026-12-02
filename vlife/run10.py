"""run10 — size control: does a sparse-only birth rule (low n_cap)
keep the integrated organism small enough to recover the axis?
Arms: n_cap 6 / 10 / 14 (baseline from run9)."""
import json
import run9

ARMS = [dict(n_cap=6), dict(n_cap=10), dict(n_cap=14)]

if __name__ == '__main__':
    out = {}
    for a in ARMS:
        r = run9.combined(a)
        out[f"ncap{a['n_cap']}"] = r
        print(f"ncap{a['n_cap']}", json.dumps(r), flush=True)
    with open('run10_results.json', 'w') as f:
        json.dump(out, f, indent=1)
