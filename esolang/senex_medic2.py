"""senex_medic2.py — экономика заботы в умирающем мире.

Нить хозяина (ME.md): медики/починка за валюту исполненных
инструкций. Теорема SENEX запрещает вечную жизнь — но вопрос
экономики не про выживание, а про ВЫРАБОТКУ: что даёт больше
суммарной работы до смерти популяции?

Два режима на одном физическом законе:
  А. Автаркия: каждая программа чинит только себя (RENEW self);
  Б. Медицина: программы-медики не печатают вовсе — их работа
     починка чужих клеток; рабочие платят им единицами выработки.

Предсказания зарегистрированы до прогона:
  1. Если выработка Б > А — разделение труда возникает из
     чистой смертности: забота как специализация есть закон
     умирающего мира, не культурная норма;
  2. Если равны — медицина перераспределение, не производство;
  3. Если Б < А — накладные расходы кооперации едят выигрыш:
     умирающий мир выбирает автаркию.

Механика: все программы разделяют scheduler round-robin.
PRINT производит 1 единицу валюты владельцу. В режиме Б рабочие
не имеют RENEW вовсе — они ЗАВИСИМЫ от медика (полная
специализация, крайний случай). Медик тратит валюту не может —
его оплата есть условие исполнения его RENEW: он чинит только
если у пациента есть чем платить (1 валюта за починку).
"""

LIFE = 4
CAP = 20000


def make_cell(op, arg, life=LIFE):
    return [op, arg, life]


def worker_tape(self_repair):
    """рабочая программа: цикл print-производства.
    если self_repair — в цикл встроено самолечение (тратит шаги)."""
    src = []
    src.append(('PUSH', 1))
    tape = []
    # цикл: печатать 8 раз, потом (в авторкии) ремонт себя
    body = []
    for _ in range(8):
        body.append(('PUSH', 1))
        body.append(('PRINT', None))
    if self_repair:
        # самолечение: чинит собственные клетки — дорого, медленно
        for _ in range(4):
            body.append(('RENEW', 'self'))
    body.append(('JMP', 0))
    return body


def medic_tape():
    """медик: цикл чинить пациентов по очереди (внешние адреса)."""
    return [('RENEW', 'patient0'), ('RENEW', 'patient1'),
            ('RENEW', 'patient2'), ('JMP', 0)]


def run_population(mode, life=LIFE, cap=CAP):
    """режим 'autarky' или 'medic'. Возвращает статистику."""
    # собираем ленты в единое адресное пространство — упрощение:
    # каждая программа — отдельная лента с собственным ip.
    progs = []
    if mode == 'autarky':
        for _ in range(3):
            tape = [[op, arg, life] for op, arg in worker_tape(True)]
            progs.append({'tape': tape, 'ip': 0, 'currency': 0,
                          'prints': 0, 'role': 'worker', 'alive': True})
    else:
        for i in range(3):
            tape = [[op, arg, life] for op, arg in worker_tape(False)]
            progs.append({'tape': tape, 'ip': 0, 'currency': 0,
                          'prints': 0, 'role': 'worker', 'alive': True,
                          'pid': i})
        tape = [[op, arg, life] for op, arg in medic_tape()]
        progs.append({'tape': tape, 'ip': 0, 'currency': 0,
                      'prints': 0, 'role': 'medic', 'alive': True})
    workers = [p for p in progs if p['role'] == 'worker']
    medic = next((p for p in progs if p['role'] == 'medic'), None)

    steps = 0
    tick = 0
    while steps < cap:
        tick += 1
        active = False
        for p in progs:
            if not p['alive']:
                continue
            tape = p['tape']
            if not (0 <= p['ip'] < len(tape)):
                p['ip'] = 0
            op, arg, hp = tape[p['ip']]
            idx = p['ip']
            p['ip'] += 1
            if hp <= 0:
                # клетка мертва — NOP; проверка вымирания программы
                if all(c[2] <= 0 for c in tape if c[0] != 'JMP'):
                    p['alive'] = False
                continue
            tape[idx][2] -= 1
            steps += 1
            active = True
            if op == 'PUSH':
                pass
            elif op == 'PRINT':
                p['prints'] += 1
                p['currency'] += 1
            elif op == 'RENEW':
                if arg == 'self':
                    # авторкия: чинит случайную свою клетку цикла
                    for c in tape:
                        if c[2] < life and c[0] in ('PUSH', 'PRINT'):
                            c[2] = min(life, c[2] + 2)
                            break
                elif medic and p is medic:
                    # медицинская экономика: пациент платит 1
                    pi = int(arg[-1])
                    patient = workers[pi] if pi < len(workers) else None
                    if patient and patient['alive'] and patient['currency'] >= 1:
                        healed = False
                        for c in patient['tape']:
                            if c[2] < life and c[0] in ('PUSH', 'PRINT'):
                                c[2] = min(life, c[2] + 2)
                                healed = True
                                break
                        if healed:
                            patient['currency'] -= 1
                            medic['currency'] += 1
                    elif patient and patient['alive'] and patient['currency'] < 1:
                        pass  # бедность: медик работает впустую — шаг сгорел

            elif op == 'JMP':
                p['ip'] = 0
            if p.get('role') == 'medic' and p['currency'] >= 2:
                # замкнутая экономика: медик покупает продление себе
                for c in tape:
                    if c[2] < life and c[0] == 'RENEW':
                        c[2] = min(life, c[2] + 2)
                        p['currency'] -= 2
                        break
        if not any(p['alive'] for p in progs):
            break
        if not active and mode == 'autarky':
            break
        if medic and not medic['alive'] and mode == 'medic':
            # после смерти медика рабочие обречены — досчитываем
            pass
    total_prints = sum(p['prints'] for p in progs)
    return {'mode': mode, 'steps': steps,
            'total_prints': total_prints,
            'prints_per_worker': [p['prints'] for p in workers],
            'medic_surplus': medic['currency'] if medic else 0,
            'worker_alive_end': sum(1 for p in workers if p['alive'])}


if __name__ == '__main__':
    for mode in ('autarky', 'medic'):
        print(run_population(mode))
