"""walkthrough2.py — v2 дидактического разбора: цепь видна как цепь.

Изменение против v1 одно и решающее: для каждого хода показываем
не состояние кандидатов, а их ИСТОРИЮ — как множество сужалось
и какими шагами. «Столбец допускал {1..7}; шаг 2 вычеркнул
1,2,5; шаг 5 вычеркнул 4,7 — осталось одно». Звено показывает
свои причины — цепь читается.

Механика: инструментируем фильтрацию комбинаций. Каждое событие
сужения логируется (клетка, позиция в прогоне, было/стало,
номер хода-виновника). При разборе хода для его клетки собираем
историю сужений по каждому пересекающему прогону.
"""
import json
import sys

from deduce import combos


def walkthrough2(puzzle_path, out_path):
    puzzle = json.load(open(puzzle_path))
    runs = []
    for run in puzzle['runs']:
        cells = [tuple(c) for c in run['cells']]
        horiz = len({c[0] for c in cells}) == 1
        r0, c0 = cells[0]
        runs.append({'cells': cells, 'sum': run['sum'],
                     'combos': combos(run['sum'], len(cells)),
                     'label': ('строка' if horiz else 'столбец') +
                              f' от ({r0+1},{c0+1}), сумма {run["sum"]} '
                              f'на {len(cells)} клетки'})
    cellruns = {}
    for i, run in enumerate(runs):
        for pos, cell in enumerate(run['cells']):
            cellruns.setdefault(cell, []).append((i, pos))

    # история сужений: {(cell, ri, pos): [(step, before, after), ...]}
    shrinklog = {}
    # стартовые множества
    startset = {}
    for cell, apps in cellruns.items():
        for ri, pos in apps:
            startset[(cell, ri, pos)] = {c[pos] for c in runs[ri]['combos']}

    solved = {}
    step_no = 0
    events = []  # (cell, v, wave)
    wave = 0
    while True:
        progress = False
        wave += 1
        batch = []
        for cell in sorted(cellruns):
            if cell in solved:
                continue
            poss = None
            for ri, pos in cellruns[cell]:
                vals = {c[pos] for c in runs[ri]['combos']}
                poss = vals if poss is None else poss & vals
            if len(poss) == 1:
                batch.append((cell, next(iter(poss))))
        if not batch:
            break
        for cell, v in batch:
            step_no += 1
            solved[cell] = v
            events.append((cell, v, wave, step_no))
            # фильтрация с логом сужений ВО ВСЕХ клетках затронутых прогонов
            for ri, pos in cellruns[cell]:
                run = runs[ri]
                before_combos = run['combos']
                after = [c for c in before_combos
                         if c[pos] == v and len(set(c)) == len(c)]
                # сужение в каждой позиции этого прогона
                for p2, cell2 in enumerate(run['cells']):
                    key = (cell2, ri, p2)
                    old_vals = {c[p2] for c in before_combos}
                    new_vals = {c[p2] for c in after}
                    if new_vals != old_vals:
                        shrinklog.setdefault(key, []).append(
                            (step_no, set(old_vals), set(new_vals)))
                run['combos'] = after
            progress = True
        if not progress:
            break

    lines = ['# Разбор решения v2: цепь вынужденности\n',
             'Отличие от первой версии: каждый ход показывает не только '
             'пересечение, но и КАК сужались множества — какими шагами. '
             'Читая шаг, вы видите его долг перед предыдущими.\n']

    def fmt(s):
        return '{' + ','.join(str(x) for x in sorted(s)) + '}'

    def history_str(cell, ri, pos, cur):
        key = (cell, ri, pos)
        parts = [f'в начале {fmt(startset[key])}']
        for st, before, after in shrinklog.get(key, []):
            if st == cur:
                continue
            gone = before - after
            gone_s = ','.join(str(x) for x in sorted(gone))
            parts.append(f'шаг {st} вычеркнул {gone_s} → {fmt(after)}')
        return '; '.join(parts)

    for cell, v, w, st in events:
        r, c = cell[0] + 1, cell[1] + 1
        expl = []
        for ri, pos in cellruns[cell]:
            run = runs[ri]
            expl.append(f'{run["label"]}: {history_str(cell, ri, pos, st)}')
        lines.append(f'{st}. **({r},{c}) = {v}** (волна {w}). ' +
                     '; '.join(expl) +
                     f'. Пересечение обоих прогонов — единственное: {v}.\n')

    lines.append(f'---\n{step_no} вынужденных ходов, {len(solved)}/'
                 f'{len(cellruns)} клеток. Цепь полна: каждое звено '
                 'показывает, чем оно обязано предыдущим.\n')
    open(out_path, 'w', encoding='utf-8').write('\n'.join(lines))
    return step_no


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else 'puzzles/k1-first-skeleton.json'
    out = sys.argv[2] if len(sys.argv) > 2 else 'puzzles/walkthrough2-k1.md'
    print(f'{out}: {walkthrough2(src, out)} steps')
