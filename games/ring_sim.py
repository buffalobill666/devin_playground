"""ring_sim.py — симуляционный плейтест RING.

Проверяет: (1) распределение выживания по написанным правилам,
(2) есть ли в игре агентство — сравнение политик дистанции
копирования. Двусмысленности правил (записаны в журнал):
- пустая копия (1 на кубике) = ничего не пишется, цель хранит старое
- скольжение: сдвигаемся до письма или max 4; если за 4 не
  встретили — ход потерян, но сдвиг всё равно происходит
"""
import random
import statistics

RING = 40


def play(policy, rng, maxrounds=500):
    tape = [None] * RING
    for i in range(4):
        tape[i] = 'C'
    tokens = [0, 0]  # оба контекста на клетке 1
    rnd = 0
    while tokens and rnd < maxrounds:
        rnd += 1
        alive = []
        for pos in tokens:
            cell = tape[pos]
            if cell == 'H':
                continue  # смерть: фишка снимается, в alive не входит
            if cell == 'C':
                dist = policy(pos, tape, rng)
                target = (pos + dist) % RING
                roll = rng.randint(1, 6)
                if roll == 6:
                    tape[target] = 'H'
                elif roll == 1:
                    pass  # пустая копия — ничего не пишется
                else:
                    tape[target] = 'C'
                pos = (pos + 1) % RING
                # шагнули — если наступили на мину, смерть наступит
                # следующим ходом (правила: исполняем клетку в начале)
                alive.append(pos)
            else:
                # пусто: скольжение до письма, максимум 4
                steps = 0
                p = pos
                while steps < 4:
                    p = (p + 1) % RING
                    steps += 1
                    if tape[p] is not None:
                        break
                pos = p  # сдвиг происходит в любом случае
                alive.append(pos)
        tokens = alive
    return rnd


def pol_fixed(d):
    return lambda pos, tape, rng: d


def pol_random(pos, tape, rng):
    return rng.choice([3, 4, 5])


def pol_deminer(pos, tape, rng):
    # тактик: предпочитает писать на мину (стирает её), затем дальше
    best, score = 4, -1
    for d in (3, 4, 5):
        t = tape[(pos + d) % RING]
        s = {'H': 2, None: 1, 'C': 0}[t] * 10 + d  # мины важнее дальности
        if s > score:
            best, score = d, s
    return best


def batch(policy, n, seed):
    rng = random.Random(seed)
    res = [play(policy, rng) for _ in range(n)]
    return res


def report(name, res):
    res = sorted(res)
    print(f'{name:12} mean {statistics.mean(res):6.1f}  median {statistics.median(res):4}  '
          f'min {res[0]:3}  p90 {res[int(len(res)*0.9)]:4}  max {res[-1]:4}')


if __name__ == '__main__':
    N = 5000
    print(f'--- {N} партий на политику, соло, кольцо 40')
    report('fixed3', batch(pol_fixed(3), N, 1))
    report('fixed4(rules)', batch(pol_fixed(4), N, 1))
    report('fixed5', batch(pol_fixed(5), N, 1))
    report('random345', batch(pol_random, N, 1))
    report('deminer', batch(pol_deminer, N, 1))
