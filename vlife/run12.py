"""run12 — decisive control: what kills the axis?
cap180 showed small droplets but frontmass ~0.48 (round).
Suspects: (a) sort-split — weak-wc skin scatters over the whole
perimeter incl. front; (b) turnover churn itself.
Arms: one_sort+flux+cap180, one_sort+flux+balanced,
one_sort NO flux (c12-62 replica)."""
import json
import run9

ARMS = {
    'onesort_cap':   dict(one_sort=True, n_max=180),
    'onesort_bal':   dict(one_sort=True, p_die=0.02, p_birth=0.03,
                          n_max=300),
    'noflux_repl':   dict(one_sort=True, p_die=0.0, p_birth=0.0),
}

if __name__ == '__main__':
    out = {}
    for name, a in ARMS.items():
        r = run9.combined(a)
        out[name] = r
        print(name, json.dumps(r), flush=True)
    with open('run12_results.json', 'w') as f:
        json.dump(out, f, indent=1)
