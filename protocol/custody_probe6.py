"""custody_probe6.py — развилка: масштабировать или закрыть.

Нить: probe5 (c12-08) дал формулу freedom ~ |valid| x 9^{-m}
и вилку: свидетель n=3 даёт ~28 бит эхо-ёмкости против ~19
нужных — замок существует, но волосок. Вопрос развилки:
на УВЕЛИЧЕННОЙ решётке эхо-ёмкость растёт (n^2 x 3.17 бит),
но |valid| растёт быстрее — выигрывает ли масштаб?

Децизивная величина: bits_needed = log2(|det_space|) —
энтропия связи, чтобы свобода вставки ушла под 1. bits_needed
измеряется оценкой Кнута: случайное валидное достраивание,
произведение размеров доменов (несмещённая оценка |valid|,
|det|~|valid| под сильным скелетом).

Постановка n=4: 16 клеток, композиции 4 как сегментации
(8 на строку/столбец -> 65536 топологий, выборка).
Эхо-пины: X совпадает с T1 на P и T2 на Q (m позиций каждый).
Склон свободы: доля определённых валидных X среди пин-валидных
(прямая мера 9^{-2m} наклона при увеличенной решётке).

Предсказания зарегистрированы до прогона:
  P1. Сильные скелеты при n=4 существуют: forcing >= 30%
      случайных целей (больше клеток = больше переплетений).
  P2. |valid| под сильным скелетом ~ 10^8..10^13 ->
      bits_needed ~ 27..43; эхо-ёмкость n=4: 50.7 бит —
      замок достижим почти-впритык уже одним эхо.
  P3. Склон свободы ~9^{-1} на пин-клетку (3.17 бит) —
      как при n=3 (медленнее за счёт перекрёстных
      корреляций, но порядок тот же).
"""

import random
from itertools import product

N = 4


def compositions(n):
    if n == 0:
        yield ()
        return
    for first in range(1, n + 1):
        for rest in compositions(n - first):
            yield (first,) + rest


SEGS = list(compositions(N))


def runs_from_seg(seg, cells):
    out, i = [], 0
    for L in seg:
        out.append(tuple(cells[i:i + L]))
        i += L
    return out


def topo_runs(topo):
    rs, cs = topo
    runs = []
    rlen, clen = {}, {}
    for r in range(N):
        for run in runs_from_seg(rs[r], [(r, c) for c in range(N)]):
            runs.append(run)
            for cell in run:
                rlen[cell] = len(run)
    for c in range(N):
        for run in runs_from_seg(cs[c], [(r, c) for r in range(N)]):
            runs.append(run)
            for cell in run:
                clen[cell] = len(run)
    hidden = sum(1 for cell in rlen
                 if rlen[cell] >= 2 and clen[cell] >= 2)
    return runs, hidden / (N * N)


def count_solutions(topo, target, cap=2, nodes_cap=200000):
    runs, _ = topo_runs(topo)
    tsum = [sum(target[r][c] for r, c in run) for run in runs]
    cell_runs = {}
    for i, run in enumerate(runs):
        for cell in run:
            cell_runs.setdefault(cell, []).append(i)
    cells = sorted([(r, c) for r in range(N) for c in range(N)],
                   key=lambda cell: -len(cell_runs[cell]))
    used = [set() for _ in runs]
    partsum = [0] * len(runs)
    have = [0] * len(runs)
    assign = {}
    sols = [0]
    nodes = [0]

    def feasible():
        for i, run in enumerate(runs):
            rem = len(run) - have[i]
            if rem == 0:
                if partsum[i] != tsum[i]:
                    return False
                continue
            need = tsum[i] - partsum[i]
            avail = [d for d in range(1, 10) if d not in used[i]]
            if len(avail) < rem:
                return False
            lo = sum(sorted(avail)[:rem])
            hi = sum(sorted(avail, reverse=True)[:rem])
            if not (lo <= need <= hi):
                return False
        return True

    def bt(k):
        nodes[0] += 1
        if sols[0] >= cap or nodes[0] > nodes_cap:
            return
        if k == len(cells):
            sols[0] += 1
            return
        cell = cells[k]
        for d in range(1, 10):
            if any(d in used[ri] for ri in cell_runs[cell]):
                continue
            for ri in cell_runs[cell]:
                used[ri].add(d)
                partsum[ri] += d
                have[ri] += 1
            assign[cell] = d
            if feasible():
                bt(k + 1)
            for ri in cell_runs[cell]:
                used[ri].discard(d)
                partsum[ri] -= d
                have[ri] -= 1
            if sols[0] >= cap or nodes[0] > nodes_cap:
                return

    bt(0)
    return sols[0], (assign if sols[0] >= 1 else None)


def determines(topo, target):
    runs, _ = topo_runs(topo)
    for run in runs:
        vals = [target[r][c] for r, c in run]
        if len(set(vals)) != len(vals):
            return False
    return count_solutions(topo, target, cap=2)[0] == 1


def irregular_target(rng):
    return [tuple(rng.sample(range(1, 10), N)) for _ in range(N)]


def knuth_valid_estimate(topo, rng, walks=60):
    """оценка |valid| (all-different в прогонах): случайное
    достраивание, произведение размеров доменов — метод Кнута."""
    runs, _ = topo_runs(topo)
    cell_runs = {}
    for i, run in enumerate(runs):
        for cell in run:
            cell_runs.setdefault(cell, []).append(i)
    cells = [(r, c) for r in range(N) for c in range(N)]
    ests = []
    for _ in range(walks):
        used = [set() for _ in runs]
        est, dead = 1.0, False
        order = cells[:]
        rng.shuffle(order)
        for cell in order:
            domain = [d for d in range(1, 10)
                      if all(d not in used[ri] for ri in cell_runs[cell])]
            if not domain:
                dead = True
                break
            est *= len(domain)
            d = rng.choice(domain)
            for ri in cell_runs[cell]:
                used[ri].add(d)
        if not dead:
            ests.append(est)
    ests.sort()
    return ests


def valid_grids(topo, pins, rng, cap=4000):
    """выборка валидных сеток под пины (с перетасовкой домена)"""
    runs, _ = topo_runs(topo)
    cell_runs = {}
    for i, run in enumerate(runs):
        for cell in run:
            cell_runs.setdefault(cell, []).append(i)
    cells = [(r, c) for r in range(N) for c in range(N)]
    used = [set() for _ in runs]
    assign = {}
    grids, overflow = [], [False]

    def bt(k):
        if len(grids) >= cap:
            overflow[0] = True
            return
        if k == len(cells):
            grids.append([[assign[(r, c)] for c in range(N)]
                          for r in range(N)])
            return
        cell = cells[k]
        opts = [pins[cell]] if cell in pins else list(range(1, 10))
        rng.shuffle(opts)
        for d in opts:
            if any(d in used[ri] for ri in cell_runs[cell]):
                continue
            for ri in cell_runs[cell]:
                used[ri].add(d)
            assign[cell] = d
            bt(k + 1)
            for ri in cell_runs[cell]:
                used[ri].discard(d)
            if overflow[0]:
                return

    bt(0)
    return grids, overflow[0]


def main():
    rng = random.Random(4242)
    # 16.7 млн топологий — перебор невозможен, выборка
    def rand_topo():
        return (tuple(rng.choice(SEGS) for _ in range(N)),
                tuple(rng.choice(SEGS) for _ in range(N)))
    sample = []
    seen = set()
    while len(sample) < 150:
        t = rand_topo()
        if t in seen or topo_runs(t)[1] < 0.4:
            continue
        seen.add(t)
        sample.append(t)
    print(f'выборка топологий hidden>=0.4: {len(sample)}')
    scores = []
    for i, tau in enumerate(sample):
        s = sum(1 for _ in range(10)
                if determines(tau, irregular_target(rng)))
        scores.append(s)
        if (i + 1) % 30 == 0:
            print(f'  ...{i+1}/150 топологий', flush=True)
    tau = sample[scores.index(max(scores))]
    scores.sort()
    print(f'P1 forcing (n=4): med={scores[len(scores)//2]}/10, '
          f'max={scores[-1]}/10, >=3: {sum(1 for s in scores if s>=3)}/150')
    print(f'выбран скелет hidden={topo_runs(tau)[1]:.3f}, '
          f'forcing={max(scores)}/10')

    # P2: |valid| под скелетом — оценка Кнута
    ests = knuth_valid_estimate(tau, rng, walks=80)
    import math
    med = ests[len(ests) // 2]
    print(f'P2 |valid| ~ {med:.3e} (медиана 80 ходов), '
          f'разброс {ests[0]:.1e}..{ests[-1]:.1e}')
    bits_need = math.log2(med) if med > 0 else float('nan')
    bits_echo = N * N * math.log2(9)
    print(f'    bits_needed ~ {bits_need:.1f} vs echo capacity '
          f'{bits_echo:.1f} бит -> margin {bits_echo - bits_need:+.1f}')

    # P3: склон свободы — доля пин-валидных, проходящих как вставки
    # (эхо к двум случайным целям на m+m позициях)
    print('--- склон свободы (доля вставок среди пин-валидных) ---')
    t1, t2 = irregular_target(rng), irregular_target(rng)
    for m in (1, 2, 3):
        P = [(i // N, i % N) for i in range(m)]
        Q = [(i // N, i % N) for i in range(m, 2 * m)]
        pins = {c: t1[c[0]][c[1]] for c in P}
        for c in Q:
            pins[c] = t2[c[0]][c[1]]
        grids, ov = valid_grids(tau, pins, rng, cap=4000)
        check = grids[:200]      # определённость — по подвыборке
        det = sum(1 for g in check
                  if count_solutions(tau, g, cap=2)[0] == 1)
        print(f'm={m}: пин-валидных {len(grids)} (overflow={ov}), '
              f'определённых {det}/{len(check)} — доля '
              f'{det/max(1,len(check)):.3f}', flush=True)


if __name__ == '__main__':
    main()
