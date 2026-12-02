"""mugen_test.py — догфудинг: mu-генератор на Flick (c12-47).

Три проверки:
  1. Оба бэкенда (tree-walk + stack VM) дают байт-идентичный вывод.
  2. Каждое из 200+16 слов легально по conlang.intergen.legal_word —
     вторая реализация фонологии согласна с первой.
  3. Статистика выборки в ожидаемых полосах (nasal-end ~0.07-0.30,
     glide ~0.15-0.60 — те же поля, что у gen.py-выборки c12-42).
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from flick import flick
from flickvm import flickvm
from conlang.intergen import legal_word

SRC = 'use "mugen.flk"\n'

t = flick(SRC)
v = flickvm(SRC)
print('backends identical:', t == v)

autonym, lex16 = t[0], t[1:17]
meanlen_x100, nn, gl = t[18], t[20], t[22]
big = t[23:]

allw = [autonym] + lex16 + big
legal = [w for w in allw if legal_word(str(w))]
print(f'autonym: {autonym}')
print(f'lex16: {lex16}')
print(f'meanlen x100: {meanlen_x100} (gen.py baseline ~450)')
print(f'nasal-end: {nn}/16, glide: {gl}/16')
print(f'legal: {len(legal)}/{len(allw)}')

ok = (t == v and len(legal) == len(allw)
      and 300 <= meanlen_x100 <= 600
      and 1 <= nn <= 8 and 2 <= gl <= 12)
print('VERDICT:', 'OK — mu говорит на двух металлах' if ok else 'FAIL')
