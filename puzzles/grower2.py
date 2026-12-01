"""grower2 — fill-serving-chain construction.

The circularity broken honestly: solver derives X from DECLARED sum + prior
cells — it never needs future cells' values. So constructor assigns values
in chain order, maintaining one invariant: every run's remaining cells can
still partition the remaining sum with distinct digits 1-9.

Chain order: hand-derived template from the hinge analysis (len-2 triangles,
len-4 bridges). The fill then serves the order; verification with the
propagation solver must reproduce a full skeleton with deep chain.
"""
import sys, random
sys.path.insert(0, 'puzzles')
from depth import depth_report
from deduce import combos

RUNS = [
    [(0,0),(0,1)], [(0,2),(0,3)],
    [(1,0),(1,1),(1,2),(1,3)],
    [(2,0),(2,1)], [(2,2),(2,3)],
    [(3,0),(3,1),(3,2),(3,3)],
    [(0,0),(1,0)], [(2,0),(3,0)],
    [(0,1),(1,1),(2,1),(3,1)],
    [(0,2),(1,2)], [(2,2),(3,2)],
    [(0,3),(1,3),(2,3),(3,3)],
]

# chain template: entry triangle, then cross len-4 bridges into other triangles
# entry: (0,0); subtraction forces (0,1),(1,0); then bridges.
# manual template derived from structure: after entry triangle,
# (1,1) is in len-4 A3(row1) with (1,0) and len-4 D3(col1) with (0,1) —
# central hinge cell: force it by combo logic, then everything cascades.
TEMPLATE = [(0,0),(0,1),(1,0),(1,1),(1,2),(0,2),(0,3),(1,3),(2,2),(2,3),(3,2),(3,3),(2,0),(2,1),(3,0),(3,1)]

def partitions_feasible(run, fill):
    """Can the run's unassigned cells still sum correctly with distinct digits?"""
    vals = [fill.get(c) for c in run]
    assigned = [v for v in vals if v is not None]
    nfree = vals.count(None)
    if nfree == 0:
        return True
    # the run sum is not fixed yet — just need distinctness feasibility:
    # free cells must have enough digits not used in this run
    used = set(assigned)
    avail = [d for d in range(1, 10) if d not in used]
    return len(avail) >= nfree

def grow(rng, bias_low=0.7):
    fill = {}
    # seed entry triple
    fill[(0,0)] = 1
    fill[(0,1)] = 2
    fill[(1,0)] = 3
    for cell in TEMPLATE:
        if cell in fill:
            continue
        used = set()
        for run in RUNS:
            if cell in run:
                for cc in run:
                    if cc != cell and cc in fill:
                        used.add(fill[cc])
        choices = [d for d in range(1, 10) if d not in used]
        rng.shuffle(choices)
        low = [d for d in choices if d <= 5]
        ordered = low + [d for d in choices if d > 5] if rng.random() < bias_low else choices
        placed_ok = False
        for v in ordered:
            fill[cell] = v
            if all(partitions_feasible(run, fill) for run in RUNS if cell in run):
                placed_ok = True
                break
        if not placed_ok:
            return None
    # final distinctness
    for run in RUNS:
        vals = [fill[c] for c in run]
        if len(set(vals)) != len(vals):
            return None
    return fill

if __name__ == '__main__':
    ok = deep = att = 0
    best = None
    for seed in range(300):
        rng = random.Random(seed)
        fill = grow(rng)
        if not fill:
            continue
        att += 1
        puz = {'runs': [{'cells': run, 'sum': sum(fill[c] for c in run)} for run in RUNS]}
        rep = depth_report(puz)
        if rep.get('full'):
            ok += 1
            if rep['maxdepth'] >= 12:
                deep += 1
                if best is None or rep['maxdepth'] > best[0]:
                    best = (rep['maxdepth'], seed, fill)
    print(f'grower2: valid {att}/300, full {ok}, deep>=12 {deep}')
    if best:
        print('best depth', best[0], 'seed', best[1])
