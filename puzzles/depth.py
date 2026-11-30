"""Chain-depth metric: the deduction DAG.

A strong puzzle is DEEP, not wide: the final deduction should depend on
a long chain of prior deductions. Width measured parallel availability;
depth measures dependency length — how many logical generations separate
the entry from the finish.
"""
import sys
sys.path.insert(0, 'puzzles')
from deduce import combos

def trace_dag(puz):
    """Simulate propagation; for each deduced cell record which already-solved
    cells participated in its forcing runs (approximate dependencies)."""
    runs = puz['runs']
    cells = sorted({c for r in runs for c in map(tuple, r['cells'])})
    cell_runs = {c: [] for c in cells}
    for r in runs:
        rcells = [tuple(x) for x in r['cells']]
        for c in rcells:
            cell_runs[c].append((rcells, r['sum']))
    solved = {}
    deps = {}
    order = []
    while len(solved) < len(cells):
        derivable = []
        for c in cells:
            if c in solved:
                continue
            cand = None
            for rcells, s in cell_runs[c]:
                k = len(rcells)
                idx = rcells.index(c)
                vals = set()
                for combo in combos(s, k):
                    ok = True
                    for cc, v in zip(rcells, combo):
                        if cc in solved and solved[cc] != v:
                            ok = False
                            break
                    if ok:
                        vals.add(combo[idx])
                cand = vals if cand is None else cand & vals
            if cand is not None and len(cand) == 1:
                derivable.append((c, next(iter(cand))))
        if not derivable:
            return solved, deps, order, False
        c, v = derivable[0]
        # dependencies: solved cells sharing a run with c
        d = set()
        for rcells, s in cell_runs[c]:
            for cc in rcells:
                if cc in solved:
                    d.add(cc)
        deps[c] = sorted(d)
        solved[c] = v
        order.append(c)
    return solved, deps, order, True

def depth_report(puz):
    solved, deps, order, full = trace_dag(puz)
    if not full:
        return {'full': False}
    # generation of each cell: 1 + max generation of deps (entry cells have no deps)
    gen = {}
    for c in order:
        if not deps[c]:
            gen[c] = 0
        else:
            gen[c] = 1 + max((gen.get(x, 0) for x in deps[c]), default=0)
    maxdepth = max(gen.values())
    # depth of final cell
    final = order[-1]
    return {
        'full': True,
        'maxdepth': maxdepth,
        'final_depth': gen[final],
        'final_cell': final,
        'gens': [gen[c] for c in order],
    }

if __name__ == '__main__':
    import json
    for name in ('puzzles/k1-first-skeleton.json', 'puzzles/k2-quality-selected.json'):
        puz = json.load(open(name, encoding='utf-8'))
        rep = depth_report(puz)
        print(name.split('/')[-1], {k: v for k, v in rep.items() if k != 'gens'})
        print('  gens:', rep.get('gens'))
