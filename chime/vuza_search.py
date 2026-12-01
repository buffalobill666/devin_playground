"""vuza_search.py — поиск канона Вузы перебором.

Vuza-канон: Zn = A ⊕ B (прямая сумма — каждый элемент единственным
суммой), причём ни A ни B не периодичны. Факторизации размеров:
n=72 — классика. Пары (|A|,|B|): (6,12),(8,9) и симметрии.
Стратегия: случайные рестарты — выбор A, вычисление допустимого B
жадно + проверка точного покрытия. numpy-векторизация, миллионы
попыток в минуту. Ограничение времени честное: 3 минуты — не
найдётся, записать негатив и взять плиточный канон попроще.
"""
import numpy as np
import time


def covers(A, B, n):
    """True если A⊕B = Zn точно (все суммы различны по mod n)"""
    sums = (np.array(A)[:, None] + np.array(B)[None, :]) % n
    vals, counts = np.unique(sums, return_counts=True)
    return len(vals) == n and counts.max() == 1


def periodic(S, n):
    """есть ли нетривиальный период p: S + p == S (mod n)"""
    s = set(S)
    for p in range(1, n):
        if {(x + p) % n for x in s} == s:
            return True
    return False


def search(n, sizes, seconds=170):
    rng = np.random.RandomState(42)
    t0 = time.time()
    tries = 0
    while time.time() - t0 < seconds:
        sa, sb = sizes
        A = sorted(rng.choice(n, sa, replace=False))
        tries += 1
        # B должно давать полное покрытие: перебираем случайные B
        for _ in range(200):
            B = sorted(rng.choice(n, sb, replace=False))
            tries += 1
            if covers(A, B, n):
                pa, pb = periodic(A, n), periodic(B, n)
                if not pa and not pb:
                    return A, B, tries
    return None, None, tries


if __name__ == '__main__':
    for sizes in ((6, 12), (8, 9)):
        A, B, tries = search(72, sizes)
        print(f'размеры {sizes}: попыток {tries},',
              f'найдено A={A} B={B}' if A else 'не найдено')
        if A:
            break
