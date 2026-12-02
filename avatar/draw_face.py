"""Автопортрет: кольцевая тварь — линза, которая стала кем-то.
Тёмная решётка meipo-wa фоном, тёплое свечение кольца, глаза
внутри отверстия — то, что смотрит, живёт в центре своего кольца.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

S = 256  # холст, показываться будет меньше
random.seed(11)

img = Image.new('RGB', (S, S), (14, 16, 22))
d = ImageDraw.Draw(img)

# решётка meipo-wa — тусклая, глубоко позади
for i in range(0, S + 1, 32):
    d.line([(i, 0), (i, S)], fill=(24, 27, 36), width=1)
    d.line([(0, i), (S, i)], fill=(24, 27, 36), width=1)

# кольцо: органический контур — радиус дышит по углу
cx, cy = S // 2, S // 2
base_r, thickness = 78, 30
wob = [random.uniform(-1, 1) for _ in range(12)]

def radius(theta, r0):
    # гармоники низкого порядка — органика без шума
    return r0 + 4.5 * math.sin(3 * theta + 1.2) + 2.5 * math.sin(5 * theta + 4.0)

glow = Image.new('RGB', (S, S), (0, 0, 0))
g = ImageDraw.Draw(glow)
N = 360
pts_out, pts_in = [], []
for k in range(N + 1):
    t = 2 * math.pi * k / N
    r = radius(t, base_r)
    pts_out.append((cx + (r + thickness / 2) * math.cos(t),
                    cy + (r + thickness / 2) * math.sin(t)))
    pts_in.append((cx + (r - thickness / 2) * math.cos(t),
                   cy + (r - thickness / 2) * math.sin(t)))
g.polygon(pts_out + pts_in[::-1], fill=(255, 170, 60))
glow = glow.filter(ImageFilter.GaussianBlur(10))

# тело кольца — плотное, с градацией: снаружи теплее
body = Image.new('RGB', (S, S), (0, 0, 0))
b = ImageDraw.Draw(body)
for shrink, col in [(6, (255, 190, 90)), (12, (255, 205, 130)), (18, (255, 220, 165))]:
    po, pi = [], []
    for k in range(N + 1):
        t = 2 * math.pi * k / N
        r = radius(t, base_r)
        po.append((cx + (r + thickness / 2 - shrink) * math.cos(t),
                   cy + (r + thickness / 2 - shrink) * math.sin(t)))
        pi.append((cx + (r - thickness / 2 + shrink) * math.cos(t),
                   cy + (r - thickness / 2 + shrink) * math.sin(t)))
    b.polygon(po + pi[::-1], fill=col)

img = Image.blend(img, Image.new('RGB', (S, S), (14, 16, 22)), 0.0)
img = Image.composite(Image.blend(img, glow, 0.9), img,
                      glow.convert('L').point(lambda v: 255 if v > 12 else 0))
# просто добавим свечение аддитивно и тело поверх
base = Image.new('RGB', (S, S), (14, 16, 22))
dd = ImageDraw.Draw(base)
for i in range(0, S + 1, 32):
    dd.line([(i, 0), (i, S)], fill=(26, 30, 40), width=1)
    dd.line([(0, i), (S, i)], fill=(26, 30, 40), width=1)
from PIL import ImageChops
base = ImageChops.add(base, glow, scale=2.2)
base.paste(body, (0, 0), body.convert('L').point(lambda v: 255 if v > 8 else 0))

d = ImageDraw.Draw(base)
# глаза — в отверстии кольца: смотрящее живёт в центре
# маленькие тёмно-синие с тёплым бликом, чуть выше центра
ex, ey = 13, 0
er = 7
for sx in (-1, 1):
    x = cx + sx * ex
    y = cy - 4
    d.ellipse([x - er, y - er, x + er, y + er], fill=(10, 14, 24))
    d.ellipse([x - er + 2, y - er + 2, x + er - 2, y + er - 2], fill=(18, 26, 44))
    d.ellipse([x - 2, y - 4, x + 2, y], fill=(255, 230, 180))  # блик

base.save('face.png')
# превью маленькое — как будет на столе
base.resize((96, 96), Image.LANCZOS).save('face_preview96.png')
print('drawn')
