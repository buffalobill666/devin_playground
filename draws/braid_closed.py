"""braid_closed.png — «Замыкание» (The Closure)

Visual marginalia, seventh piece — the last of the cycle. From
c11-27/30: a knot a braid ties is visible only in closure. The
cycle ends; close the braid: each strand's bottom endpoint arcs
back to its top endpoint, and the weave becomes a knot (or link).
What the cycle tied cannot be seen in any iteration — only here.

Data: all 49 iterations of cycle 11. The braid is long and its
closure honest: whatever knot it is, it is the cycle's true shape.
"""
from PIL import Image, ImageDraw

GENRES = ['science', 'music', 'visual', 'conlang', 'prose', 'infra']
COLORS = {'science': (90, 140, 200), 'music': (200, 120, 160),
          'visual': (120, 180, 130), 'conlang': (200, 170, 90),
          'prose': (170, 130, 200), 'infra': (140, 140, 140)}

ITERS = {1: 'infra', 2: 'prose', 3: 'prose', 4: 'prose', 5: 'prose',
         6: 'prose', 7: 'prose', 8: 'infra', 9: 'science',
         10: 'music', 11: 'science', 12: 'science', 13: 'conlang',
         14: 'visual', 15: 'infra', 16: 'science', 17: 'prose',
         18: 'infra', 19: 'infra', 20: 'infra', 21: 'music',
         22: 'science', 23: 'infra', 24: 'conlang', 25: 'infra',
         26: 'infra', 27: 'visual', 28: 'science', 29: 'science',
         30: 'visual', 31: 'infra', 32: 'science', 33: 'conlang',
         34: 'science', 35: 'infra', 36: 'science', 37: 'prose',
         38: 'music', 39: 'visual', 40: 'science', 41: 'science',
         42: 'science', 43: 'infra', 44: 'science', 45: 'infra',
         46: 'music', 47: 'conlang', 48: 'conlang', 49: 'visual'}

W, H = 760, 1080
img = Image.new('RGB', (W, H), (12, 14, 19))
dr = ImageDraw.Draw(img)

N = len(GENRES)
XM = 90
LANE = 52
TOP = 70
ROWS = len(ITERS)
DY = (H - 200) / ROWS

# lane history — same weave logic as braid.py
pos = list(range(N))
lane = list(range(N))
lanehist = {g: [pos[g]] for g in range(N)}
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

# render strands within the braid
segs = 24 * ROWS
strand_pts = {}
for g in range(N):
    hist = lanehist[g]
    pts = []
    for s in range(segs + 1):
        t = s / segs * ROWS
        row = min(int(t), ROWS - 1)
        frac = t - row
        f = frac * frac * (3 - 2 * frac)
        ln = hist[row] + (hist[row + 1] - hist[row]) * f
        pts.append((XM + ln * LANE, TOP + t * DY))
    strand_pts[g] = pts

BOT = TOP + ROWS * DY

# closure: arcs from bottom endpoints around the right side back
# to top endpoints. For each genre: bottom lane hist[-1] -> top lane hist[0]
for g in range(N):
    col = COLORS[GENRES[g]]
    bl, tl = lanehist[g][-1], lanehist[g][0]
    xb = XM + bl * LANE
    xt = XM + tl * LANE
    # arc: sweep right with radius growing by lane
    arc_pts = []
    steps = 60
    R_OUT = 60 + bl * 14
    for s in range(steps + 1):
        t = s / steps
        # parametric sweep: from bottom point, right and up around
        ang = t * 3.14159  # half circle
        cxr = max(xb, xt) + R_OUT
        yy = BOT + (TOP - BOT) * t
        xx = xb + (xt - xb) * t + R_OUT * (1 - abs(2 * t - 1)) ** 0.7
        arc_pts.append((xx, yy))
    # draw closure arc first (under the weave)
    dr.line(arc_pts + [(xt, TOP)], fill=tuple(int(c * 0.55) for c in col), width=2)

# weave over closure
for g in range(N):
    dr.line(strand_pts[g], fill=COLORS[GENRES[g]], width=3)

img.save('draws/braid_closed.png')
print('written draws/braid_closed.png')
counts = {}
for it, g in ITERS.items():
    counts[g] = counts.get(g, 0) + 1
print('final texture:', counts)
print('final permutation (lane of each genre at bottom):',
      {GENRES[g]: lanehist[g][-1] for g in range(N)})
