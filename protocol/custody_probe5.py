"""custody_probe5.py — компаундирование: свобода вставки в середину.

Нить: probe4 (c12-05) показал — топология спасает единственность
(все 40 целей определяются, hidden до 0.89), и скелет общий:
пер-записная асимметрия отсутствует. Вся ставка нити — цепь.

Постановка (concretization design-документа): журнал держит
скелет τ. Цепь T1 -> X -> T2: вводные каждого свидетеля несут
дайджест предыдущего РЕШЕНИЯ. Минимальная честная модель
дайджеста — проекция: X обязан совпасть с T1 на позициях P
(«задний край»: вводные свидетеля X = digest(T1)) и с T2 на
позициях Q («передний край»: digest(X) вплетён во вводные T2).
Позиционное эхо — СЛАБЕЙШИЙ дайджест (мешающий хэш только
труднее инвертировать) => измеренная свобода есть ВЕРХНЯЯ
граница настоящей: если даже эхо-цепь душит вставку, настоящая
подавит тем более.

Вопрос (центральный, из design): при фиксированных соседях
сколько X может встать в середину — свобода вставки как
функция числа связующих позиций m?

Измерение: фиксированный сильный скелет τ (высокая forcing-power
из probe4). Перебираем валидные X (all-different внутри прогонов,
позиции P/Q припечатаны к значениям T1/T2); X годится вставкой,
если он ОПРЕДЕЛЁН под τ (сигнатура-синглетон). Свобода(m) =
число определённых вставок. Сравнение с безсвязной базой.

Предсказания зарегистрированы до прогона:
  P1. Свобода мультипликативно падает: каждая связь режет
      вставок ~x9, после m=3-4 остаётся <1 ожидаемого —
      компаундирование работает.
  P2. Честная поправка: если дайджест-позиции попадают в клетки,
      и без того вынужденные структурой (высоко-ограниченные),
      резка слабее — меряю распределение по выбору позиций.
  P3. Цена проверки: ре-решение каждого свидетеля ~мс —
      сравнение с хэш-цепью (на 3-4 порядка дороже) — записать.
"""

import random
from itertools import product
from custody_probe4 import (irregular_target, determines,
                            topo_runs, SEGS, N)


def strong_topo(rng, n_cand=200, n_targets=12):
    """ищем сильный скелет: доля случайных целей, им определяемых"""
    alltopo = [(rs, cs)
               for rs in product(SEGS, repeat=3)
               for cs in product(SEGS, repeat=3)]
    cand = [t for t in alltopo if topo_runs(t)[1] >= 4 / 9]
    best, best_score = None, -1
    for tau in rng.sample(cand, n_cand):
        score = sum(1 for _ in range(n_targets)
                    if determines(tau, irregular_target(rng)))
        if score > best_score:
            best, best_score = tau, score
    return best, best_score, topo_runs(best)[1]


def valid_grids(topo, pins, rng, cap=20000):
    """перебор заполнений, валидных по all-different в прогонах и
    совпадающих с pins (dict cell->digit). cap — предохранитель."""
    runs, _ = topo_runs(topo)
    cell_runs = {}
    for i, run in enumerate(runs):
        for cell in run:
            cell_runs.setdefault(cell, []).append(i)
    cells = sorted([(r, c) for r in range(N) for c in range(N)],
                   key=lambda cell: -len(cell_runs[cell]))
    used = [set() for _ in runs]
    assign = {}
    grids = []
    overflow = [False]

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


def freedom(topo, t1, t2, m, rng):
    """число определённых X, совпадающих с t1 на первых m позициях
    и с t2 на следующих m (плоские индексы клеток)"""
    P = [(i // N, i % N) for i in range(m)]
    Q = [(i // N, i % N) for i in range(m, 2 * m)]
    pins = {}
    for cell in P:
        pins[cell] = t1[cell[0]][cell[1]]
    for cell in Q:
        pins[cell] = t2[cell[0]][cell[1]]
    grids, overflow = valid_grids(topo, pins, rng)
    det = sum(1 for g in grids if determines(topo, g))
    return len(grids), det, overflow


def main():
    rng = random.Random(77)
    tau, score, hidden = strong_topo(rng)
    print(f'скелет: hidden={hidden:.3f}, forcing={score}/12')

    # соседи: две случайные определённые под скелетом записи
    def det_target():
        while True:
            t = irregular_target(rng)
            if determines(tau, t):
                return t
    pairs = [(det_target(), det_target()) for _ in range(8)]

    print('m | median_valid | median_det | max_det | overflow')
    for m in range(0, 4):
        v, d, ov = [], [], 0
        for t1, t2 in pairs:
            nv, nd, of = freedom(tau, t1, t2, m, rng)
            v.append(nv)
            d.append(nd)
            ov += of
        v.sort()
        d.sort()
        print(f'{m} | {v[len(v)//2]:>12} | {d[len(d)//2]:>10} | '
              f'{max(d):>7} | {ov}')


if __name__ == '__main__':
    main()
