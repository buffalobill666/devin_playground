"""walkthrough.py — дидактический разбор дедуктивной цепи какуро.

Ответ на негатив хозяина (цикл 11): паззл интересен, но логика
вывода не видна. Сырое решение — список ходов; дидактика —
пересказ КАЖДОГО хода с причиной, человеческим голосом, волнами.

Инструментируем propagation-решатель: на каждом шаге записываем,
ЧТО именно вынудило цифру — какие кандидаты допускала строка,
какие столбец, и почему пересечение оставило одно. Вывод —
markdown-документ: сначала грамматика чтения (сумма, длина,
комбинации, запрет повторов), потом разбор от первого хода
до последнего, с нарастающей глубиной цепи.

Принцип: не «вот ответ», а «вот почему ответ не мог быть другим».
"""
import json
import sys

from deduce import combos


def digit_runs(puzzle):
    """построить прогоны с комбинациями"""
    runs = []
    for run in puzzle['runs']:
        runs.append({'cells': [tuple(c) for c in run['cells']],
                     'sum': run['sum'],
                     'combos': combos(run['sum'], len(run['cells'])),
                     'label': None})
    for i, run in enumerate(runs):
        horiz = len({c[0] for c in run['cells']}) == 1
        r0, c0 = run['cells'][0]
        run['label'] = ('строка' if horiz else 'столбец') + \
            f' ({r0 + 1},{c0 + 1}), сумма {run["sum"]} на {len(run["cells"])}'
    return runs


def walkthrough(puzzle_path, out_path):
    puzzle = json.load(open(puzzle_path))
    runs = digit_runs(puzzle)
    cellruns = {}
    for i, run in enumerate(runs):
        for pos, cell in enumerate(run['cells']):
            cellruns.setdefault(cell, []).append((i, pos))

    lines = []
    lines.append('# Разбор решения: почему каждая цифра вынуждена\n')
    lines.append('## Как читать какуро\n')
    lines.append('Каждый «прогон» — строка или столбец белых клеток — должен '
                 'дать в сумме своё число, причём цифры внутри прогона не '
                 'повторяются. Отсюда единственный инструмент решения: '
                 'список комбинаций. Например, сумма 17 на две клетки — '
                 'это только {8,9} в каком-то порядке; сумма 4 на две — '
                 'только {1,3}. Решение есть постепенное стирание '
                 'вариантов: каждая найденная цифра вычёркивает комбинации '
                 'из обоих прогонов, через которые проходит её клетка.\n')
    lines.append('Цифры ниже — не угаданы и не подобраны перебором: каждая '
                 'была единственной возможной в момент, когда она встала. '
                 'В этом смысл дедуктивной цепи.\n')

    solved = {}
    wave = 0
    step_no = 0
    while True:
        progress = False
        wave += 1
        wave_steps = []
        for cell in sorted(cellruns):
            if cell in solved:
                continue
            appearances = cellruns[cell]
            per_run = []
            poss = None
            for ri, pos in appearances:
                vals = {c[pos] for c in runs[ri]['combos']}
                per_run.append((runs[ri], pos, vals))
                poss = vals if poss is None else poss & vals
            if len(poss) == 1:
                v = next(iter(poss))
                wave_steps.append((cell, v, per_run))
                solved[cell] = v
                for ri, pos in appearances:
                    run = runs[ri]
                    run['combos'] = [c for c in run['combos']
                                     if c[pos] == v and len(set(c)) == len(c)]
                progress = True
        if not progress:
            break
        if wave_steps:
            lines.append(f'\n## Волна {wave}\n')
            if wave == 1:
                lines.append('Первые ходы — самые важные: они не требуют '
                             'ничего, кроме исходных комбинаций. Ищите '
                             'прогоны, где вариантов мало.\n')
            for cell, v, per_run in wave_steps:
                step_no += 1
                r, c = cell[0] + 1, cell[1] + 1
                expl = []
                for run, pos, vals in per_run:
                    sv = ','.join(str(x) for x in sorted(vals))
                    expl.append(f'{run["label"]} допускает здесь '
                                f'только {{{sv}}} (позиция {pos + 1} '
                                f'в оставшихся комбинациях)')
                expl_s = '; '.join(expl)
                lines.append(f'{step_no}. **Клетка ({r},{c}) = {v}.** '
                             f'{expl_s}. Пересечение даёт единственное '
                             f'число — {v}.\n')
    lines.append(f'\n---\n\nИтого: {step_no} вынужденных ходов, '
                 f'{len(solved)} клеток из {len(cellruns)}. '
                 'Ни одного предположения, ни одного отката: каждая цифра '
                 'стояла на своём месте прежде, чем была записана.\n')
    open(out_path, 'w', encoding='utf-8').write('\n'.join(lines))
    return step_no, len(solved), len(cellruns)


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else 'puzzles/k1-first-skeleton.json'
    out = sys.argv[2] if len(sys.argv) > 2 else 'puzzles/walkthrough-k1.md'
    steps, s, t = walkthrough(src, out)
    print(f'{out}: {steps} forced steps, {s}/{t} cells')
