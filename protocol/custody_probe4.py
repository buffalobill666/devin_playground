"""custody_probe4.py — зонд топологии прогонов (эскалация 3/3).

Нить: probe1-3 (c11-28/29) доказали — суммы payload НИКОГДА не
определяют решётку (2n сумм против n² клеток). Настоящее какуро
достигает единственности ТОПОЛОГИЕЙ прогонов (какие клетки
взаимодействуют). Точный следующий зонд, записанный в c11-29:
кодировать payload не в суммах, а в топологии свидетеля.

Атомарная постановка: решётка n x n, цель T (нерегулярное
заполнение). Топология τ = разбиение каждой строки и каждого
столбца на прогоны; суммы прогонов вынуждены целью (сумма её
цифр). Ограничение решателя: all-different внутри прогона
(синглетон-прогон = «открытая клетка», сумма = цифра — даром,
не дедукция). T определена топологией τ, если её класс по
сигнатуре сумм — синглетон среди всех валидных заполнений.

Ключевая метрика — Pareto (покрытие, определённость):
  coverage = доля клеток в прогонах длины >= 2 (честная дедукция,
  а не даром). При coverage->0 топология — замаскированная
  раздача: суммы синглетонов текут цифры.
  u(τ) = доля валидных заполнений с уникальной сигнатурой —
  сколько разных записей ОДНА топология определяет до конца.
  (скелет публичен, суммы — несущие рекорда: u велико => скелет
  общий, вставщик ограничен размером класса синглетонов).

Предсказания зарегистрированы до прогона:
  P1. Существуют топологии с coverage >= 5/9 и u(τ) >= 0.9 —
      настоящий дедуктивный скелет, где почти каждая запись
      определяется своими суммами. Если u << 1 даже на максимуме
      покрытия — топология суммы не спасает, нить негативна.
  P2. Свобода вставки падает с покрытием: #уunique-классов на
      высоком покрытии много меньше пространства валидных
      заполнений — выбор вставщика узок.
  P3. Практическая цена: если уникальные классы — тонкая плёнка
      (<<1% пространства), свидетель дорог на запись — оговорка.
"""

from itertools import product
from collections import defaultdict

N = 3
SEGS = ((3,), (2, 1), (1, 2), (1, 1, 1))


def runs_from_seg(seg, cells):
    out = []
    i = 0
    for L in seg:
        out.append(tuple(cells[i:i + L]))
        i += L
    return out


def topo_struct(row_segs, col_segs):
    """возвращает (runs, coverage) для топологии"""
    runs = []
    covered = set()
    for r in range(N):
        cells = [(r, c) for c in range(N)]
        for run in runs_from_seg(row_segs[r], cells):
            runs.append(run)
            if len(run) >= 2:
                covered.update(run)
    for c in range(N):
        cells = [(r, c) for r in range(N)]
        for run in runs_from_seg(col_segs[c], cells):
            runs.append(run)
            if len(run) >= 2:
                covered.update(run)
    return runs, len(covered) / (N * N)


def enumerate_valid(topo):
    """все заполнения с all-different внутри каждого прогона.
    Возвращает dict signature -> count решений."""
    runs, _ = topo_struct(*topo)
    cell_runs = defaultdict(list)
    for i, run in enumerate(runs):
        for cell in run:
            cell_runs[cell].append(i)
    cells = [(r, c) for r in range(N) for c in range(N)]
    # порядок: наиболее ограниченные клетки первыми
    cells.sort(key=lambda cell: -len(cell_runs[cell]))
    used = [set() for _ in runs]
    assign = {}
    sig_count = defaultdict(int)
    LIMIT = 300_000
    state = [0]

    def bt(k):
        if state[0] > LIMIT:
            return
        if k == len(cells):
            grid = [[assign[(r, c)] for c in range(N)] for r in range(N)]
            sig = tuple(sum(grid[r][c] for r, c in run) for run in runs)
            sig_count[sig] += 1
            state[0] += 1
            return
        cell = cells[k]
        for d in range(1, 10):
            bad = False
            for ri in cell_runs[cell]:
                if d in used[ri]:
                    bad = True
                    break
            if bad:
                continue
            for ri in cell_runs[cell]:
                used[ri].add(d)
            assign[cell] = d
            bt(k + 1)
            for ri in cell_runs[cell]:
                used[ri].discard(d)
            if state[0] > LIMIT:
                return

    bt(0)
    return sig_count, state[0] > LIMIT


def main():
    # все топологии: row_segs x col_segs
    alltopo = []
    for rs in product(SEGS, repeat=3):
        for cs in product(SEGS, repeat=3):
            alltopo.append((rs, cs))

    by_cov = defaultdict(list)
    for t in alltopo:
        _, cov = topo_struct(*t)
        by_cov[round(cov, 3)].append(t)

    print('coverage | n_topo | enumerated | max_u | mean_u | best_n_unique')
    for cov in sorted(by_cov, reverse=True):
        topos = by_cov[cov]
        us = []
        best_uniq = 0
        enumed = 0
        for t in topos:
            sig_count, overflow = enumerate_valid(t)
            if overflow:
                continue
            enumed += 1
            n_valid = sum(sig_count.values())
            n_uniq = sum(1 for v in sig_count.values() if v == 1)
            us.append(n_uniq / n_valid if n_valid else 0)
            best_uniq = max(best_uniq, n_uniq)
        if us:
            print(f'{cov:>8} | {len(topos):>6} | {enumed:>10} | '
                  f'{max(us):>6.3f} | {sum(us)/len(us):>6.3f} | {best_uniq}')
        else:
            print(f'{cov:>8} | {len(topos):>6} | {enumed:>10} | '
                  f'{"skip":>6} | {"skip":>6} | {"-":>6}')


if __name__ == '__main__':
    main()
