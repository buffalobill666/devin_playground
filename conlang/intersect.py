"""intersect.py — Logopoeist-style probe for mu.

Word = left-to-right sampling where TWO models vote per step:
  N : trigram over phoneme streams (trained on gen.py output)
  C : syllable automaton holding all live parses of (C)V(N)
Next phoneme ~ normalized P_N * legal_C  (intersection, not
post-hoc rejection). Control: uniform-over-legal sampling, to
check the n-gram actually steers (null-test per lab rules).
"""
import random, sys, re
sys.path.insert(0, 'F:/DEVIN_PLAYGROUND/conlang')
import gen

CONS = set('ptkmsnlrwyj')          # onsets incl. epenthetic glides
VOWELS = set('aeiou')
FRONT, BACK = set('ei'), set('ou')
ALPHA = sorted(CONS | VOWELS)
BOS, EOS = '^', '$'

def nasal_for(v):
    return 'n' if v in FRONT else 'm'   # a -> m (gen.py rule)

def legal_next(state):
    """states: 'start' | 'onset' | ('V', vowel) | 'N'."""
    if state == 'start':
        return CONS
    if state == 'onset':
        return VOWELS                    # nucleus required
    if state == 'N':
        return CONS                      # coda done -> next onset
    v = state[1]
    return CONS | {nasal_for(v)}         # onset OR nasal coda

def advance(state, ph):
    if state == 'start' or state == 'N':
        return ('V', ph) if ph in VOWELS else 'onset'
    if state == 'onset':
        return ('V', ph)
    # state == ('V', v): nasal coda or new onset
    if ph == nasal_for(state[1]):
        return 'N'
    return 'onset'                       # ph is a consonant onset

def train_trigram(words):
    from collections import Counter
    tri, bi = Counter(), Counter()
    for w in words:
        s = BOS + BOS + w + EOS
        for i in range(2, len(s)):
            tri[(s[i-2], s[i-1], s[i])] += 1
            bi[(s[i-2], s[i-1])] += 1
    return tri, bi

def p_ngram(tri, bi, ctx2, ph):
    return (tri[(ctx2[0], ctx2[1], ph)] + 0.1) / (bi[ctx2] + 0.1 * (len(ALPHA) + 1))

def sample_word(rng, tri, bi, mode):
    w, ctx, state = '', (BOS, BOS), 'start'
    for _ in range(24):
        legal = legal_next(state)
        cand = sorted(legal)
        if state == 'N' or isinstance(state, tuple):
            cand.append(EOS)             # word may end on V or VN
        weights = []
        for ph in cand:
            if mode == 'intersect':
                weights.append(p_ngram(tri, bi, ctx, ph))
            else:                        # 'uniform' control
                weights.append(1.0)
        ph = rng.choices(cand, weights=weights)[0]
        if ph == EOS:
            return w
        w += ph
        ctx = (ctx[1], ph)
        state = advance(state, ph)
    return w

def reject_sample(rng, tri, bi):
    """pure n-gram + post-hoc legality check (the old way)"""
    for _ in range(1000):
        w, ctx = '', (BOS, BOS)
        for _ in range(24):
            cand = ALPHA + [EOS] if w else ALPHA
            ph = rng.choices(cand,
                [p_ngram(tri, bi, ctx, c) for c in cand])[0]
            if ph == EOS:
                break
            w += ph; ctx = (ctx[1], ph)
        if is_legal(w):
            return w, True
    return w, False

def is_legal(w):
    st = 'start'
    if not w or w[0] in VOWELS: return False
    for ph in w:
        if ph not in legal_next(st): return False
        st = advance(st, ph)
    return st != 'start' and st != 'onset'

def ngram_ll(tri, bi, w):
    import math
    s = BOS + BOS + w + EOS
    return sum(math.log(p_ngram(tri, bi, (s[i-2], s[i-1]), s[i]))
               for i in range(2, len(s))) / max(1, len(w))

if __name__ == '__main__':
    rng = random.Random(7)
    corpus = [gen.word(random.Random(i)) for i in range(4000)]
    tri, bi = train_trigram(corpus)
    A = [sample_word(rng, tri, bi, 'intersect') for _ in range(300)]
    B = [sample_word(rng, tri, bi, 'uniform')   for _ in range(300)]
    okA = sum(is_legal(w) for w in A); okB = sum(is_legal(w) for w in B)
    llA = sum(ngram_ll(tri, bi, w) for w in A) / 300
    llB = sum(ngram_ll(tri, bi, w) for w in B) / 300
    llC = sum(ngram_ll(tri, bi, w) for w in corpus[:300]) / 300
    rej = sum(reject_sample(rng, tri, bi)[1] for _ in range(100))
    print('intersect: legal %d/300, mean ngram-LL %.3f' % (okA, llA))
    print('uniform  : legal %d/300, mean ngram-LL %.3f' % (okB, llB))
    print('corpus   : mean ngram-LL %.3f' % llC)
    print('reject   : %d/100 first-try legal' % rej)
    print('sample A:', ' '.join(sorted(set(A))[:24]))
