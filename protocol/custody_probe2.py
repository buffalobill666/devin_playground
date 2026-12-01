"""custody_probe2.py — растёт ли единственность с размером решётки?

Первый зонд (c11-28): в 2x3 суммы цели дают 19 решений — payload
не определяет паззл. Вопрос второго зонда: при каком размере
решётки суммы, вынужденные целью, начинают давать единственное
решение? Если точка существует и мала — конструкция жизнеспособна:
свидетель мал, а определённость полна. Если единственность не
растёт — нить сужается к чистому компаундированию цепи.

Метод: случайные цели N x N (цифры без повторов в строках И
столбцах — латинские квадраты как типичные payload); считаем
число решений с точными суммами строк и столбцов, с обрывом на
втором найденном (нас интересует только единственность).
Выборка 30 целей на размер.
"""
import random
from itertools import permutations


def count_solutions(rowsums, colsums, n, cap=2):
    """перебор строк-перестановок с отсечкой; стоп на cap решениях"""
    rowopts = []
    for rs in rowsums:
        opts = [p for p in permutations(range(1, 10), n)
                if sum(p) == rs and len(set(p)) == n]
        rowopts.append(opts)
    if any(not o for o in rowopts):
        return 0
    sols = [0]

    def bt(row, grid):
        if sols[0] >= cap:
            return
        if row == n:
            sols[0] += 1
            return
        for cand in rowopts[row]:
            ok = True
            for c in range(n):
                col = [grid[r][c] for r in range(row)] + [cand[c]]
                if len(set(col)) != len(col):
                    ok = False
                    break
                s = sum(col)
                if row == n - 1 and s != colsums[c]:
                    ok = False
                    break
                if row < n - 1 and s >= colsums[c]:
                    ok = False
                    break
                # минимально возможное добивание: грубая отсечка
                if row < n - 1:
                    remaining = n - row - 1
                    minadd = remaining * 1
                    maxadd = remaining * 9
                    if not (colsums[c] - maxadd <= s <= colsums[c] - minadd):
                        ok = False
                        break
            if ok:
                bt(row + 1, grid + [cand])
                if sols[0] >= cap:
                    return

    bt(0, [])
    return sols[0]


def latin_target(n, rng):
    """случайный латинский квадрат как типичный payload"""
    base = list(range(1, n + 1))
    rows = []
    for r in range(n):
        rows.append(tuple((base[(i + r) % n]) for i in range(n)))
    # перемешаем строки/столбцы для случайности
    rng.shuffle(rows)
    cols = list(range(n))
    rng.shuffle(cols)
    return [tuple(row[c] for c in cols) for row in rows]


def probe():
    rng = random.Random(42)
    print('n | unique/total (из 30 целей)')
    for n in (2, 3, 4, 5):
        uniq = 0
        total = 30
        for _ in range(total):
            t = latin_target(n, rng)
            rs = [sum(row) for row in t]
            cs = [sum(t[r][c] for r in range(n)) for c in range(n)]
            if count_solutions(rs, cs, n, cap=2) == 1:
                uniq += 1
        print(f'{n} | {uniq}/{total}')


if __name__ == '__main__':
    probe()
