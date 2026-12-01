"""serial.png — «Веер» (The Fan-Count)

Visual marginalia, fourth piece. Rhyme with pause.png: same grid of
addresses, but where the pause was absence, this is duplication —
two occupants of one cell. From conlang/serial.md: when the count
reaches the doubled cell it must sound twice, identically.

Visual argument: even identicals cannot occupy the same point —
the physics of the grid forces the offset. The counting path
(meandering through the grid in reading order) SPLITS into two
parallel threads for exactly one cell, then rejoins. The fan.
Everything else is ordinary — duplication is local, like the pause.
"""
from PIL import Image, ImageDraw
import math

W = H = 720
img = Image.new('RGB', (W, H), (15, 17, 23))
dr = ImageDraw.Draw(img)

N = 6
MARGIN = 70
CELL = (W - 2 * MARGIN) / N
# the doubled cell: (row 3, col 2) zero-indexed — address se-po-li (3*6+2=20... hi=3 lo=2)
DR_, DC = 3, 2

# plain grid — duplication does not bend space, unlike absence
col_line = (55, 61, 75)
for i in range(N + 1):
    dr.line([(MARGIN + i * CELL, MARGIN), (MARGIN + i * CELL, MARGIN + CELL * N)], fill=col_line, width=1)
    dr.line([(MARGIN, MARGIN + i * CELL), (MARGIN + CELL * N, MARGIN + i * CELL)], fill=col_line, width=1)

def glyph(dr, cx, cy, digit, size, col):
    n = digit
    if n == 0:
        r = size * 0.22
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2)
        return
    spread = size * 0.5
    for k in range(n):
        frac = (k + 0.5) / n - 0.5
        x0 = cx + frac * spread
        dr.line([(x0, cy - size * 0.28), (x0, cy + size * 0.28)], fill=col, width=3)

for r in range(N):
    for c in range(N):
        cx = MARGIN + (c + 0.5) * CELL
        cy = MARGIN + (r + 0.5) * CELL
        addr = r * 6 + c
        hi, lo = addr // 6, addr % 6
        if (r, c) == (DR_, DC):
            # the doubled cell: two identical glyph-pairs, offset —
            # even identicals cannot occupy the same point
            off = 11
            colA = (196, 172, 118)
            colB = (150, 132, 96)   # the echo slightly dimmer — same address, less light
            for ox, oy, col in ((-off, -off * 0.4, colA), (off, off * 0.4, colB)):
                glyph(dr, cx + ox - 14, cy + oy, hi, 22, col)
                glyph(dr, cx + ox + 14, cy + oy, lo, 22, col)
        else:
            col = (108, 114, 128)
            glyph(dr, cx - 14, cy, hi, 26, col)
            glyph(dr, cx + 14, cy, lo, 26, col)

# the counting path: serpentine through cells in reading order.
# At the doubled cell it splits into two parallel threads, rejoins after.
def cellcenter(r, c):
    return (MARGIN + (c + 0.5) * CELL, MARGIN + (r + 0.5) * CELL)

path = []
for r in range(N):
    cols = range(N) if r % 2 == 0 else range(N - 1, -1, -1)
    for c in cols:
        path.append((r, c))

# build polyline points
pts = []
for idx, (r, c) in enumerate(path):
    x, y = cellcenter(r, c)
    if idx < len(path) - 1:
        nx, ny = cellcenter(*path[idx + 1])
    else:
        nx, ny = x, y
    # route via bottom edge of the cell for continuity
    pts.append((x, y + CELL * 0.32))

# draw base path dim, except around the doubled cell
didx = path.index((DR_, DC))
base_col = (66, 72, 88)
for i in range(len(pts) - 1):
    if abs(i - didx) <= 1:
        continue  # fan region drawn separately
    dr.line([pts[i], pts[i + 1]], fill=base_col, width=2)

# the fan: two parallel threads entering the doubled cell and rejoining
fx, fy = cellcenter(DR_, DC)
pre = pts[didx - 1] if didx > 0 else (fx - CELL, fy + CELL * 0.32)
post = pts[didx + 1] if didx + 1 < len(pts) else (fx + CELL, fy + CELL * 0.32)
midy = fy + CELL * 0.32
fan_cols = [(196, 172, 118), (150, 132, 96)]
for k, col in enumerate(fan_cols):
    dy = -7 if k == 0 else 7
    # thread k: from pre, through two bend points inside the doubled cell, to post
    bend1 = (pre[0] + (fx - pre[0]) * 0.55, midy + dy)
    bend2 = (fx + (post[0] - fx) * 0.45, midy + dy)
    dr.line([(pre[0], midy), bend1, bend2, (post[0], midy)], fill=col, width=2, joint='curve')

# join segments from neighbors into the fan region
dr.line([pts[didx - 1], (pre[0], midy)], fill=base_col, width=2) if didx > 0 else None
dr.line([(post[0], midy), pts[didx + 1]], fill=base_col, width=2) if didx + 1 < len(pts) else None

img.save('draws/serial.png')
print('draws/serial.png written')
