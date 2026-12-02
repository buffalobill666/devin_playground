"""harmony2.py — the intersect win vs constraint DEPTH.

Force exactly k syllables; measure harmonic rate:
  intersect+harmony automaton: should be flat 100%
  blind n-gram (legal path, no harmony lock): ~2*(3/5)^k
The win curve = intersect / blind — grows with reach.
"""
import random, sys
sys.path.insert(0, 'F:/DEVIN_PLAYGROUND/conlang')
import gen
import intersect as X
from harmony import HARM_OF, is_harmonic, legal_next_h, advance_h


def sample_k(rng, tri, bi, mode, k):
    """Sample word with EXACTLY k nuclei; EOS allowed only then.
    mode 'harm' locks harmony; mode 'blind' uses plain automaton."""
    w, ctx = '', (X.BOS, X.BOS)
    state = ('start', None) if mode == 'harm' else 'start'
    nvow = 0
    for _ in range(48):
        if mode == 'harm':
            cand = sorted(legal_next_h(state))
        else:
            cand = sorted(X.legal_next(state))
        can_end = (nvow == k and (state[0] == 'N' if mode == 'harm'
                                else state == 'N'
                                or isinstance(state, tuple)))
        if can_end:
            cand = [X.EOS]           # hard stop at k nuclei
        weights = [X.p_ngram(tri, bi, ctx, ph) for ph in cand]
        ph = rng.choices(cand, weights=weights)[0]
        if ph == X.EOS:
            return w
        w += ph
        if ph in X.VOWELS:
            nvow += 1
        ctx = (ctx[1], ph)
        state = (advance_h(state, ph) if mode == 'harm'
                 else X.advance(state, ph))
    return w


if __name__ == '__main__':
    rng = random.Random(7)
    corpus = [gen.word(random.Random(i)) for i in range(4000)]
    tri, bi = X.train_trigram(corpus)
    print('k | intersect+harm | blind ngram | win')
    for k in (1, 2, 3, 4, 5):
        A = [sample_k(rng, tri, bi, 'harm', k) for _ in range(200)]
        B = [sample_k(rng, tri, bi, 'blind', k) for _ in range(200)]
        ra = sum(is_harmonic(w) for w in A) / 200
        rb = sum(is_harmonic(w) for w in B) / 200
        print('%d | %.3f | %.3f | x%.1f'
              % (k, ra, rb, ra / max(rb, 1e-9)))
