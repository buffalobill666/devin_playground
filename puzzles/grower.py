"""Chain-first grower: build the deduction order first, fill to serve it.

Key reduction (honest, found in c10-15/16 analysis): a cell is forced at
chain-time k if it shares a len-2 run with an already-deduced partner —
subtraction forcing. So a valid skeleton exists whenever the chain order
traverses the deduction graph through len-2 hinges after a forced entry.

Quality caveat recorded in causality doc: pure subtraction chains are the
backbone, not the finished art — len-4 combination forcing is layered later.
This milestone validates METHOD: does chain-order construction beat 2.8%?
"""
import sys, random
sys.path.insert(0, 'puzzles')
from depth import depth_report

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
LEN2 = [r for r in RUNS if len(r) == 2]

def hinge_order(start=(0,0)):
    """BFS from start through len-2 hinges: order in which cells become
    subtraction-derivable. Returns order or None if not all reachable."""
    adj = {}
    for a, b in LEN2:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    order = [start]
    seen = {start}
    frontier = [start]
    while frontier:
        nxt = []
        for c in frontier:
            for nb in adj.get(c, []):
                if nb not in seen:
                    seen.add(nb)
                    nxt.append(nb)
                    order.append(nb)
        frontier = nxt
    allcells = {(r, c) for r in range(4) for c in range(4)}
    if seen != allcells:
        return order, sorted(allcells - seen)
    return order, []

def grow_fill(rng, order):
    """Assign values: entry forced, then each cell distinct-in-runs, low-biased."""
    fill = {}
    # entry triple: (0,0)=1, (0,1)=2, (1,0)=3 — sums 3/4 force entry
    fill[(0,0)] = 1; fill[(0,1)] = 2; fill[(1,0)] = 3
    for cell in order:
        if cell in fill:
            continue
        used = set()
        for run in RUNS:
            if cell in run:
                for cc in run:
                    if cc != cell and cc in fill:
                        used.add(fill[cc])
        ch = [d for d in range(1, 10) if d not in used]
        if not ch:
            return None
        low = [d for d in ch if d <= 5]
        fill[cell] = rng.choice(low if low and rng.random() < 0.7 else ch)
    for run in RUNS:
        vals = [fill[c] for c in run]
        if len(set(vals)) != len(vals):
            return None
    return fill

if __name__ == '__main__':
    order, missing = hinge_order()
    print(f'hinge order len {len(order)}, missing {len(missing)}')
    if missing:
        print('unreachable via len-2:', missing)
    else:
        print('order:', order)
        full = 0; deep = 0; bestd = 0; att = 0
        for seed in range(150):
            rng = random.Random(seed)
            fill = grow_fill(rng, order)
            if not fill: continue
            att += 1
            puz = {'runs': [{'cells': run, 'sum': sum(fill[c] for c in run)} for run in RUNS]}
            rep = depth_report(puz)
            if rep.get('full'):
                full += 1
                if rep['maxdepth'] >= 12:
                    deep += 1
                bestd = max(bestd, rep['maxdepth'])
        print(f'chain-first fill: valid {att}/150, full {full}, deep(>=12) {deep}, best depth {bestd}')
