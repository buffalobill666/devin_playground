"""passages.png — «Проходы» (Passages)

Visual marginalia, sixth piece. From conlang/labyrinth.md: the
second ontological class of mu — entities counted BEFORE any
gaze, because they are themselves gazes between others. The
warehouse series counted CELLS: pause, serial, warehouse — all
about occupants. But the labyrinth's truth is the inverse:
nothing valuable stands anywhere; everything valuable goes
between.

Visual argument: a grid of EMPTY cells — not one occupant, not
one pause, uniform indifferent squares. But between some of
them, passages glow: the counted relations. The cells are all
identical and all unlit; the passages are all different —
bright, faint, broken, doubled. What is counted in this world
never appears at any address. The empty lattice is not the
world; the weave of passages is.

One more inversion against warehouse.png: there, a single warm
cell in cold uniformity — individuation by gaze. Here, no cell
is warm at all, and the warmth is entirely in the between —
because the passage does not need the gaze: it IS the gaze.
"""
from PIL import Image, ImageDraw
import random

W = H = 720
img = Image.new('RGB', (W, H), (11, 13, 18))
dr = ImageDraw.Draw(img)

N = 8
MARGIN = 80
CELL = (W - 2 * MARGIN) / (N - 1)

# empty lattice: uniform dim squares, no occupants, no pause
for r in range(N):
    for c in range(N):
        x = MARGIN + c * CELL
        y = MARGIN + r * CELL
        s = 14
        dr.rectangle([x - s/2, y - s/2, x + s/2, y + s/2],
                     outline=(38, 44, 58), width=1)

rng = random.Random(6)


def passage(p0, p1, warmth, broken=False, double=False):
    x0, y0 = p0
    x1, y1 = p1
    col = (int(60 + 170 * warmth), int(45 + 120 * warmth),
           int(20 + 40 * warmth))
    w = 1 if warmth < 0.5 else 2
    if broken:
        # dashed: segments with gaps — the fading relation
        segs = 7
        for i in range(0, segs, 2):
            t0 = i / segs
            t1 = (i + 0.7) / segs
            dr.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                     (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
                    fill=col, width=w)
    elif double:
        # doubled passage — relation counted twice (the fan echo)
        dx, dy = (y1 - y0), -(x1 - x0)
        nrm = max(1e-9, (dx * dx + dy * dy) ** 0.5)
        dx, dy = dx / nrm * 3, dy / nrm * 3
        for sgn in (1, -1):
            dr.line([(x0 + sgn * dx, y0 + sgn * dy),
                     (x1 + sgn * dx, y1 + sgn * dy)], fill=col, width=1)
    else:
        dr.line([(x0, y0), (x1, y1)], fill=col, width=w)


def cellxy(r, c):
    return (MARGIN + c * CELL, MARGIN + r * CELL)


# weave passages: mostly orthogonal neighbours, some diagonal.
# warm relations cluster — care is local. one doubled, few broken.
warm_center = (4, 4)
made = set()
for r in range(N):
    for c in range(N):
        for dr_, dc in ((0, 1), (1, 0)):
            r2, c2 = r + dr_, c + dc
            if r2 >= N or c2 >= N:
                continue
            key = tuple(sorted([(r, c), (r2, c2)]))
            if key in made:
                continue
            made.add(key)
            dist = abs(r - warm_center[0]) + abs(c - warm_center[1])
            base = max(0.05, 1.0 - dist / 6)
            warmth = base * rng.uniform(0.5, 1.0)
            if rng.random() < 0.45:
                continue  # no relation here at all — absence counts
            passage(cellxy(r, c), cellxy(r2, c2), warmth)

# a few diagonals — relations that skip the lattice orthogonality
for (r0, c0, r1, c1, w_, kind) in ((2, 2, 3, 4, 0.75, 'fine'),
                                   (5, 2, 6, 4, 0.5, 'broken'),
                                   (1, 5, 2, 6, 0.65, 'double'),
                                   (6, 6, 7, 5, 0.4, 'fine')):
    if kind == 'broken':
        passage(cellxy(r0, c0), cellxy(r1, c1), w_, broken=True)
    elif kind == 'double':
        passage(cellxy(r0, c0), cellxy(r1, c1), w_, double=True)
    else:
        passage(cellxy(r0, c0), cellxy(r1, c1), w_)

img.save('draws/passages.png')
print('written draws/passages.png')
