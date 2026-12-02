"""Тюнинговый зонд: если перезапись мины сама дважды мутагенна
(два броска вместо одного — доза на деминера), возвращается ли
смертность, оставляя тактику живой?"""
import random
import statistics
from ring_sim import RING


def play_tuned(rng, double_exposure, maxrounds=500):
    tape = [None] * RING
    for i in range(4):
        tape[i] = 'C'
    tokens = [0, 0]
    rnd = 0
    while tokens and rnd < maxrounds:
        rnd += 1
        alive = []
        for pos in tokens:
            cell = tape[pos]
            if cell == 'H':
                continue
            if cell == 'C':
                best, score = 4, -1
                for d in (3, 4, 5):
                    t = tape[(pos + d) % RING]
                    s = {'H': 2, None: 1, 'C': 0}[t] * 10 + d
                    if s > score:
                        best, score = d, s
                target = (pos + best) % RING
                is_mine = tape[target] == 'H'
                rolls = 2 if (double_exposure and is_mine) else 1
                outcome = 'C'
                for _ in range(rolls):
                    r = rng.randint(1, 6)
                    if r == 6:
                        outcome = 'H'
                        break
                    if r == 1:
                        outcome = 'empty'
                if outcome == 'H':
                    tape[target] = 'H'
                elif outcome == 'C':
                    tape[target] = 'C'
                # empty — не пишем
                pos = (pos + 1) % RING
                alive.append(pos)
            else:
                steps, p = 0, pos
                while steps < 4:
                    p = (p + 1) % RING
                    steps += 1
                    if tape[p] is not None:
                        break
                alive.append(p)
        tokens = alive
    return rnd


def batch(de, n, seed):
    rng = random.Random(seed)
    res = sorted(play_tuned(rng, de) for _ in range(n))
    return res


for de, label in [(False, 'deminer базово'), (True, 'deminer двойная доза')]:
    res = batch(de, 3000, 3)
    immortals = sum(1 for r in res if r >= 500) / len(res)
    print(f'{label:22} mean {statistics.mean(res):6.1f}  median {statistics.median(res):4}  '
          f'p90 {res[int(len(res)*0.9)]:4}  immortal500 {immortals:.0%}')
