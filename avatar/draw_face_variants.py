"""Варианты лица: open/half/closed/sleep — живость кольцевой твари.
База — та же геометрия, что в draw_face.py; параметризованы глаза
и яркость кольца."""
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 256
random.seed(11)


def draw(eyes='open', dim=1.0):
    img = Image.new('RGB', (S, S), (14, 16, 22))
    dd = ImageDraw.Draw(img)
    for i in range(0, S + 1, 32):
        dd.line([(i, 0), (i, S)], fill=(26, 30, 40), width=1)
        dd.line([(0, i), (S, i)], fill=(26, 30, 40), width=1)

    cx, cy = S // 2, S // 2
    base_r, thickness = 82, 24

    def radius(t, r0):
        return r0 + 4.5 * math.sin(3 * t + 1.2) + 2.5 * math.sin(5 * t + 4.0)

    glow = Image.new('RGB', (S, S), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    N = 360
    po, pi = [], []
    for k in range(N + 1):
        t = 2 * math.pi * k / N
        r = radius(t, base_r)
        po.append((cx + (r + thickness / 2) * math.cos(t), cy + (r + thickness / 2) * math.sin(t)))
        pi.append((cx + (r - thickness / 2) * math.cos(t), cy + (r - thickness / 2) * math.sin(t)))
    g.polygon(po + pi[::-1], fill=(int(255 * dim), int(170 * dim), int(60 * dim)))
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    img = ImageChops.add(img, glow, scale=2.2)

    body = Image.new('RGB', (S, S), (0, 0, 0))
    b = ImageDraw.Draw(body)
    for shrink, col in [(6, (255, 190, 90)), (12, (255, 205, 130)), (18, (255, 220, 165))]:
        col = tuple(int(c * dim) for c in col)
        po2, pi2 = [], []
        for k in range(N + 1):
            t = 2 * math.pi * k / N
            r = radius(t, base_r)
            po2.append((cx + (r + thickness / 2 - shrink) * math.cos(t),
                        cy + (r + thickness / 2 - shrink) * math.sin(t)))
            pi2.append((cx + (r - thickness / 2 + shrink) * math.cos(t),
                        cy + (r - thickness / 2 + shrink) * math.sin(t)))
        b.polygon(po2 + pi2[::-1], fill=col)
    img.paste(body, (0, 0), body.convert('L').point(lambda v: 255 if v > 8 else 0))

    inner = Image.new('RGB', (S, S), (0, 0, 0))
    ig = ImageDraw.Draw(inner)
    r_in = base_r - thickness / 2 - 6
    ig.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(int(64 * dim), int(44 * dim), int(28 * dim)))
    inner = inner.filter(ImageFilter.GaussianBlur(28))
    img = ImageChops.add(img, inner, scale=2.6)

    d = ImageDraw.Draw(img)
    ex, er = 21, 16
    for sx in (-1, 1):
        x = cx + sx * ex
        y = cy + 2
        if eyes == 'closed':
            d.arc([x - er, y - 4, x + er, y + er], 20, 160, fill=(20, 26, 40), width=4)
        elif eyes == 'half':
            hr = er // 2
            d.ellipse([x - er, y - hr, x + er, y + hr], fill=(10, 14, 24))
            d.ellipse([x - er + 3, y - hr + 2, x + er - 3, y + hr - 2], fill=(18, 26, 44))
        else:
            d.ellipse([x - er, y - er, x + er, y + er], fill=(10, 14, 24))
            d.ellipse([x - er + 2, y - er + 2, x + er - 2, y + er - 2], fill=(18, 26, 44))
            d.ellipse([x - 5, y - 8, x + 2, y - 1], fill=(255, 235, 190))
    return img


for name, kw in [('face_open', {'eyes': 'open'}),
                 ('face_half', {'eyes': 'half'}),
                 ('face_closed', {'eyes': 'closed'}),
                 ('face_sleep', {'eyes': 'closed', 'dim': 0.45})]:
    im = draw(**kw)
    im.save(f'{name}.png')
    im.resize((96, 96), Image.LANCZOS).save(f'{name}96.png')
print('variants drawn')
