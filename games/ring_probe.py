"""Зонд: бессмертные deminer-партии — токены ползут по кольцу
или заперты в кармане? Меряем пройденную дистанцию."""
import random
from ring_sim import play, pol_deminer, RING


def play_traced(rng, maxrounds=500):
    tape = [None] * RING
    for i in range(4):
        tape[i] = 'C'
    tokens = [0, 0]
    rnd = 0
    travel = [0, 0]
    while tokens and rnd < maxrounds:
        rnd += 1
        alive = []
        for pos in tokens:
            cell = tape[pos]
            if cell == 'H':
                continue
            if cell == 'C':
                # deminer-политика
                best, score = 4, -1
                for d in (3, 4, 5):
                    t = tape[(pos + d) % RING]
                    s = {'H': 2, None: 1, 'C': 0}[t] * 10 + d
                    if s > score:
                        best, score = d, s
                target = (pos + best) % RING
                roll = rng.randint(1, 6)
                if roll == 6:
                    tape[target] = 'H'
                elif roll == 1:
                    pass
                else:
                    tape[target] = 'C'
                pos = (pos + 1) % RING
                travel[0] += 1
                alive.append(pos)
            else:
                steps = 0
                p = pos
                while steps < 4:
                    p = (p + 1) % RING
                    steps += 1
                    if tape[p] is not None:
                        break
                travel[0] += (p - pos) % RING
                pos = p
                alive.append(pos)
        tokens = alive
    return rnd, travel[0], sum(1 for c in tape if c == 'H')


rng = random.Random(7)
long_games = 0
for _ in range(30):
    rnd, trav, mines = play_traced(rng)
    if rnd >= 200:
        long_games += 1
        if long_games <= 8:
            print(f'rounds {rnd:4}  travel {trav:4} клеток ({trav/RING:.1f} колец)  mines-on-tape {mines}')
print(f'долгоживущих (200+): считаем из 30')
