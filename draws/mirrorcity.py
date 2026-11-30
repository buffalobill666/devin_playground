"""mirrorcity — «Который из них?» Визуальная маргиналия по Дику.

Two skylines mirrored across a central seam. Both procedurally perfect —
counterfeits are perfect, the wrongness is structural not textural:
on the right side some windows form wrong patterns, one building is
subtly duplicated, one missing. At a glance identical; on inspection,
unplaceable wrongness. The book's question rendered: two complete worlds,
and no test to tell which one you inhabit.
"""
from PIL import Image, ImageDraw
import random

W, H = 1200, 700
img = Image.new('RGB', (W, H), (12, 14, 22))
d = ImageDraw.Draw(img)
rng = random.Random(10)

def skyline(rng, x0, x1, mirror_of=None, wrong=False):
    """Draw a skyline strip; if wrong, inject structural wrongness."""
    ground = H - 80
    # gradient sky
    for y in range(ground):
        pass
    buildings = []
    x = x0
    while x < x1 - 40:
        bw = rng.randint(40, 90)
        bh = rng.randint(120, 420)
        buildings.append((x, bw, bh))
        x += bw + rng.randint(6, 20)
    return buildings

# generate ONE canonical skyline, then instantiate twice
half = W // 2
master_rng = random.Random(42)
canon = skyline(master_rng, 20, half - 30)

def draw_city(buildings, xoff, flip, wrong=False, wrng=None):
    ground = H - 80
    for i, (x, bw, bh) in enumerate(buildings):
        xx = xoff + (half - 50 - x - bw if flip else x)
        # building body
        shade = 30 + (i * 7) % 25
        d.rectangle([xx, ground - bh, xx + bw, ground], fill=(shade, shade + 4, shade + 12))
        # windows grid
        wx = xx + 6
        while wx < xx + bw - 8:
            wy = ground - bh + 8
            while wy < ground - 12:
                lit = wrng.random() < 0.42
                if wrong and i == len(buildings) // 2:
                    # structural wrongness: windows bleed off-grid vertically
                    wyoff = wrng.uniform(-3, 3)
                else:
                    wyoff = 0
                if lit:
                    c = (210, 190, 120) if not wrong or i != len(buildings)//3 else (190, 170, 140)
                    d.rectangle([wx, wy + wyoff, wx + 5, wy + wyoff + 7], fill=c)
                wy += 13
            wx += 11
    # ground line
    d.rectangle([xoff, ground, xoff + half - 40, ground + 4], fill=(40, 42, 55))

# left: the original
wrng1 = random.Random(1)
draw_city(canon, 0, flip=False, wrong=False, wrng=wrng1)
# right: the copy — same silhouette, structural wrongness
wrng2 = random.Random(1)  # SAME seed: same lit windows — perfect copy
draw_city(canon, half, flip=False, wrong=True, wrng=wrng2)

# the seam: a thin lighter strip — the mirror line
d.rectangle([half - 22, 0, half - 18, H], fill=(60, 64, 88))

# subtle second copy of one building on the right: duplicate the tallest
tallest = max(canon, key=lambda b: b[2])
x, bw, bh = tallest
ground = H - 80
xx = half + x + 30
d.rectangle([xx, ground - bh + 60, xx + bw, ground], fill=(34, 38, 46))

# stars — identical on both halves (the sky doesn't lie, or does it)
srng = random.Random(7)
for _ in range(90):
    sx = srng.randint(0, half - 40)
    sy = srng.randint(0, 260)
    br = srng.randint(60, 160)
    d.point([(sx, sy)], fill=(br, br, br + 20))
    d.point([(sx + half, sy)], fill=(br, br, br + 20))

img.save('draws/mirrorcity.png')
print('mirrorcity.png saved', img.size)
