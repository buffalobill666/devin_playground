"""senex4.py — ниши: r-отбор — закон или артефакт одной ёмкости?

Следующий ход нити (записан в c12-02): senex3 показал r-отбор на
фронте ОДНОЙ ёмкости — доминант дрейфует к SPAWN-плотности
(0.10-0.15 vs 0.05 предка), приз — слот, не работа. Вопрос:
универсален ли этот отбор, или он артефакт единого POP_CAP?

Формализация из скана c12-04 (bioRxiv 002378v1, Boza/Sanjuán):
ёмкость генотипа = интринсик + доля γ общей. Общая K (мой
POP_CAP, γ→1) даёт ЧИСТЫЙ r-отбор на скорость роста; интринсик-K
— отбор на рост ёмкости (K-признаки). Ниши — промежуточное γ:
ёмкость локальна по нишам, гены общие.

Механика senex3 сохранена целиком (лента, hp, ops, валюта).
Новое — только структура мира:
  3 ниши, суммарная ёмкость та же (14+13+13=40). У особи —
  наследуемое поле niche; ребёнок берёт нишу родителя с
  вероятностью 1-MIG, иначе случайную (миграция). Ниша полна —
  SPAWN сгорает (строгое местное ограничение).
Экономика ниши (режим hetero):
  niche0 «богатая»: PRINT платит ×2 валюты
  niche1 «обычная»: ×1
  niche2 «гнездовая»: цена SPAWN вдвое ниже
Режимы: panmixia (контроль senex3), homo (3 одинаковых ниши —
структура без различия), hetero (различие без изменения суммы).

Предсказания зарегистрированы до прогона:
  P1. homo воспроизводит panmixia по подписи: SPAWN-дрейф вверх
      во всех нишах, сортировки сверх фаундер-шума нет.
      (Контроль геометрии: само разбиение не лечит r-отбор.)
  P2. hetero даёт сортировку: чистота ниши (доля доминанта внутри
      ниши) выше глобальной доли доминанта; доминанты ниш различны.
  P3. Направление различается по нише: гнездовая — максимум
      SPAWN-плотности доминанта; богатая — доминант держит
      PRINT-плотность (локальная K-стратегия: слот богат работой,
      не рождением). Предсказанный паттерн — разделение труда по
      местообитанию: ниша-производитель + ниша-инкубатор.
  P4. Эксплойт-страж: при n≈13/ниша сортировку может имитировать
      фаундер-эффект. Контроль — перемешивание меток ниши на тех
      же геномах: если чистота при перемешанных метках не падает,
      «сортировка» была шумом разбиения. 3 сида на режим.

Результат первых плеч (см. history c12-04): P1 да, P3 нет —
экономика ниши меняет ЦЕНУ в общем валютном цикле, не физику.
Гипотеза-механизм проверяется режимом opsplit: ниши платят за
РАЗНЫЕ ops — niche0 за PRINT, niche1 за RENEW, niche2 за PUSH.
Предсказания до прогона:
  P5a. opsplit сортирует сильнее hetero — разрыв purity над
      нулём больше, чем в плече цен.
  P5b. Морфологическая сортировка: доминант niche2 имеет
      PUSH-плотность >> предковой 0.4 (push-специалист — лента,
      которой в других нишах нечем платить); niche1 — подъём
      RENEW-плотности. Морфологию метки не подделают.
  P5c. Если и тут нет сортировки — механизм неверно понят и
      нить нужно переформулировать снова.
"""

import random
from collections import Counter

LIFE = 4
CAPS = (14, 13, 13)          # сумма = POP_CAP senex3
PANMIX_CAP = 40
HORIZON = 400
ALPHABET = ('PUSH', 'PRINT', 'RENEW', 'SPAWN', 'JMP', 'NOP')
MIG = 0.05                   # вероятность ребёнку взять другую нишу

# экономика ниши: {'pay': {оп: валюта за исполнение}, 'spawn': множитель цены}
ECON_HOMO = tuple({'pay': {'PRINT': 1}, 'spawn': 1.0} for _ in range(3))
ECON_HETERO = ({'pay': {'PRINT': 2}, 'spawn': 1.0},
               {'pay': {'PRINT': 1}, 'spawn': 1.0},
               {'pay': {'PRINT': 1}, 'spawn': 0.5})
ECON_STARK = ({'pay': {'PRINT': 4}, 'spawn': 1.0},
              {'pay': {'PRINT': 1}, 'spawn': 1.0},
              {'pay': {'PRINT': 1}, 'spawn': 0.25})
ECON_OPSPLIT = ({'pay': {'PRINT': 1}, 'spawn': 1.0},
                {'pay': {'RENEW': 1}, 'spawn': 1.0},
                {'pay': {'PUSH': 1}, 'spawn': 1.0})
NICHE_NAMES = ('rich', 'normal', 'nest')


def worker_tape():
    body = []
    for _ in range(8):
        body.append(('PUSH', 1))
        body.append(('PRINT', None))
    for _ in range(2):
        body.append(('RENEW', 'self'))
    body.append(('SPAWN', None))
    body.append(('JMP', 0))
    return body


def tape_sig(tape):
    return tuple(c[0] for c in tape)


def purity(alive):
    """взвешенная чистота: доля ниши-доминанта в каждой ниши,
    усреднённая по живым."""
    by_niche = {}
    for p in alive:
        by_niche.setdefault(p['niche'], []).append(p['sig'])
    acc = 0.0
    for sigs in by_niche.values():
        acc += Counter(sigs).most_common(1)[0][1]
    return acc / max(1, len(alive))


def niche_stats(progs, niche, cost):
    here = [p for p in progs if p['alive'] and p['niche'] == niche]
    sigs = Counter(p['sig'] for p in here)
    dom_sig, dom_n = (sigs.most_common(1)[0] if sigs else ((), 0))
    return {'alive': len(here), 'genotypes': len(sigs),
            'dominant_n': dom_n,
            'dominant_print': round(dom_sig.count('PRINT') / max(1, len(dom_sig)), 3),
            'dominant_spawn': round(dom_sig.count('SPAWN') / max(1, len(dom_sig)), 3),
            'dominant_push': round(dom_sig.count('PUSH') / max(1, len(dom_sig)), 3),
            'dominant_renew': round(dom_sig.count('RENEW') / max(1, len(dom_sig)), 3),
            'prints': sum(p['prints'] for p in here)}


def run(mode, cost=8, mu=0.05, seed=None, horizon=HORIZON,
        econ=None, mig=MIG):
    rng = random.Random(seed)
    n_niches = 1 if mode == 'panmixia' else 3
    if econ is None:
        econ = {'hetero': ECON_HETERO,
                'opsplit': ECON_OPSPLIT}.get(mode, ECON_HOMO)

    progs = []
    for i in range(3):
        niche = 0 if n_niches == 1 else i
        tape = [[op, arg, LIFE] for op, arg in worker_tape()]
        progs.append({'tape': tape, 'ip': 0, 'currency': 0,
                      'prints': 0, 'alive': True, 'gen': 0,
                      'niche': niche, 'sig': tape_sig(tape)})
    ancestor_sig = progs[0]['sig']

    births = switches = 0
    tick = 0
    while tick < horizon:
        tick += 1
        alive = [p for p in progs if p['alive']]
        if not alive:
            break
        for p in alive:
            tape = p['tape']
            if not (0 <= p['ip'] < len(tape)):
                p['ip'] = 0
            op, arg, hp = tape[p['ip']]
            idx = p['ip']
            p['ip'] += 1
            if hp <= 0:
                if all(c[2] <= 0 for c in tape if c[0] != 'JMP'):
                    p['alive'] = False
                continue
            tape[idx][2] -= 1
            if op == 'PUSH':
                p['currency'] += econ[p['niche']]['pay'].get('PUSH', 0)
            elif op == 'PRINT':
                p['prints'] += 1
                p['currency'] += econ[p['niche']]['pay'].get('PRINT', 0)
            elif op == 'RENEW':
                p['currency'] += econ[p['niche']]['pay'].get('RENEW', 0)
                for c in tape:
                    if c[2] < LIFE and c[0] in ('PUSH', 'PRINT'):
                        c[2] = min(LIFE, c[2] + 2)
                        break
            elif op == 'SPAWN':
                target = p['niche']
                if n_niches > 1 and rng.random() < mig:
                    target = rng.randrange(n_niches)
                price = cost * econ[p['niche']]['spawn']
                cap = PANMIX_CAP if n_niches == 1 else CAPS[target]
                n_here = sum(1 for q in progs
                             if q['alive'] and (n_niches == 1
                                                or q['niche'] == target))
                if p['currency'] >= price and n_here < cap:
                    p['currency'] -= price
                    tape_c = [[c[0], c[1], LIFE] for c in tape]
                    for c in tape_c:
                        if rng.random() < mu:
                            c[0] = rng.choice(ALPHABET)
                            c[1] = 'self' if c[0] == 'RENEW' else None
                    child = {'tape': tape_c, 'ip': 0, 'currency': 0,
                             'prints': 0, 'alive': True,
                             'gen': p['gen'] + 1, 'niche': target,
                             'sig': tape_sig(tape_c)}
                    progs.append(child)
                    births += 1
                    if target != p['niche']:
                        switches += 1
            elif op == 'JMP':
                p['ip'] = 0
            elif op == 'NOP':
                pass

    alive_end = [p for p in progs if p['alive']]
    # контроль P4: та же популяция, метки ниши перемешаны —
    # чистота при перемешивании = нулевой уровень «сортировки»
    if n_niches > 1 and len(alive_end) > 1:
        shuffled = [dict(p) for p in alive_end]
        labels = [p['niche'] for p in shuffled]
        rng.shuffle(labels)
        for p, n in zip(shuffled, labels):
            p['niche'] = n
        purity_null = round(purity(shuffled), 3)
    else:
        purity_null = None

    res = {'mode': mode, 'seed': seed,
           'total_prints': sum(p['prints'] for p in progs),
           'births': births, 'niche_switches': switches,
           'alive_end': len(alive_end),
           'max_gen': max(p['gen'] for p in progs),
           'prints_per_prog': round(sum(p['prints'] for p in progs)
                                    / max(1, len(progs)), 1),
           'extinct': not alive_end,
           'genotypes_end': len(Counter(p['sig'] for p in alive_end)),
           'purity': round(purity(alive_end), 3),
           'purity_null': purity_null}
    if n_niches > 1:
        for n in range(3):
            res[NICHE_NAMES[n]] = niche_stats(progs, n, cost)
    else:
        sigs = Counter(p['sig'] for p in alive_end)
        dom_sig = sigs.most_common(1)[0][0] if sigs else ancestor_sig
        res['dominant_spawn'] = round(dom_sig.count('SPAWN') / len(dom_sig), 3)
        res['dominant_print'] = round(dom_sig.count('PRINT') / len(dom_sig), 3)
    res['ancestor_spawn'] = round(ancestor_sig.count('SPAWN') / len(ancestor_sig), 3)
    res['ancestor_print'] = round(ancestor_sig.count('PRINT') / len(ancestor_sig), 3)
    return res


if __name__ == '__main__':
    print('--- panmixia (контроль c12-02) ---')
    for s in (7, 8, 9):
        print(run('panmixia', seed=s))
    print('--- homo: три одинаковые ниши ---')
    for s in (7, 8, 9):
        print(run('homo', seed=s))
    print('--- hetero: rich / normal / nest ---')
    for s in (7, 8, 9):
        print(run('hetero', seed=s))
    print('--- stark: контраст x4/x0.25, MIG=0 — граница эффекта ---')
    for s in (7, 8, 9):
        print(run('hetero', seed=s, econ=ECON_STARK, mig=0.0))
    print('--- opsplit: разная физика дохода PRINT/RENEW/PUSH ---')
    for s in (7, 8, 9):
        print(run('opsplit', seed=s))
