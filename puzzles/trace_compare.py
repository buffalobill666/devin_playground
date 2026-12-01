"""trace_compare.py — различимы ли следы дедукции и поиска?

Зарегистрированный эксперимент из ciphers/kakuro-crypto.md
(c11-11, нить proof-of-process): если структура процесса решения
какуро различна у «человеческого» цикла распространения и у
машинного поиска с откатом — у капчи рассуждения есть субстрат.
Если следы не различимы — нить умирает здесь, дёшево.

Честная оговорка заранее: оба решателя — машинный код. Но
propagation-цикл есть модель человеческого решения (именно так
люди решают какуро: кандидаты, пересечения, единственные), а
backtracking — модель машинной переборной сути. Вопрос эксперимента:
различаются ли СЛЕДЫ двух стратегий формально измеримо.

Дискриминаторы:
  - jumpiness: среднее евклидово расстояние между последовательно
    заполненными клетками (дедукция скачет за вынужденностью,
    поиск идёт системно);
  - monotonicity: доля шагов, увеличивающих число решённых
    (дедукция = 1.0 всегда; поиск с откатом < 1);
  - wave-parallelism: сколько клеток решается «одной волной»
    без новой информации (у поиска волн нет по построению).
"""
import json
import math
import sys

from deduce import combos, solve_propagation


def solve_backtrack(puzzle):
    """системный поиск row-major с откатом; след = порядок присвоений,
    включая снятия (backtrack-marks как отрицательные шаги)."""
    runs = puzzle['runs']
    cells = sorted(puzzle['cells'], key=lambda rc: (rc[0], rc[1]))
    # domain per cell from run-combos, без пропаганды — намеренно тупой перебор
    cellruns = {}
    for i, run in enumerate(runs):
        for pos, cell in enumerate(run['cells']):
            cellruns.setdefault(tuple(cell) if not isinstance(cell, tuple) else cell, []).append((i, pos))
    cells = [tuple(c) if not isinstance(c, tuple) else c for c in cells]
    cells = sorted(set(tuple(c) for run in runs for c in map(tuple, run['cells'])))

    assign = {}
    trace = []   # (cell, value, kind) kind in {'set','unset'}

    def consistent(cell, v):
        for ri, pos in cellruns[cell]:
            run = runs[ri]
            vals = []
            ok = True
            total = 0
            assigned = 0
            for p, cc in enumerate(map(tuple, run['cells'])):
                if cc == cell:
                    vals.append(v); total += v; assigned += 1
                elif cc in assign:
                    vals.append(assign[cc]); total += assign[cc]; assigned += 1
                else:
                    vals.append(None)
            if len([x for x in vals if x is not None]) != len(set(x for x in vals if x is not None)):
                return False
            if assigned == len(vals) and total != run['sum']:
                return False
            if total >= run['sum'] and assigned < len(vals):
                return False
            if total + 9 * (len(vals) - assigned) < run['sum']:
                return False
        return True

    order = cells
    def bt(idx):
        if idx == len(order):
            return True
        cell = order[idx]
        for v in range(1, 10):
            if consistent(cell, v):
                assign[cell] = v
                trace.append((cell, v, 'set'))
                if bt(idx + 1):
                    return True
                del assign[cell]
                trace.append((cell, v, 'unset'))
        return False

    bt(0)
    return trace


def metrics(trace_positions):
    """trace_positions: list of (r,c) in fill-order (set-events only)."""
    jumps = []
    for a, b in zip(trace_positions, trace_positions[1:]):
        jumps.append(math.dist(a, b))
    return {
        'mean_jump': round(sum(jumps) / len(jumps), 2) if jumps else 0,
        'fills': len(trace_positions),
    }



def normalize(puzzle):
    """json хранит клетки списками — приводим к кортежам везде."""
    out = {'runs': [], 'cells': []}
    for run in puzzle['runs']:
        out['runs'].append({'cells': [tuple(c) for c in run['cells']],
                            'sum': run['sum']})
    out['cells'] = sorted({c for run in out['runs'] for c in run['cells']})
    return out

def report(puzzle, name):
    puzzle = normalize(puzzle)
    import copy
    prop = solve_propagation(copy.deepcopy(puzzle))
    prop_positions = [tuple(c) for c, v in prop['order']]
    pm = metrics(prop_positions)

    bt_trace = solve_backtrack(puzzle)
    bt_sets = [tuple(c) for c, v, k in bt_trace if k == 'set']
    bt_unsets = sum(1 for t in bt_trace if t[2] == 'unset')
    bm = metrics(bt_sets)
    mono = 1.0 if not bt_unsets else round(
        len(bt_sets) / (len(bt_sets) + bt_unsets), 3)

    print(f'== {name}')
    print(f'  propagation: fills={pm["fills"]}/{prop["total"]} '
          f'coverage={prop["coverage"]:.2f} mean_jump={pm["mean_jump"]} mono=1.0 (по построению)')
    print(f'  backtrack:   fills={bm["fills"]} mean_jump={bm["mean_jump"]} '
          f'unsets={bt_unsets} mono={mono}')


if __name__ == '__main__':
    for path in sys.argv[1:] or ['k3-deep-chain.json', 'k2-quality-selected.json']:
        try:
            puzzle = json.load(open(path, encoding='utf-8'))
        except FileNotFoundError:
            print(f'{path}: нет файла'); continue
        report(puzzle, path)
