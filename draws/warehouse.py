"""warehouse.png — «Склад» (The Warehouse)

Visual marginalia, fifth piece. From conlang/electric.md: the
thousand identical electric toads in storage are meipo-wa — not
uncountable, not yet counted. And one toad in one kitchen is in
the grid, because someone ordered flies for it.

Visual law — the object NEVER changes: every glyph in the grid
is byte-identical, machine-perfect repetition (unlike the
hand-varied glyphs of pause.png — the warehouse is industrial).
The lit cell holds the SAME glyph. What is different is only
the light. Care does not change the object — it changes what
the object is in the world (rhyme with chime17, same law in
another medium).

Scale is the argument: previous pieces were 6x6 — intimate
grids of named beings. The warehouse is dense and industrial;
the count of the uncounted is not a pause here, it is the
normal state of mass production. One warm cell off-center —
off-center because which one it is does not matter; it matters
only that it is one.
"""
from PIL import Image, ImageDraw, ImageFilter

W = H = 880
img = Image.new('RGB', (W, H), (11, 13, 18))
dr = ImageDraw.Draw(img)

N = 14
MARGIN = 40
CELL = (W - 2 * MARGIN) / N

# warehouse grid: thin, regular, indifferent — industrial shelving
col_line = (32, 37, 48)
for i in range(N + 1):
    x = MARGIN + i * CELL
    dr.line([(x, MARGIN), (x, MARGIN + CELL * N)], fill=col_line, width=1)
    y = MARGIN + i * CELL
    dr.line([(MARGIN, y), (MARGIN + CELL * N, y)], fill=col_line, width=1)

def toad(dr, cx, cy, size, col, width=2):
    """the electric toad as machine-stamp: same eight segments always.
    abstract mark — a squat body-arc, four leg-kicks, two eye-dots.
    byte-identical geometry: the series admits no variation."""
    s = size
    # body — shallow arc (ellipse top half)
    dr.arc([cx - s * 0.40, cy - s * 0.28, cx + s * 0.40, cy + s * 0.40],
           start=180, end=360, fill=col, width=width)
    # legs — four short kicks, symmetric, exact
    for dx, dy in ((-0.32, 0.30), (0.32, 0.30), (-0.18, 0.34), (0.18, 0.34)):
        dr.line([(cx + dx * s, cy + 0.05 * s), (cx + dx * s * 1.25, cy + dy * s)],
                fill=col, width=width)
    # eyes — two dots on the arc line
    for dx in (-0.16, 0.16):
        r = s * 0.035
        dr.ellipse([cx + dx * s - r, cy - s * 0.24 - r,
                    cx + dx * s + r, cy - s * 0.24 + r], fill=col)

COLD = (44, 54, 70)     # meipo-wa: present, visible even — but uncounted
for r in range(N):
    for c in range(N):
        cx = MARGIN + (c + 0.5) * CELL
        cy = MARGIN + (r + 0.5) * CELL
        toad(dr, cx, cy, CELL * 0.62, COLD, width=2)

# the counted one: same glyph, warm light. off-center — (9, 4).
# light is layered: outer spill (care warms the kitchen, not only
# the object), inner glow, then the glyph itself in gold.
LR, LC = 9, 4
cx = MARGIN + (LC + 0.5) * CELL
cy = MARGIN + (LR + 0.5) * CELL

glow = Image.new('RGB', (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
# wide faint spill — care is not a laser, it warms a radius
R1 = CELL * 2.6
gd.ellipse([cx - R1, cy - R1, cx + R1, cy + R1], fill=(26, 17, 4))
R2 = CELL * 1.5
gd.ellipse([cx - R2, cy - R2, cx + R2, cy + R2], fill=(52, 34, 8))
R3 = CELL * 0.85
gd.ellipse([cx - R3, cy - R3, cx + R3, cy + R3], fill=(94, 62, 16))
glow = glow.filter(ImageFilter.GaussianBlur(18))
img = Image.blend(img, Image.composite(glow, img,
             glow.convert('L').point(lambda v: min(255, v * 3))), 0.85) \
    if False else img  # blending kept simple below instead
# additive-ish warm light: paste blurred glow with screen-like mix
base = img.copy()
px_b = base.load(); px_g = glow.load()
for yy in range(max(0, int(cy - R1 - 30)), min(H, int(cy + R1 + 30))):
    for xx in range(max(0, int(cx - R1 - 30)), min(W, int(cx + R1 + 30))):
        gr, gg, gb = px_g[xx, yy]
        if gr or gg or gb:
            br, bg, bb = px_b[xx, yy]
            px_b[xx, yy] = (min(255, br + gr), min(255, bg + gg), min(255, bb + gb))
img = base
dr = ImageDraw.Draw(img)

# the glyph itself: identical geometry, gold — the object unchanged
toad(dr, cx, cy, CELL * 0.62, (232, 178, 84), width=2)

# one more detail — the order line: a thin gold thread leaving the
# frame upward from the counted cell. the flies are on their way;
# care is a standing order, not an event.
dr.line([(cx, cy - CELL * 0.3), (cx - CELL * 1.4, 0)], fill=(120, 88, 34), width=1)

img.save('draws/warehouse.png')
print('written draws/warehouse.png')
print(f'counted cell: row {LR} col {LC} of {N}x{N}; glyphs identical '
      f'everywhere — only the light differs')
