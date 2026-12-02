"""custody_probe4.py — зонд топологии прогонов (эскалация 3/3).

Нить: probe1-3 (c11-28/29) доказали — суммы payload НИКОГДА не
определяют решётку (2n сумм против n² клеток). Настоящее какуро
достигает единственности ТОПОЛОГИЕЙ прогонов (какие клетки
взаимодействуют). Точный следующий зонд (c11-29): кодировать
payload не в суммах, а в топологии свидетеля.

Атомарная постановка: решётка n x n, цель T (нерегулярное
заполнение). Топология τ = разбиение каждой строки и каждого
столбца на прогоны; суммы вынуждены целью. Ограничение:
all-different внутри прогона. Прогон длины 1 = открытая клетка
(сумма = цифра — даром, не дедукция). Топология τ ОПРЕДЕЛЯЕТ T,
если паззл (τ, sums(T)) имеет единственное решение == T.

hidden(τ) = доля клеток, у которых ОБА прогона длины >= 2 —
сколько решётки действительно скрыто для дедукции (клетка в
синглетон-прогоне по любому направлению роздана даром).

Предсказания зарегистрированы до прогона:
  P1. Для большинства нерегулярных целей существует τ с
      coverage >= 5/9, определяющая их. Если таких нет —
      топология суммы не спасает, нить негативна.
  P2. Выбор τ на цель (число определяющих топологий в выборке)
      измеряет свободу автора — и СИММЕТРИЧНО свободу вставщика
      (оба строят свидетель вокруг рекорда). Малое число =>
      скелет уникален на запись, цепь должна жить в суммах.
  P3. Практическая цена: вынужденная единственность, купленная
      coverage ~1 (всё даром) — пустая дедукция; меряю профиль
      coverage среди определяющих τ.
"""

import random
from itertools import product

N = 3
SEGS = ((3,), (2, 1), (1, 2), (1, 1, 1))


def runs_from_seg(seg, cells):
    out, i = [], 0
    for L in seg:
        out.append(tuple(cells[i:i + L]))
        i += L
    return out


def topo_runs(topo):
    """список прогонов + доля СКРЫТЫХ клеток (в прогонах >=2 по
    обоим направлениям — только их дедукция определяет; клетка в
    синглетон-прогоне роздана даром)"""
    rs, cs = topo
    runs = []
    rlen = {}
    clen = {}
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


def count_solutions(topo, target, cap=2):
    """число решений паззла (τ, суммы цели), обрыв на cap"""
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
        if sols[0] >= cap:
            return
        if k == len(cells):
            sols[0] += 1
            return
        cell = cells[k]
        for d in range(1, 10):
            ok = True
            for ri in cell_runs[cell]:
                if d in used[ri]:
                    ok = False
                    break
            if not ok:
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
            if sols[0] >= cap:
                return

    bt(0)
    return sols[0], assign if sols[0] >= 1 else None


def determines(topo, target):
    """единственное решение == цель?"""
    # проверка цели на all-different внутри прогонов
    runs, _ = topo_runs(topo)
    for run in runs:
        vals = [target[r][c] for r, c in run]
        if len(set(vals)) != len(vals):
            return False
    nsol, _ = count_solutions(topo, target, cap=2)
    return nsol == 1


def irregular_target(rng):
    """случайное заполнение 1-9 (нерегулярное, повторы допустимы
    между прогонами — как в probe3)"""
    return [tuple(rng.sample(range(1, 10), N)) for _ in range(N)]


def main():
    rng = random.Random(2026)
    alltopo = [(rs, cs)
               for rs in product(SEGS, repeat=3)
               for cs in product(SEGS, repeat=3)]
    topo_cov = {t: topo_runs(t)[1] for t in alltopo}
    # кандидаты: hidden >= 4/9 — хотя бы 4 из 9 клеток скрыты
    cand = [t for t in alltopo if topo_cov[t] >= 4 / 9]
    print(f'всего топологий: {len(alltopo)}, кандидатов hidden>=4/9: {len(cand)}')

    K = 40
    forcing_counts = []
    best_cov = []
    n_forceable = 0
    for _ in range(K):
        t = irregular_target(rng)
        sample = rng.sample(cand, min(300, len(cand)))
        n_forcing = sum(1 for tau in sample if determines(tau, t))
        forcing_counts.append(n_forcing)
        if n_forcing:
            n_forceable += 1
            # лучшее покрытие среди найденных (грубо — по выборке)
            best = max(topo_cov[tau] for tau in sample
                       if determines(tau, t))
            best_cov.append(round(best, 3))
    print(f'целей: {K}, определяемых хоть одной tau из выборки: {n_forceable}')
    print(f'число определяющих tau (из ~300) на цель: '
          f'min={min(forcing_counts)}, med={sorted(forcing_counts)[K//2]}, '
          f'max={max(forcing_counts)}')
    print(f'лучший hidden среди определяющих: {sorted(best_cov)}')

    # P2b — свобода вставки при ФИКСИРОВАННОМ скелете:
    # журнал выбирает τ; вставщик меняет только рекорд.
    # доля случайных целей, определяемых фиксированной τ.
    print('--- фиксированный скелет: доля определяемых целей ---')
    fixed = rng.sample(cand, 12)
    for tau in fixed:
        hits = sum(1 for _ in range(30)
                   if determines(tau, irregular_target(rng)))
        print(f'hidden={topo_cov[tau]:.3f} -> {hits}/30 целей определены')


if __name__ == '__main__':
    main()
