"""custody_probe3.py — перепроверка с нерегулярными целями.

verify-first поймал дефект probe2: латинские квадраты — худший
случай (равные суммы строк/столбцов → перестановки строк дают
автоматически другие решения). Типичный payload нерегулярен.
Здесь: случайные заполнения n x n цифрами 1-9 без повторов в
строках и столбцах, но с нерегулярными суммами.
"""
import random
from custody_probe2 import count_solutions


def irregular_target(n, rng):
    while True:
        grid = []
        ok = True
        used_cols = [set() for _ in range(n)]
        for r in range(n):
            row = []
            avail = list(range(1, 10))
            rng.shuffle(avail)
            for c in range(n):
                pick = None
                for d in avail:
                    if d not in row and d not in used_cols[c]:
                        pick = d
                        break
                if pick is None:
                    ok = False
                    break
                row.append(pick)
                used_cols[c].add(pick)
            if not ok:
                break
            grid.append(tuple(row))
        if ok and len(grid) == n:
            return grid


def probe():
    rng = random.Random(7)
    print('n | unique/total (из 30 нерегулярных целей)')
    for n in (2, 3, 4, 5):
        uniq = 0
        total = 12
        for _ in range(total):
            t = irregular_target(n, rng)
            rs = [sum(row) for row in t]
            cs = [sum(t[r][c] for r in range(n)) for c in range(n)]
            if count_solutions(rs, cs, n, cap=2) == 1:
                uniq += 1
        print(f'{n} | {uniq}/{total}')


if __name__ == '__main__':
    probe()
