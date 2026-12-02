"""senex5.py — жёсткая экономика: доход как лимитер.

Точный следующий ход из c12-04: «ниша должна менять ЛИМИТЕР, не
прайс-лист». В мягком мире лента зарабатывает 8-16 за цикл против
цены 8 — связывают слоты, доход свободен, и никакая ниша не видит
селекции. Здесь цена SPAWN поднята над одноцикловым заработком:
cost32 = 4 цикла честной работы, cost64 = граница жизнеспособности.

Механика — senex4 без изменений (импорт); меняется только cost.

Предсказания зарегистрированы до прогона:
  P1. cost32/opsplit и cost32/hetero сортируют: излишек чистоты
      над нулём перемешивания >> мягкого (+0.03..0.05) — ждём +0.1+
  P2. Морфологическая специализация: доминант PRINT-ниши несёт
      PRINT-плотность выше предковой 0.4, PUSH-ниши — PUSH выше
      0.4. В мягком мире этого не было — доход не был лимитером.
  P3. cost32/homo — НЕ сортирует сверх нуля: контроль геометрии
      в жёстком режиме обязан молчать, иначе «сортировка» есть
      артефакт разбиения в новом режиме.
  P4. cost64 — граница: вымирание или стагнация (рождений
      почти нет) в большинстве сидов. Закон дозы в экономике:
      разделение труда живёт в узкой полосе жёсткости.
"""
import statistics
from senex4 import run, purity  # noqa: F401 — purity для отчёта

SEEDS = (7, 8, 9)


def line(res):
    base = (f"{res['mode']:9} c{res['cost']:2} s{res['seed']} "
            f"prints {res['total_prints']:5} births {res['births']:4} "
            f"alive {res['alive_end']:3} gen {res['max_gen']:3} "
            f"purity {res.get('purity', 0):.3f} null {res.get('purity_null')}")
    if res['mode'] != 'panmixia':
        for n in ('rich', 'normal', 'nest'):
            st = res.get(n)
            if st:
                base += (f" | {n}: dom{st['dominant_n']} "
                         f"pr{st['dominant_print']} sp{st['dominant_spawn']} pu{st['dominant_push']}")
    return base


def patched_run(mode, cost, seed):
    res = run(mode, cost=cost, seed=seed)
    res['cost'] = cost
    return res


def batch(cost, modes):
    out = {}
    for mode in modes:
        rows = [patched_run(mode, cost, s) for s in SEEDS]
        out[(cost, mode)] = rows
        excess = [r['purity'] - (r['purity_null'] or 0) for r in rows if r['purity'] and r['purity_null']]
        ext = sum(1 for r in rows if r['extinct'])
        births = [r['births'] for r in rows]
        print(f"== cost{cost} {mode}: purity-excess {[round(e,3) for e in excess]} "
              f"extinct {ext}/3 births {births}")
    return out


if __name__ == '__main__':
    modes = ('homo', 'hetero', 'opsplit')
    print('=== контроль мягкого мира: cost8 (реплика c12-04) ===')
    batch(8, modes)
    print('=== жёсткий мир: cost32 — доход лимитер ===')
    batch(32, modes)
    print('=== граница: cost64 — закон дозы ===')
    batch(64, modes)
    print()
    print('=== детали cost32 ===')
    for mode in modes:
        for s in SEEDS:
            print(line(patched_run(mode, 32, s)))
    print('=== детали cost64 ===')
    for mode in modes:
        for s in SEEDS:
            print(line(patched_run(mode, 64, s)))
