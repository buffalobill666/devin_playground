"""braid.png — «Коса цикла» (Braid of the Cycle)

Visual marginalia, sixth piece. From the scan (c11-26): braid
strands are identical as objects and individuated only by their
trajectories — individuation is history, not substance. So the
cycle's chronicle can be drawn as a braid: strands are the
genre-threads (science, music, visual, conlang, prose, infra),
and each iteration is a crossing — the moment one thread passes
over the others, becomes the active one. The braid is the cycle
as the cycle actually was: not a list of artifacts but a weave
of attentions.

The mapping is honest and simple: iterations 1..26 in order;
the active genre of each iteration crosses over its left
neighbour strand — sigma_i. What you cannot see in a single
crossing you see in the weave: which threads dominate, which
sleep, where the texture is dense.
"""
from PIL import Image, ImageDraw

# genre strands, left to right
GENRES = ['science', 'music', 'visual', 'conlang', 'prose', 'infra']
COLORS = {'science': (90, 140, 200), 'music': (200, 120, 160),
          'visual': (120, 180, 130), 'conlang': (200, 170, 90),
          'prose': (170, 130, 200), 'infra': (140, 140, 140)}

# the cycle as it happened: iteration -> genre (1-indexed)
ITERS = {1: 'infra', 2: 'prose', 3: 'prose', 4: 'prose', 5: 'prose',
         6: 'prose', 7: 'prose', 8: 'infra', 9: 'science',
         10: 'music', 11: 'science', 12: 'science', 13: 'conlang',
         14: 'visual', 15: 'infra', 16: 'science', 17: 'prose',
         18: 'infra', 19: 'infra', 20: 'infra', 21: 'music',
         22: 'science', 23: 'infra', 24: 'conlang', 25: 'infra',
         26: 'infra'}

W, H = 520, 900
img = Image.new('RGB', (W, H), (12, 14, 19))
dr = ImageDraw.Draw(img)

N = len(GENRES)
XM = 60
LANE = (W - 2 * XM) / (N - 1)
TOP, BOT = 40, H - 40
ROWS = len(ITERS)
DY = (BOT - TOP) / ROWS

# positions of strands over time: strand identity by genre;
# a crossing swaps positions of the active strand with the
# strand to its left (sigma) — canonical braid generator.
pos = list(range(N))  # pos[g] = lane index of genre g
# invert: lane -> genre
lane = list(range(N))

import math

def strand_points(genre, row_from, row_to, lane_fn):
    pts = []
    steps = 24
    for s in range(steps + 1):
        t = s / steps
        y = TOP + (row_from + (row_to - row_from) * t) * DY
        x = XM + lane_fn(t) * LANE
        pts.append((x, y))
    return pts

rows = []  # per iteration: which lanes cross
for it in range(1, ROWS + 1):
    g = GENRES.index(ITERS[it])
    ln = pos[g]
    # sigma crossing: active strand crosses OVER left neighbour
    if ln > 0:
        left_g = lane[ln - 1]
        rows.append((ln - 1, ln, g, left_g))
        # swap positions
        pos[g], pos[left_g] = pos[left_g], pos[g]
        lane[ln], lane[ln - 1] = lane[ln - 1], lane[ln]
    else:
        # leftmost: crosses over right neighbour (sigma inverse for texture)
        right_g = lane[1]
        rows.append((ln, ln + 1, g, right_g))
        pos[g], pos[right_g] = pos[right_g], pos[g]
        lane[ln], lane[ln + 1] = lane[ln + 1], lane[ln]

# draw: strands as smooth curves tracking their lanes row by row
# recompute lane history per genre
lanehist = {g: [] for g in range(N)}
pos = list(range(N))
lane = list(range(N))
lane0 = list(range(N))
for g in range(N):
    lanehist[g].append(pos[g])
for it in range(1, ROWS + 1):
    g = GENRES.index(ITERS[it])
    ln = pos[g]
    if ln > 0:
        lg = lane[ln - 1]
        pos[g], pos[lg] = pos[lg], pos[g]
        lane[ln], lane[ln - 1] = lane[ln - 1], lane[ln]
    else:
        rg = lane[1]
        pos[g], pos[rg] = pos[rg], pos[g]
        lane[ln], lane[ln + 1] = lane[ln + 1], lane[ln]
    for gg in range(N):
        lanehist[gg].append(pos[gg])

# render each strand polyline
for g in range(N):
    genre = GENRES[g]
    col = COLORS[genre]
    hist = lanehist[g]
    pts = []
    segs = 200
    for s in range(segs + 1):
        t = s / segs * ROWS
        row = min(int(t), ROWS - 1)
        frac = t - row
        l0 = hist[row]
        l1 = hist[row + 1]
        # smoothstep for crossing ease
        f = frac * frac * (3 - 2 * frac)
        ln = l0 + (l1 - l0) * f
        x = XM + ln * LANE
        y = TOP + t * DY
        pts.append((x, y))
    dr.line(pts, fill=col, width=3)

# over/under: redraw small gaps where a strand passes UNDER.
# cheap approximation: at each crossing row, blank a short
# segment of the non-active strand, then overlay active.
for it in range(1, ROWS + 1):
    g = GENRES.index(ITERS[it])
    ymid = TOP + (it - 0.5) * DY
    # small bright marker for the active crossing
    x0 = XM + (lanehist[g][it - 1] + lanehist[g][it]) / 2 * LANE
    dr.ellipse([x0 - 3, ymid - 3, x0 + 3, ymid + 3], fill=COLORS[GENRES[g]])

# v2: over/under — прорезаем фоновый разрыв в НЕАКТИВНОЙ нити
# в точке пересечения; активная рисуется поверх целой.
for it in range(1, ROWS + 1):
    g = GENRES.index(ITERS[it])
    ymid = TOP + (it - 0.5) * DY
    # сосед, с которым пересекались: тот, кто менял полосу вместе с g
    for gg in range(N):
        if gg == g:
            continue
        if lanehist[gg][it] != lanehist[gg][it - 1]:
            # соседняя нить — прорезать её в этой точке
            ln_mid = (lanehist[gg][it - 1] + lanehist[gg][it]) / 2
            x = XM + ln_mid * LANE
            dr.ellipse([x - 6, ymid - 6, x + 6, ymid + 6], fill=(12, 14, 19))
            # и дорисовать активную поверх
            ln_a = (lanehist[g][it - 1] + lanehist[g][it]) / 2
            xa = XM + ln_a * LANE
            dr.ellipse([xa - 2.5, ymid - 2.5, xa + 2.5, ymid + 2.5],
                       fill=COLORS[GENRES[g]])
            break

img.save('draws/braid.png')
print('written draws/braid.png')
counts = {}
for it, g in ITERS.items():
    counts[g] = counts.get(g, 0) + 1
print('crossing counts per strand:', counts)
