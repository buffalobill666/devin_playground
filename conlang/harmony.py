"""harmony.py — mu vowel harmony: the NONLOCAL constraint.

Rule (spec extension): every harmonic vowel in a word shares
series — F={e,i} or B={o,u}; 'a' is neutral (joins either).
The controlling vowel sits 3+ chars back — a trigram (ctx=2)
can NEVER see it: the constraint is invisible to the n-gram.

Experiment: intersect with harmony automaton vs pure n-gram
+ reject (checked for legality AND harmony) vs uniform and
vs intersect WITHOUT harmony (the n-gram's blind harmonic
rate). Win is measured exactly where the constraint lives.
"""
import random, sys
sys.path.insert(0, 'F:/DEVIN_PLAYGROUND/conlang')
import gen
import intersect as X

HARM_OF = {v: 'F' for v in 'ei'} | {v: 'B' for v in 'ou'}
# 'a' -> neutral (None)


def legal_next_h(state):
    base = X.legal_next(state[0])
    harm = state[1]
    if harm and state[0] == 'onset':
        allowed = {v for v in X.VOWELS
                   if HARM_OF.get(v) in (None, harm)}
        return base & (allowed | X.CONS)
    return base


def advance_h(state, ph):
    st, harm = state
    nst = X.advance(st, ph)
    if ph in X.VOWELS and HARM_OF.get(ph):
        harm = HARM_OF[ph]
    return (nst, harm)


def is_harmonic(w):
    hs = {HARM_OF[v] for v in w if v in HARM_OF}
    return len(hs) <= 1


def sample_h(rng, tri, bi, mode):
    w, ctx, state = '', (X.BOS, X.BOS), ('start', None)
    for _ in range(24):
        cand = sorted(legal_next_h(state))
        if state[0] == 'N' or isinstance(state[0], tuple):
            cand.append(X.EOS)
        weights = [X.p_ngram(tri, bi, ctx, ph) if mode == 'intersect'
                   else 1.0 for ph in cand]
        ph = rng.choices(cand, weights=weights)[0]
        if ph == X.EOS:
            return w
        w += ph
        ctx = (ctx[1], ph)
        state = advance_h(state, ph)
    return w


def reject_h(rng, tri, bi):
    """pure n-gram, post-hoc check of legality AND harmony."""
    tries = 0
    for _ in range(1000):
        tries += 1
        w, ctx = '', (X.BOS, X.BOS)
        for _ in range(24):
            cand = X.ALPHA + [X.EOS] if w else X.ALPHA
            ph = rng.choices(cand, [X.p_ngram(tri, bi, ctx, c)
                                    for c in cand])[0]
            if ph == X.EOS:
                break
            w += ph
            ctx = (ctx[1], ph)
        if X.is_legal(w) and is_harmonic(w):
            return w, tries
    return w, tries


if __name__ == '__main__':
    rng = random.Random(7)
    corpus = [gen.word(random.Random(i)) for i in range(4000)]
    tri, bi = X.train_trigram(corpus)

    A = [sample_h(rng, tri, bi, 'intersect') for _ in range(300)]
    U = [sample_h(rng, tri, bi, 'uniform') for _ in range(300)]
    okA = sum(X.is_legal(w) and is_harmonic(w) for w in A)
    okU = sum(X.is_legal(w) and is_harmonic(w) for w in U)
    llA = sum(X.ngram_ll(tri, bi, w) for w in A) / 300

    # blind rate: intersect WITHOUT harmony automaton, checked
    # for harmony — how often the n-gram is harmonic by luck
    B = [X.sample_word(rng, tri, bi, 'intersect') for _ in range(300)]
    blind = sum(X.is_legal(w) and is_harmonic(w) for w in B)

    # reject: tries until a legal+harmonic word
    rt = [reject_h(rng, tri, bi) for _ in range(100)]
    first = sum(1 for _, t in rt if t == 1)
    meant = sum(t for _, t in rt) / 100

    # corpus harmonic rate (old gen = non-harmonic world)
    corp = sum(is_harmonic(w) for w in corpus[:300])

    print('intersect+harmony : legal+harmonic %d/300, LL %.3f'
          % (okA, llA))
    print('uniform +harmony  : legal+harmonic %d/300' % okU)
    print('n-gram blind rate : %d/300 harmonic' % blind)
    print('reject first-try  : %d/100, mean tries %.1f'
          % (first, meant))
    print('old corpus rate   : %d/300 harmonic by luck' % corp)
    print('sample A:', ' '.join(sorted(set(A))[:20]))
