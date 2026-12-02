"""senex3.py — репродукция в умирающем мире.

Поправка хозяина (c11-post): планомерное вымирание программ —
НОРМАЛЬНО. Важно не избегать смерти, а иметь механизм
восполнения: дочерние программы. Смерть без рождения — экономика
вымирания (показано в senex_medic2), смерть с рождением —
жизненный цикл. Филогенез внутри онтогенеза: программа теперь
не лента, а ЛИНИЯ процессов; доминантные особи ведут её эволюцию.

Онтологический сдвиг меры: fitness не выживание особи, а
суммарная выработка ЛИНИИ за фиксированный горизонт.

Механика: та же клеточная смертность (каждая клетка ленты имеет
hp=LIFE, исполнение жжёт 1 hp, мёртвая клетка = NOP). Новый оп:
  SPAWN — родитель платит CURRENCY_COST валюты, ребёнок = копия
  ленты с hp=LIFE (рождение омолаживает: родитель стар, дитя
  молодо — линия остаётся молодой, особи стареют).
  Не может платить / нет места (POP_CAP) — шаг сгорел.
Режим mut: при копировании каждая клетка мутирует с вероятностью
MU в случайный оп алфавита — ветки развиваются, ненужные
деградируют через отбор.

Предсказания зарегистрированы до прогона:
  1. Fertile > sterile по суммарной выработке за горизонт T:
     оборот поколений бьёт долголетие особи.
  2. Существует порог цены C*: выше него fertile вырождается в
     стерильность (рождение недоступно = рождения нет).
  3. В mut-режиме линия дрейфует; проверяем НАПРАВЛЕНИЕ:
     отбор к производительности (больше PRINT-плотности у
     доминантного генотипа) или к спаму SPAWN (рак линии —
     оборот без выработки). Валютная цена — страж против
     спам-рака: лента из одних SPAWN не может платить и гибнет.
  4. Эксплойт-вопрос: высокая выработка fertile может быть
     трюком численности (больше ртов = больше принтов).
     Контроль: выработка НА РОЖДЁННУЮ ОСОБЬ должна остаться
     честной — линия обязана не плодить дармоедов.
"""

import random
from collections import Counter

LIFE = 4
POP_CAP = 40
HORIZON = 400          # тиков round-robin — фикс для всех режимов
ALPHABET = ('PUSH', 'PRINT', 'RENEW', 'SPAWN', 'JMP', 'NOP')


def worker_tape(fertile):
    """рабочая лента: цикл производства + самолечение (+ SPAWN)."""
    body = []
    for _ in range(8):
        body.append(('PUSH', 1))
        body.append(('PRINT', None))
    for _ in range(2):
        body.append(('RENEW', 'self'))
    if fertile:
        body.append(('SPAWN', None))
    body.append(('JMP', 0))
    return body


def tape_sig(tape):
    return tuple(c[0] for c in tape)


def op_density(sig, op):
    return sig.count(op) / len(sig)


def spawn(progs, parent, mutate, mu, rng):
    child_tape = [[c[0], c[1], LIFE] for c in parent['tape']]
    if mutate:
        for c in child_tape:
            if rng.random() < mu:
                c[0] = rng.choice(ALPHABET)
                c[1] = 'self' if c[0] == 'RENEW' else None
    child = {'tape': child_tape, 'ip': 0, 'currency': 0,
             'prints': 0, 'role': 'worker', 'alive': True,
             'gen': parent.get('gen', 0) + 1,
             'sig': tape_sig(child_tape)}
    progs.append(child)
    return child


def run(mode, cost=8, mu=0.0, seed=None, horizon=HORIZON):
    """mode: 'sterile' | 'fertile' | 'mut'. Возвращает статистику."""
    rng = random.Random(seed)
    fertile = mode in ('fertile', 'mut')
    progs = []
    for _ in range(3):
        tape = [[op, arg, LIFE] for op, arg in worker_tape(fertile)]
        progs.append({'tape': tape, 'ip': 0, 'currency': 0,
                      'prints': 0, 'role': 'worker', 'alive': True,
                      'gen': 0, 'sig': tape_sig(tape)})
    ancestor_sig = progs[0]['sig']

    births = 0
    failed_spawns = 0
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
                pass
            elif op == 'PRINT':
                p['prints'] += 1
                p['currency'] += 1
            elif op == 'RENEW':
                for c in tape:
                    if c[2] < LIFE and c[0] in ('PUSH', 'PRINT'):
                        c[2] = min(LIFE, c[2] + 2)
                        break
            elif op == 'SPAWN':
                n_alive = sum(1 for q in progs if q['alive'])
                if p['currency'] >= cost and n_alive < POP_CAP:
                    p['currency'] -= cost
                    spawn(progs, p, mode == 'mut', mu, rng)
                    births += 1
                else:
                    failed_spawns += 1
            elif op == 'JMP':
                p['ip'] = 0
            elif op == 'NOP':
                pass

    total_prints = sum(p['prints'] for p in progs)
    alive_end = [p for p in progs if p['alive']]
    sigs = Counter(p['sig'] for p in alive_end)
    dominant_sig, dominant_n = (sigs.most_common(1)[0]
                                if sigs else (ancestor_sig, 0))
    return {'mode': mode, 'cost': cost, 'mu': mu, 'seed': seed,
            'total_prints': total_prints,
            'births': births, 'failed_spawns': failed_spawns,
            'programs_ever': len(progs),
            'alive_end': len(alive_end),
            'max_gen': max(p.get('gen', 0) for p in progs),
            'prints_per_birth': round(total_prints / max(1, len(progs)), 1),
            'extinct': not alive_end,
            'genotypes_end': len(sigs),
            'dominant_n': dominant_n,
            'dominant_print_density':
                round(op_density(dominant_sig, 'PRINT'), 3),
            'dominant_spawn_density':
                round(op_density(dominant_sig, 'SPAWN'), 3),
            'ancestor_print_density':
                round(op_density(ancestor_sig, 'PRINT'), 3),
            'ancestor_spawn_density':
                round(op_density(ancestor_sig, 'SPAWN'), 3),
            'prints_alive_end': sum(p['prints'] for p in alive_end),
            'dominant_changed': dominant_sig != ancestor_sig}


if __name__ == '__main__':
    print('--- sterile (база: смерть без рождения) ---')
    print(run('sterile'))
    print('--- fertile: развёртка цены рождения ---')
    for c in (2, 4, 8, 16, 32):
        print(run('fertile', cost=c))
    print('--- mut (филогенез: ветки + деградация), 3 сида ---')
    for s in (7, 8, 9):
        print(run('mut', cost=8, mu=0.05, seed=s))
