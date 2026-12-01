"""pause.png — «Пропуск» (The Pause)

Visual marginalia, second piece. From conlang/anomaly.md + reading c10-22/24:
Isidore is the pause in both sides' counting. In the world of addresses,
the ungridable cannot be named — only met. The pause is not a word:
it is the attention of the chronicle.

A 6x6 grid (base-6, homage to mu counting). Every cell holds a digit-glyph.
One cell is empty — and the grid bends around the absence: lines deform
slightly toward it, neighboring digits lean, and the empty cell is where
the eye goes first. Nothing drawn there — that is the point. The absence
has mass, and the drawing is honest only because it does not fill it.
"""
from PIL import Image, ImageDraw
import math, random

W = H = 720
img = Image.new('RGB', (W, H), (16, 18, 24))
dr = ImageDraw.Draw(img)
rng = random.Random(6)

N = 6
MARGIN = 70
CELL = (W - 2 * MARGIN) / N
# the pause: cell (2, 3) — zero-indexed, third row fourth column
PC, PR = 3, 2

def pull(x, y, strength=14.0):
    """Grid coordinates bend toward the pause center — absence has mass."""
    cx = MARGIN + (PC + 0.5) * CELL
    cy = MARGIN + (PR + 0.5) * CELL
    dx, dy = cx - x, cy - y
    d = math.hypot(dx, dy)
    if d < 1:
        return x, y
    f = strength * math.exp(-d / (CELL * 1.6))
    return x + dx / d * f, y + dy / d * f

# grid lines, bent
col_line = (58, 64, 78)
for i in range(N + 1):
    pts = []
    for t in range(60):
        x = MARGIN + i * CELL
        y = MARGIN + t / 59 * CELL * N
        pts.append(pull(x, y))
    dr.line(pts, fill=col_line, width=1)
    pts = []
    for t in range(60):
        x = MARGIN + t / 59 * CELL * N
        y = MARGIN + i * CELL
        pts.append(pull(x, y))
    dr.line(pts, fill=col_line, width=1)

# mu digit-glyphs: nu ta li se ka mu = 0..5, positional — draw as tally-like strokes
def glyph(dr, cx, cy, digit, size, col):
    """Render digit 0-5 as clustered strokes (base-6 tally aesthetic)."""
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
        if (r, c) == (PR, PC):
            continue  # the pause — nothing drawn
        cx = MARGIN + (c + 0.5) * CELL
        cy = MARGIN + (r + 0.5) * CELL
        # address digits of this cell in base 6: row*6+col, positional
        addr = r * 6 + c
        hi, lo = addr // 6, addr % 6
        bx, by = pull(cx, cy, strength=6.0)
        # neighbors lean toward the pause slightly — attention tilts
        dist = math.hypot((PC + 0.5) - (c + 0.5), (PR + 0.5) - (r + 0.5))
        warmth = math.exp(-dist / 1.8)
        base = (112, 118, 132)
        warm = (190, 168, 120)
        col = tuple(int(base[i] + (warm[i] - base[i]) * warmth * 0.55) for i in range(3))
        glyph(dr, bx - 14, by, hi, 26, col)
        glyph(dr, bx + 14, by, lo, 26, col)

# faint halo around the empty cell — the attention, not the thing
cx = MARGIN + (PC + 0.5) * CELL
cy = MARGIN + (PR + 0.5) * CELL
for rad, alpha in [(46, 30), (34, 44), (24, 60)]:
    halo = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(210, 190, 140, alpha), width=1)
    img = Image.alpha_composite(img.convert('RGBA'), halo).convert('RGB')
    dr = ImageDraw.Draw(img)

img.save('draws/pause.png')
print('draws/pause.png written')
