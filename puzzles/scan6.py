"""6x6 scan — deep chains on a real-size board. Background run."""
import sys, random, json
sys.path.insert(0, 'puzzles')
from depth import depth_report

def partition(rng, n):
    parts = []
    left = n
    while left >= 2:
        L = rng.choice([2, 3]) if left > 4 else (2 if left in (2,) else (3 if left == 3 else rng.choice([2, 4]) if left == 4 else left))
        L = min(L, left)
        if left - L == 1:
            L = left if left <= 4 else 2
        if L < 2:
            break
        parts.append(L)
        left -= L
    if left == 1:
        if parts and parts[-1] + 1 <= 4:
            parts[-1] += 1
        else:
            return None
    return parts if sum(parts) == n and all(p >= 2 for p in parts) else None

def build_layout(n, rng):
    def diruns():
        runs = []
        for line in range(n):
            part = partition(rng, n)
            if not part:
                return None
            pos = 0
            for L in part:
                runs.append((line, pos, L))
                pos += L
        return runs
    ac = diruns()
    dn = diruns()
    if not ac or not dn:
        return None
    across = [[(r, c + i) for i in range(L)] for r, c, L in ac]
    down = [[(r + i, c) for i in range(L)] for c, r, L in dn]
    return across + down

def connected(runs, n):
    cells = [(r, c) for r in range(n) for c in range(n)]
    adj = {c: set() for c in cells}
    for run in runs:
        for a in run:
            for b in run:
                if a != b:
                    adj[a].add(b)
    seen = {(0, 0)}
    st = [(0, 0)]
    while st:
        for nb in adj[st.pop()]:
            if nb not in seen:
                seen.add(nb)
                st.append(nb)
    return len(seen) == len(cells)

def try_seed(seed):
    rng = random.Random(seed)
    runs = build_layout(6, rng)
    if not runs or not connected(runs, 6):
        return None
    fill = {}
    cells = [(r, c) for r in range(6) for c in range(6)]
    rng.shuffle(cells)
    for cell in cells:
        used = set()
        for run in runs:
            if cell in run:
                for cc in run:
                    if cc != cell and cc in fill:
                        used.add(fill[cc])
        ch = [d for d in range(1, 10) if d not in used]
        if not ch:
            return None
        low = [d for d in ch if d <= 5]
        fill[cell] = rng.choice(low if low and rng.random() < 0.7 else ch)
    for run in runs:
        vals = [fill[c] for c in run]
        if len(set(vals)) != len(vals):
            return None
    puz = {'runs': [{'cells': run, 'sum': sum(fill[c] for c in run)} for run in runs]}
    rep = depth_report(puz)
    if not rep.get('full'):
        return None
    gens = rep['gens']
    if sum(1 for g in gens if g == 0) != 1:
        return None
    return {'seed': seed, 'fill': fill, 'puz': puz, 'rep': rep, 'runs': runs}

def main():
    out = open('runs/k6-scan.log', 'w', encoding='utf-8')
    best = None
    stats = {'full': 0, 'single': 0}
    for seed in range(200):
        res = try_seed(seed)
        if not res:
            continue
        stats['full'] += 1
        rep = res['rep']
        score = rep['maxdepth']
        line = f"seed {seed}: depth {rep['maxdepth']} final_depth {rep['final_depth']}"
        print(line, file=out, flush=True)
        if rep['final_depth'] == rep['maxdepth'] and (best is None or score > best[0]):
            best = (score, seed, res)
    print(f"stats {stats}", file=out, flush=True)
    if best:
        score, seed, res = best
        print(f"BEST seed {seed} depth {score}", file=out, flush=True)
        data = {
            'id': 'k6',
            'title': f'Глубокая цепь 6x6 (seed {seed})',
            'grid_size': 6,
            'solution': {f'{r},{c}': res['fill'][(r, c)] for (r, c) in res['fill']},
            'runs': [{'cells': [list(x) for x in run], 'sum': sum(res['fill'][x] for x in run), 'len': len(run)} for run in res['runs']],
            'depth': score,
        }
        json.dump(data, open('puzzles/k6-candidate.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('saved k6-candidate.json', file=out, flush=True)
    out.close()

if __name__ == '__main__':
    main()
