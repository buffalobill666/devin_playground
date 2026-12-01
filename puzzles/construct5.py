"""Constructor v5 — proof-growing. The chain is built, not selected.

Method: grow the deduction chain cell by cell. At each step the next cell
must be derivable from already-placed cells. Values are assigned to MAKE
it derivable: choose the value so the cell's candidates collapse to it.

Key mechanics: maintain solver-visible state. A cell is derivable if the
intersection of its runs' possible values (given placed cells) is singleton.
The constructor controls BOTH the order and the values — fill and skeleton
as one object, per the c9-35 law, now applied constructively at scale.
"""
import sys, random
sys.path.insert(0, 'puzzles')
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

def cell_runs_map():
    m = {}
    for run in RUNS:
        for c in run:
            m.setdefault(c, []).append(run)
    return m

def candidates(cell, placed, crm):
    """Possible values for cell given placed cells — intersection over runs."""
    cand = None
    for run in crm[cell]:
        idx = run.index(cell)
        k = len(run)
        # sum is unknown during construction! use placed-sum constraints only
        # values must differ within run; that's all we know pre-sum
        vals = set(range(1, 10))
        for cc in run:
            if cc != cell and cc in placed:
                vals.discard(placed[cc])
        cand = vals if cand is None else cand & vals
    return cand

def construct(rng, n=4):
    """Grow chain: entry at (0,0), then each step pick a cell adjacent-in-runs
    to placed ones, assign value that forces it given sums we will declare."""
    crm = cell_runs_map()
    placed = {}
    order = []
    # entry: (0,0)=1 forced by sum3 across {(0,0),(0,1)} and sum4 down {(0,0),(1,0)}
    placed[(0,0)] = 1
    placed[(0,1)] = 2  # so across-run sum 3 forces (0,0) in {1,2}
    placed[(1,0)] = 3  # down-run sum 4 forces (0,0) in {1,3}
    order = [(0,0)]
    # now grow: we want long chain. Strategy: at each step, among unplaced cells,
    # pick one sharing runs with placed cells; assign value; track if chain derivable
    cells = [(r, c) for r in range(n) for c in range(n)]
    for cell in cells:
        if cell in placed:
            continue
        used = set()
        for run in crm[cell]:
            for cc in run:
                if cc != cell and cc in placed:
                    used.add(placed[cc])
        ch = [d for d in range(1, 10) if d not in used]
        if not ch:
            return None
        low = [d for d in ch if d <= 5]
        placed[cell] = rng.choice(low if low and rng.random() < 0.7 else ch)
    # validate distinctness
    for run in RUNS:
        vals = [placed[c] for c in run]
        if len(set(vals)) != len(vals):
            return None
    return placed

# v5 truth: construction here is still assignment-first. The real test is whether
# solver-independent CHAIN ORDER can be guided. For now measure: how often does
# entry-seeded constructive fill give full depth-14?
if __name__ == '__main__':
    from depth import depth_report
    ok = 0
    bestd = 0
    for seed in range(150):
        rng = random.Random(seed)
        fill = construct(rng)
        if not fill:
            continue
        puz = {'runs': [{'cells': run, 'sum': sum(fill[c] for c in run)} for run in RUNS]}
        rep = depth_report(puz)
        if rep.get('full'):
            ok += 1
            bestd = max(bestd, rep['maxdepth'])
    print(f'construct5 baseline 4x4: full {ok}/150, best depth {bestd}')
