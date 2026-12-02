"""run11 — size control v2. n_cap failed (births happen anywhere
sparse, N->cap). Levers: (a) rate balance p_birth vs p_die sets
equilibrium N; (b) hard carrying capacity n_max."""
import json
import run9

ARMS = {
    'balanced': dict(p_die=0.02, p_birth=0.03, n_cap=14, n_max=300),
    'cap180':   dict(n_max=180),
}

if __name__ == '__main__':
    out = {}
    for name, a in ARMS.items():
        r = run9.combined(a)
        out[name] = r
        print(name, json.dumps(r), flush=True)
    with open('run11_results.json', 'w') as f:
        json.dump(out, f, indent=1)
