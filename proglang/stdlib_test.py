"""stdlib_test.py — стандартная библиотека гоняется обоими бэкендами.

Дисциплина как у ядра: один и тот же исходник (stdlib.flk +
тестовая программа) исполняется tree-walk и VM, выводы должны
совпасть — и совпасть с ожиданием.
"""

import os
from flick import flick
from flickvm import flickvm

LIB = 'use "proglang/stdlib.flk"\n'

TEST = '''
let xs = map(fn(x) { return x * x }, [1, 2, 3, 4])
print xs[0]
print xs[3]
let ys = filter(fn(x) { return x % 2 == 0 }, xs)
print len(ys)
print sum(xs)
print reverse(xs)[0]
print min(xs)
print max(xs)
let d = dnew()
let _a = dset(d, "ka", 3)
let _b = dset(d, "mu", 7)
let _c = dset(d, "ka", 4)
print dhas(d, "ka")
print dhas(d, "no")
print dget(d, "ka", 0)
print dget(d, "no", 99)
print len(dkeys(d))
print wpick([["a", 1], ["b", 0]])
let x = 5
if x > 3 { print "then" } else { print "else" }
if x < 3 { print "then2" } else { print "else2" }
if x == 5 { print "noelse" }
let f = fn(n) {
    if n < 0 { return -n } else { return n }
    return 0
}
print f(-7)
print f(7)
'''

EXPECT = [1, 16, 2, 30, 16, 1, 16,
          1, 0, 4, 99, 2, 'a',
          'then', 'else2', 'noelse', 7, 7]

if __name__ == '__main__':
    src = LIB + TEST
    t, v = flick(src), flickvm(src)
    print('tree-walk:', t)
    print('stack-vm :', v)
    print('expect   :', EXPECT)
    ok = t == v == EXPECT
    print('VERDICT:', 'OK — stdlib portable' if ok else 'FAIL')
