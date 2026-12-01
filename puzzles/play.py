"""play.py — терминальное какуро: играбельная доска для хозяина.

Нить #6 (маленькая игра) + замыкание дидактики: walkthrough2
показывает чужую цепь, игра даёт строить свою. Минимальный
честный прототип: ASCII-доска, ввод 'клетка цифра', проверка
по суммам с живой обратной связью. НЕ подсказывает решение —
но говорит, нарушено ли правило (повтор в прогоне, перебор
суммы). Ошибка не наказывается — объявляется: игра для
понимания, не для экзамена.

Использование: py puzzles/play.py puzzles/k1-first-skeleton.json
"""
import json
import sys


def load(path):
    pz = json.load(open(path))
    cells = sorted({tuple(c) for r in pz['runs'] for c in r['cells']})
    maxr = max(c[0] for c in cells) + 1
    maxc = max(c[1] for c in cells) + 1
    return pz, cells, maxr, maxc


def render(pz, grid, maxr, maxc):
    """ASCII-доска: . для пустых, цифры для заполненных,
    # для не-игровых клеток"""
    playable = {tuple(c) for r in pz['runs'] for c in r['cells']}
    out = []
    for r in range(maxr):
        row = []
        for c in range(maxc):
            if (r, c) in playable:
                row.append(str(grid.get((r, c), '.')))
            else:
                row.append('#')
        out.append(' '.join(row))
    return '\n'.join(out)


def check(pz, grid):
    """нарушения: повторы в прогонах, переполненные суммы,
    точные суммы в полных прогонах. Возвращает список строк."""
    problems = []
    for run in pz['runs']:
        cells = [tuple(c) for c in run['cells']]
        vals = [grid[c] for c in cells if c in grid]
        if len(vals) != len(set(vals)):
            problems.append(f'повтор в прогоне суммы {run["sum"]}')
        s = sum(vals)
        if len(vals) == len(cells) and s != run['sum']:
            problems.append(f'прогон полон, сумма {s} != {run["sum"]}')
        elif s > run['sum']:
            problems.append(f'перебор: {s} > {run["sum"]}')
    return problems


def won(pz, grid):
    playable = {tuple(c) for r in pz['runs'] for c in r['cells']}
    return all(c in grid for c in playable) and not check(pz, grid)


def main(path):
    pz, cells, maxr, maxc = load(path)
    grid = {}
    print('Какуро. Ход: "строка столбец цифра" (с нуля), q — выход.')
    print('Прогоны:')
    for run in pz['runs']:
        horiz = len({c[0] for c in run['cells']}) == 1
        kind = 'строка' if horiz else 'столбец'
        print(f'  {kind} от {tuple(run["cells"][0])}, сумма {run["sum"]},'
              f' клеток {len(run["cells"])}')
    while True:
        print()
        print(render(pz, grid, maxr, maxc))
        probs = check(pz, grid)
        for p in probs:
            print(' !', p)
        if won(pz, grid):
            print('Решено — и каждая цифра стояла на месте прежде,')
            print('чем была записана. Сравни свою цепь с walkthrough2.')
            return 0
        try:
            move = input('> ').strip()
        except EOFError:
            return 1
        if move == 'q':
            return 1
        try:
            r, c, v = (int(x) for x in move.split())
        except ValueError:
            print(' формат: строка столбец цифра')
            continue
        if not 1 <= v <= 9:
            print(' цифры 1-9')
            continue
        grid[(r, c)] = v


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1
                  else 'puzzles/k1-first-skeleton.json'))
