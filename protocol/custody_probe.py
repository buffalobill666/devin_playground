"""custody_probe.py — атомарный зонд осуществимости кастодиальности.

Ключевой риск из custody-design.md: если построение паззла под
ЗАДАННОЕ решение дёшево/дорого одинаково для честного автора и
вставщика — асимметрия иллюзорна. Но прежде: можно ли вообще?
Зонд: маленькая решётка какуро (2 строки x 3 столбца прогонов).
Цель — заданный набор цифр; вопрос — существует ли набор сумм
прогонов, при котором это решение ЕДИНСТВЕННО, и сколько стоит
его найти.

Конструкция: решётка 2x3 клетки. Прогоны: 2 строки по 3 клетки,
3 столбца по 2. Целевое решение — перестановки цифр (с запретом
повторов внутри прогона). Перебираем суммы строк/столбцов,
согласованные с целью, и проверяем число решений полным
перебором: единственно ли.
"""
from itertools import product, permutations


def all_solutions(rowsums, colsums, R=2, C=3):
    """полный перебор заполнений R x C, цифры 1-9, без повторов
    в строках и столбцах, суммы точные. Маленькая решётка — грубо."""
    sols = []
    cells = R * C
    # ограничим перебор разумно: строки — перестановки троек
    def row_options(rsum):
        out = []
        for a in range(1, 10):
            for b in range(1, 10):
                for c in range(1, 10):
                    if len({a, b, c}) == 3 and a + b + c == rsum:
                        out.append((a, b, c))
        return out
    for r0 in row_options(rowsums[0]):
        for r1 in row_options(rowsums[1]):
            grid = [r0, r1]
            ok = True
            for c in range(C):
                if grid[0][c] == grid[1][c]:
                    ok = False
                    break
                if grid[0][c] + grid[1][c] != colsums[c]:
                    ok = False
                    break
            if ok:
                sols.append(grid)
    return sols


def probe():
    # цель: заданное решение — payload кодируется цифрами
    target = [(5, 1, 9), (3, 8, 2)]  # «запись» 519382
    rowsums = [sum(target[0]), sum(target[1])]
    colsums = [target[0][c] + target[1][c] for c in range(3)]
    sols = all_solutions(rowsums, colsums)
    unique = len(sols) == 1
    print(f'цель {target}: rowsums {rowsums}, colsums {colsums}')
    print(f'решений при точных суммах: {len(sols)}, '
          f'единственность: {unique}')
    if not unique:
        print('первые решения:', sols[:3])
    # второй эксперимент: а если суммы ТОЛЬКО строк — свобода?
    # (измерение «сколько бит payload свободно» — грубый зонд)
    return unique


if __name__ == '__main__':
    probe()
