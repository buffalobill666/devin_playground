"""intergen.py — слово как пересечение двух моделей (c12-42).

Семя из скана (Logopoeist): генерация слева-направо, где
инкрементальный парсер держит ВСЕ легальные частичные разборы,
а n-gram — контекстную вероятность; следующий звук — из
ПЕРЕСЕЧЕНИЯ. Ограничение не фильтрует постфактум — оно в
выборе на каждом шаге.

Для mu это не игрушка: после гласной носовой ДВОСМЫСЛЕН —
онсет следующего слога ИЛИ выход текущего (san.u vs san.ka).
Разбор решается следующим символом; до него обе ветви живы.
FSM ниже — честное множество живых состояний, не «счастливый
путь»:

  S  (старт):    emit C        -> {ON}
  ON (нужна V):  emit V        -> {V1}
  V1 (после V):  emit C*       -> {ON}
                 emit носовой  -> {ON, CO}   <- двоесмыслие
                 emit END      -> accept
  CO (после N):  emit C*       -> {ON}
                 emit носовой  -> {ON, CO}
                 emit END      -> accept (финальный носовой
                                      легален: pokajin, -in)

legal(live) = объединение продолжений живых ветвей.
Три голоса на сравнении: gen.py (правила+веса), reject
(тот же n-gram, отбраковка неправильных слов), intersect
(n-gram, суженный на legal(live) каждый шаг).
Вопрос эксперимента: МЕСТО ограничения меняет голос?
"""
import re
import random
from collections import Counter, defaultdict
from pathlib import Path

CONS = set('ptkmsnlrwj')          # j — легальный символ (глайд)
VOWELS = set('aeiou')
NASAL = set('mn')
END = '$'

# ---------- FSM: множество живых разборов ----------

def live_after(live, sym):
    """Новое множество разборов после emit sym (или None->мертво)."""
    out = set()
    for st in live:
        if st == 'S' and sym in CONS:
            out.add('ON')
        elif st == 'ON' and sym in VOWELS:
            out.add('V1')
        elif st == 'V1' and sym in CONS:
            out.add('ON')
            if sym in NASAL:
                out.add('CO')
        elif st == 'CO' and sym in CONS:
            out.add('ON')
            if sym in NASAL:
                out.add('CO')
    return out


def legal_next(live):
    """Символы, продолжающие хотя бы один живой разбор."""
    ok = set()
    for st in live:
        if st == 'S' or st == 'CO':
            ok |= CONS
        elif st == 'ON':
            ok |= VOWELS
        elif st == 'V1':
            ok |= CONS
            ok.add(END)
    if 'CO' in live:
        ok.add(END)                    # слово может кончиться носовым
    return ok


def legal_word(w):
    live = {'S'}
    for ch in w:
        live = live_after(live, ch)
        if not live:
            return False
    return bool({'V1', 'CO'} & live)

# ---------- корпус: аттестованные слова mu ----------

def harvest():
    pat = re.compile(r"[ptkmsnlrwjaeiou]{2,}")
    toks = Counter()
    for md in Path(__file__).parent.glob('*.md'):
        for m in pat.findall(md.read_text(encoding='utf-8').lower()):
            if legal_word(m):
                toks[m] += 1
    return toks

# ---------- n-gram с интерполяцией ----------

class NGram:
    def __init__(self, words, alpha=0.15):
        self.tri = defaultdict(Counter)
        self.bi = defaultdict(Counter)
        self.uni = Counter()
        for w, c in words.items():
            s = '^^' + w + END
            for i in range(2, len(s)):
                self.tri[(s[i-2], s[i-1])][s[i]] += c
                self.bi[s[i-1]][s[i]] += c
                self.uni[s[i]] += c
        self.alpha = alpha
        self.vocab = set(self.uni)

    def prob(self, ctx2, ctx1, sym):
        t = self.tri.get((ctx2, ctx1), Counter()).get(sym, 0)
        b = self.bi.get(ctx1, Counter()).get(sym, 0)
        u = self.uni.get(sym, 0)
        tn = sum(self.tri.get((ctx2, ctx1), Counter()).values()) or 1
        bn = sum(self.bi.get(ctx1, Counter()).values()) or 1
        un = sum(self.uni.values()) or 1
        return 0.55 * t / tn + 0.30 * b / bn + 0.15 * u / un + self.alpha

    def dist(self, ctx2, ctx1, restrict=None):
        cand = restrict if restrict is not None else self.vocab
        d = {s: self.prob(ctx2, ctx1, s) for s in cand}
        z = sum(d.values())
        return {s: p / z for s, p in d.items()}

# ---------- генераторы ----------

def gen_intersect(rng, model, maxlen=30):
    live, w = {'S'}, ''
    ctx = ('^', '^')
    for _ in range(maxlen):
        ok = legal_next(live)
        d = model.dist(*ctx, restrict=ok)
        syms, ps = zip(*d.items())
        s = rng.choices(syms, weights=ps)[0]
        if s == END:
            return w
        w += s
        live = live_after(live, s)
        ctx = (ctx[1], s)
    return w


def gen_reject(rng, model, maxlen=30, tries=200):
    for _ in range(tries):
        w, ctx = '', ('^', '^')
        for _ in range(maxlen):
            d = model.dist(*ctx)
            syms, ps = zip(*d.items())
            s = rng.choices(syms, weights=ps)[0]
            if s == END:
                break
            w += s
            ctx = (ctx[1], s)
        if legal_word(w):
            return w
    return None

# ---------- метрики ----------

def unigram_dist(words_iter):
    c = Counter(ch for w in words_iter for ch in w)
    n = sum(c.values())
    return {ch: c[ch] / n for ch in c}


def kl(p, q):
    import math
    return sum(pv * math.log(pv / q.get(ch, 1e-9)) for ch, pv in p.items())


def stats(words, corpus_uni):
    ws = [w for w in words if w]
    uni = unigram_dist(ws)
    return dict(
        n=len(ws), uniq=len(set(ws)),
        meanlen=sum(map(len, ws)) / len(ws),
        nasal_end=sum(w[-1] in NASAL for w in ws) / len(ws),
        glide=sum('j' in w or 'w' in w for w in ws) / len(ws),
        KL_to_corpus=round(kl(uni, corpus_uni), 3),
    )


if __name__ == '__main__':
    corpus = harvest()
    print(f'корпус: {sum(corpus.values())} токенов, '
          f'{len(corpus)} уникальных')
    model = NGram(corpus)
    corpus_uni = unigram_dist(corpus.elements())

    N = 4000
    rng = random.Random(4242)

    import gen
    base_words = [gen.word(rng) for _ in range(N)]
    inter_words = [gen_intersect(rng, model) for _ in range(N)]
    rej_words, raw_tries = [], 0
    while len(rej_words) < N:
        raw_tries += 1
        w = gen_reject(rng, model, tries=1)
        if w:
            rej_words.append(w)

    print(f'\nreject-голос: {N} слов за {raw_tries} попыток '
          f'({N/raw_tries*100:.0f}% легальных у чистого n-gram)')
    for name, ws in [('gen.py   ', base_words),
                     ('reject   ', rej_words),
                     ('intersect', inter_words)]:
        s = stats(ws, corpus_uni)
        leg = sum(legal_word(w) for w in ws) / len(ws)
        print(f'{name}: {s} legal={leg:.2f}')

    print('\nобразцы intersect:')
    seen = []
    for w in inter_words:
        if w not in seen and len(w) >= 3:
            seen.append(w)
        if len(seen) == 20:
            break
    print(' ', ' '.join(seen))
