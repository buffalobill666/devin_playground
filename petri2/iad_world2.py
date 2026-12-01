"""iad_world.py — substrate-2 с IAD-условиями: генералист должен проигрывать.
# v2: яд ПРИСУТСТВУЕТ — чужой канал регенерирует в зонах.
# Фикс дефекта c11-9: в v1 regen=0, яд выкачивался и исчезал.

Разница с petri2.py — одна физика, всё остальное наследуется:

  Запад (x < W) и восток (x >= 2W) — РЕЗКИЕ зоны, не клин:
  чужой канал в зоне не беднее, а ЯДОВИТ — извлечение даёт
  отрицательный энергетический выход. Срединная полоса — убежище
  генералистов: оба канала нейтральны, но регенерация бедная.

  Это честная проверка парковочного вопроса substrate-2
  (analysis/substrate2-design.md §9): если даже когда генералисты
  умирают, специализация не растёт — ответ «архитектура»:
  непрерывный affinity не имеет точек бифуркации, нужны гены-модули.

Зарегистрированные исходы (ставки до запуска, verify-first):
  A. west_aff/east_aff расходятся > 0.15 и растут монотонно —
     механизм работал, мягкость мира была блокером;
  B. специализация шумовая, средина полна беженцев-генералистов —
     отбор слабее убежища: мир даёт отступление, а экология
     учит, что специализация рождается там, где отступать некуда;
  C. специализация шумовая, средина пуста, зоны держат популяцию
     генералистов, которые ПЛАТЯТ за токсин и выживают — физика
     недостаточно жестка либо таксис заводит их в яд снова;
  D. вымирание — переусердствовали; смягчить и записать негатив.

Токсичность: в западной зоне извлечение канала-1 (blue) даёт
energy -= take * TOXICITY (вместо += take); восток зеркален.
Геном не знает зон — приспособиться можно только affinity или
местом жизни. Таксис не чует яд — выбор места слепой, отбор
наказывает после. Это честная физика: яд не пахнет.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petri2
from petri2 import (Cell, World, SPOT_CAP, SPOT_REGEN, METABOLISM,
                    COPY_BASE, COPY_PER_GENE, MAX_EXTRACT)

TOXICITY = 1.0      # чужой канал: сколько энергии отнимает единица добычи
MID_REGEN = 0.12
POISON_REGEN = 0.25  # яд восполняется: фикс дефекта v1    # бедная регенерация средины (зоны: SPOT_REGEN=0.3)


class IadWorld2(World):
    def zone(self, x):
        third = self.size // 3
        if x < third:
            return -1      # west: green+, blue toxic
        if x >= 2 * third:
            return 1       # east: blue+, green toxic
        return 0           # middle band: both meh

    def step(self):
        rng = self.rng
        for c in self.cells:
            if not c.alive:
                continue
            c.age += 1
            spot = self.spots[c.y][c.x]
            zn = self.zone(c.x)
            got = 0.0
            chan_got = [0.0, 0.0]
            for rate, aff in c.harvests:
                for ch, w in ((0, 1.0 - aff), (1, aff)):
                    want = rate * w * w
                    take = min(want, spot[ch], max(0.0, MAX_EXTRACT - chan_got[ch]))
                    spot[ch] -= take
                    chan_got[ch] += take
                    # токсичность чужого канала в резкой зоне
                    if zn == -1 and ch == 1:
                        got -= take * TOXICITY
                    elif zn == 1 and ch == 0:
                        got -= take * TOXICITY
                    else:
                        got += take
            c.energy += got - METABOLISM
            if rng.random() < min(1.0, c.move_bias * 0.3):
                c.energy -= 0.8
                best, bestv = (c.x, c.y), -1.0
                meanaff = (sum(p * a for p, a in c.harvests) /
                           sum(p for p, a in c.harvests)) if c.harvests else 0.5
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = (c.x + dx) % self.size, (c.y + dy) % self.size
                    sp = self.spots[ny][nx]
                    v = sp[0] * (1.0 - meanaff) + sp[1] * meanaff + rng.random() * 5.0
                    if v > bestv:
                        bestv, best = v, (nx, ny)
                c.x, c.y = best
            if c.repro_threshold is not None and c.energy >= c.repro_threshold + COPY_BASE + COPY_PER_GENE * len(c.genes):
                cost = COPY_BASE + COPY_PER_GENE * len(c.genes)
                c.energy -= cost
                child_genes = petri2.mutate(c.genes, rng)
                self.cells.append(Cell(child_genes, cost * 0.5, c.x, c.y))
            if c.energy <= 0:
                c.alive = False
        # регенерация: резкие зоны богаты своим каналом, средина бедна обоими
        third = self.size // 3
        for y in range(self.size):
            for x in range(self.size):
                if x < third:
                    r0, r1 = SPOT_REGEN, POISON_REGEN
                elif x >= 2 * third:
                    r0, r1 = POISON_REGEN, SPOT_REGEN
                else:
                    r0 = r1 = MID_REGEN
                self.spots[y][x][0] = min(SPOT_CAP, self.spots[y][x][0] + r0)
                self.spots[y][x][1] = min(SPOT_CAP, self.spots[y][x][1] + r1)
        self.tick += 1

    def census(self):
        base = super().census()
        if base.get("alive", 0) == 0:
            return base
        alive = [c for c in self.cells if c.alive]
        # демография средины: кто живёт в убежище
        third = self.size // 3
        mid = [c for c in alive if third <= c.x < 2 * third]
        base["mid_share"] = round(len(mid) / len(alive), 3)
        westn = sum(1 for c in alive if c.x < third)
        eastn = sum(1 for c in alive if c.x >= 2 * third)
        base["west_share"] = round(westn / len(alive), 3)
        base["east_share"] = round(eastn / len(alive), 3)
        # spec_index: насколько клетка качает преимущественно один канал
        def spec(c):
            if not c.harvests:
                return 0.0
            den = sum(p for p, a in c.harvests)
            if den == 0:
                return 0.0
            maff = sum(p * a for p, a in c.harvests) / den
            return abs(maff - 0.5) * 2
        import statistics as st
        base["mean_spec"] = round(st.mean(spec(c) for c in alive), 3)
        return base


if __name__ == "__main__":
    ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    os.makedirs("runs", exist_ok=True)
    out = open(f"runs/iad2-s{seed}.csv", "w")
    keys = ("tick", "alive", "mean_genes", "max_genes", "harvesters",
            "reproducers", "degenerate", "west_aff", "east_aff",
            "silenced", "total_genes", "mid_share", "mean_spec",
            "west_share", "east_share")
    out.write(",".join(keys) + "\n")
    w = IadWorld2(seed=seed)
    w.seed_founders(6)
    for _ in range(ticks):
        w.step()
        if w.tick % 250 == 0:
            c = w.census()
            out.write(",".join(str(c.get(k, "")) for k in keys) + "\n")
            out.flush()
            print(f"t={w.tick} alive={c.get('alive')}", flush=True)
        if not any(c.alive for c in w.cells):
            print(f"EXTINCT at tick {w.tick}", flush=True)
            break
    out.close()
    print("final:", w.census(), flush=True)
