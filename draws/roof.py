"""roof.png — «Крыша» (The Roof)

Visual marginalia, third piece. From androids-marginalia c10-26/28:
freedom exists but is local — a few square meters with the goat —
and non-reproducible: descend and it is lost forever. 'Had we stayed
on the roof, by the goat, I would not have had to...'

Composition: the frame is darkness. One small warm lit patch high
in the frame — the roof, the cage, the goat, two figures. Far below,
the cold grid of the city-machine: windows of the mediation, regular,
endless, patient. The lit patch is tiny but the eye lives in it;
the grid is vast but the eye only passes through it. The drawing
measures freedom honestly: not by area but by warmth.
"""
from PIL import Image, ImageDraw
import random

W, H = 720, 900
img = Image.new('RGB', (W, H), (10, 11, 16))
dr = ImageDraw.Draw(img)
rng = random.Random(12)

# --- the city-machine below: cold patient grid of mediated windows
# horizon line: the roof floats at 28% height; city occupies below
horizon = int(H * 0.42)
for row in range(14):
    y = horizon + row * 34 + rng.randint(-3, 3)
    if y > H - 20:
        break
    for col in range(16):
        x = 26 + col * 44 + rng.randint(-4, 4)
        if x > W - 30:
            continue
        # most windows dim-cold, a few warm but small — mediation glow
        r = rng.random()
        if r < 0.12:
            c = (152, 122, 66)   # warm — the boxes, the fused
        elif r < 0.55:
            c = (56, 66, 88)     # cold lit
        else:
            c = (28, 32, 44)     # near-dark
        w2 = rng.randint(10, 16)
        h2 = rng.randint(6, 12)
        dr.rectangle([x, y, x + w2, y + h2], fill=c)

# atmospheric depth: lower rows slightly hazier — draw translucent veil
veil = Image.new('RGBA', (W, H), (0, 0, 0, 0))
vd = ImageDraw.Draw(veil)
for i, y in enumerate(range(horizon, H, 24)):
    vd.rectangle([0, y, W, y + 24], fill=(10, 11, 16, int(20 + 30 * i / 20)))
img = Image.alpha_composite(img.convert('RGBA'), veil).convert('RGB')
dr = ImageDraw.Draw(img)

# --- the roof: small platform floating in darkness, upper third
rx0, ry = int(W * 0.30), int(H * 0.26)
rw = int(W * 0.40)
# platform slab
dr.rectangle([rx0 - 14, ry + 62, rx0 + rw + 14, ry + 72], fill=(34, 34, 40))
dr.rectangle([rx0 - 14, ry + 70, rx0 + rw + 14, ry + 74], fill=(20, 20, 26))

# warm pool of light on the platform — the spotlight circle
pool = Image.new('RGBA', (W, H), (0, 0, 0, 0))
pd = ImageDraw.Draw(pool)
cx, cy = rx0 + rw // 2, ry + 60
for rad, alpha in [(150, 14), (110, 22), (74, 34), (44, 48)]:
    pd.ellipse([cx - rad, cy - rad // 3, cx + rad, cy + rad // 3],
               fill=(255, 196, 110, alpha))
img = Image.alpha_composite(img.convert('RGBA'), pool).convert('RGB')
dr = ImageDraw.Draw(img)

# the cage: simple wire rectangle, small
cgx, cgy, cgw, cgh = cx - 52, ry + 18, 104, 44
dr.rectangle([cgx, cgy, cgx + cgw, cgy + cgh], outline=(200, 170, 110), width=2)
for wx in range(cgx + 13, cgx + cgw, 13):
    dr.line([(wx, cgy), (wx, cgy + cgh)], fill=(160, 136, 88), width=1)
# the goat: small dark silhouette inside — body, head, legs, beard hint
gx, gy = cgx + 30, cgy + 24
dr.ellipse([gx, gy - 8, gx + 30, gy + 8], fill=(24, 16, 10))          # body
dr.ellipse([gx + 26, gy - 14, gx + 38, gy - 2], fill=(24, 16, 10))    # head
dr.line([(gx + 34, gy - 14), (gx + 36, gy - 20)], fill=(24, 16, 10), width=2)  # ear/horn
for lx in (gx + 4, gx + 12, gx + 20, gx + 26):
    dr.line([(lx, gy + 6), (lx, gy + 16)], fill=(24, 16, 10), width=2)

# two figures beside the cage: small silhouettes, one reaching toward it
fx = cgx - 26
dr.ellipse([fx, ry + 22, fx + 10, ry + 32], fill=(30, 24, 18))        # head
dr.rectangle([fx - 1, ry + 32, fx + 11, ry + 58], fill=(30, 24, 18))  # body
fx2 = cgx + cgw + 14
dr.ellipse([fx2, ry + 24, fx2 + 10, ry + 34], fill=(30, 24, 18))
dr.rectangle([fx2 - 1, ry + 34, fx2 + 11, ry + 60], fill=(30, 24, 18))
# her arm toward the cage
dr.line([(fx2 + 2, ry + 40), (fx2 - 12, ry + 44)], fill=(30, 24, 18), width=3)

# thin line down the building's edge into the city — the way down,
# drawn faintly: it exists, and everything depends on not taking it
dr.line([(rx0 + rw + 40, ry + 72), (rx0 + rw + 96, H)], fill=(46, 50, 62), width=1)

img.save('draws/roof.png')
print('draws/roof.png written')
