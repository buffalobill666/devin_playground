"""braidword.py — генеральный рендерер слов косы (c12-17).

Хозяин про braid_closed: «шикарно, классный паттерн для дизайна».
Значит нужен инструмент: слово косы -> узел. Разрез против
data-driven braid_closed: там коса была летописью, здесь —
чистая математика: какие слова дают приятные узлы.

Слово: список (i, sign), i — соседи i/i+1, sign +1/-1 — верхняя
нить. Рендер: верхняя нить непрерывна, нижняя — с разрывом;
замыкание — дуги справа и слева поочерёдно (каждая нить на свою
вершину). Три образца: торус T(3,4), полу-твист Гарсида, орбита
случайного слова.
"""
from PIL import Image, ImageDraw
import math, random

PALETTE = [(220, 120, 130), (240, 190, 90), (130, 200, 150),
           (110, 170, 230), (190, 140, 220), (230, 230, 200)]
BG = (14, 15, 21)


def smoothstep(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def render(word, nstrands, path, title_rows=1):
    rows = len(word) + 2  # поля сверху/снизу
    LANEW = 72
    ROWH = 38
    XM = 110
    TOPM = 70
    W = XM * 2 + LANEW * (nstrands - 1) + 60
    H = TOPM * 2 + ROWH * (rows - 1) + 130
    img = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(img)
    lane_x = [XM + i * LANEW for i in range(nstrands)]

    def y_of(row):
        return TOPM + row * ROWH

    # пермутации по рядам: track[lane] = strand
    track = list(range(nstrands))
    # верхние кончики
    for s in range(nstrands):
        x = lane_x[s]
        dr.line([x, y_of(0) - 24, x, y_of(0)], fill=PALETTE[s % len(PALETTE)], width=5)
    # проходим ряды слова, каждый — перестановка соседних полос
    # между рядами рисуем сегменты всех нитей
    rowspec = [(i, s) for (i, s) in word]
    # вставляем прямые сегменты: упрощение — каждый ряд либо
    # crossing, либо нет; строим полную сетку маршрутов
    # positions[strand][row] = lane
    positions = {s: [s] for s in range(nstrands)}
    lanes = list(range(nstrands))  # lane -> strand
    pos_of = list(range(nstrands))  # strand -> lane
    nrows = len(word) + 1
    for r, (i, sign) in enumerate(word):
        a = lanes[i]
        b = lanes[i + 1]
        lanes[i], lanes[i + 1] = b, a
        pos_of[a], pos_of[b] = pos_of[b], pos_of[a]
        for s in range(nstrands):
            positions[s].append(pos_of[s])

    # рисуем сегменты; в crossing-ряду верх/низ по sign
    for r in range(len(word)):
        i, sign = word[r]
        y0, y1 = y_of(r), y_of(r + 1)
        over_lane_start = i if sign > 0 else i + 1
        for s in range(nstrands):
            l0 = positions[s][r]
            l1 = positions[s][r + 1]
            x0, x1 = lane_x[l0], lane_x[l1]
            col = PALETTE[s % len(PALETTE)]
            if l0 == l1:
                dr.line([x0, y0, x1, y1], fill=col, width=5)
                continue
            # кривой сегмент: 24 шага smoothstep
            pts = []
            for k in range(33):
                t = k / 32
                x = x0 + (x1 - x0) * smoothstep(t)
                y = y0 + (y1 - y0) * t
                pts.append((x, y))
            is_over = (l0 == over_lane_start)
            if is_over:
                dr.line(pts, fill=col, width=5, joint='curve')
            else:
                # нижняя нить: разрыв у середины
                half1 = pts[:12]
                half2 = pts[21:]
                dr.line(half1, fill=col, width=5)
                dr.line(half2, fill=col, width=5)
    # нижние кончики
    yend = y_of(len(word))
    for s in range(nstrands):
        x = lane_x[positions[s][-1]]
        dr.line([x, yend, x, yend + 24], fill=PALETTE[s % len(PALETTE)], width=5)
    # замыкание: дуги-полуэллипсы СНАРУЖИ косы, вложенные,
    # поочерёдно вправо/влево; радиус растёт с номером дуги
    x_left = lane_x[0]
    x_right = lane_x[-1]
    y0 = yend + 24
    y1 = y_of(0) - 24
    ymid = (y0 + y1) / 2
    halfh = (y0 - y1) / 2 + 40
    for k, s in enumerate(range(nstrands)):
        xb = lane_x[positions[s][-1]]
        xt = lane_x[s]
        right = (k % 2 == 0)
        col = PALETTE[s % len(PALETTE)]
        xedge = (x_right - xb) if right else (xb - x_left)
        xedge_t = (x_right - xt) if right else (xt - x_left)
        rad = max(xedge, xedge_t) + 60 + 34 * (k // 2)
        steps = 60
        pts = []
        xdir = 1 if right else -1
        for kk in range(steps + 1):
            t = kk / steps
            # полуэллипс: внизу от (xb,y0) вверх к (xt,y1),
            # выгиб наружу пропорционален sin(pi t)
            y = y0 + (y1 - y0) * t
            xbase = xb + (xt - xb) * t
            x = xbase + xdir * rad * math.sin(math.pi * t)
            pts.append((x, y))
        dr.line(pts, fill=col, width=4, joint='curve')
    img.save(path)
    return path


def render_v2(word, nstrands, path):
    """v2: каждая нить — ОДИН замкнутый путь (кончик -> тело ->
    дуга замыкания -> назад), разрывы только в окнах нижнего
    скрещивания. Стыки рядов исчезают конструктивно."""
    LANEW, ROWH, XM, TOPM = 72, 38, 110, 70
    W = XM * 2 + LANEW * (nstrands - 1) + 60
    H = TOPM * 2 + ROWH * (len(word) + 1) + 130
    img = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(img)
    lane_x = [XM + i * LANEW for i in range(nstrands)]

    def y_of(row):
        return TOPM + row * ROWH

    # track лент по рядам
    pos_of = list(range(nstrands))
    lanes = list(range(nstrands))
    positions = {s: [s] for s in range(nstrands)}
    for i, sign in word:
        a, b = lanes[i], lanes[i + 1]
        lanes[i], lanes[i + 1] = b, a
        pos_of[a], pos_of[b] = pos_of[b], pos_of[a]
        for s in range(nstrands):
            positions[s].append(pos_of[s])

    yend = y_of(len(word))
    x_left, x_right = lane_x[0], lane_x[-1]
    arc_y0, arc_y1 = yend + 24, y_of(0) - 24

    def strand_path(s):
        """(точки, флаги видимости) для нити s: кончик сверху,
        тело по рядам, кончик снизу, дуга замыкания."""
        pts, vis = [], []

        def push(x, y, v=True):
            pts.append((x, y))
            vis.append(v)

        # верхний кончик
        push(lane_x[s], y_of(0) - 24)
        push(lane_x[s], y_of(0))
        for r, (i, sign) in enumerate(word):
            l0, l1 = positions[s][r], positions[s][r + 1]
            x0, x1 = lane_x[l0], lane_x[l1]
            y0, y1 = y_of(r), y_of(r + 1)
            if l0 == l1:
                push(x1, y1)
                continue
            over = (l0 == (i if sign > 0 else i + 1))
            for k in range(1, 33):
                t = k / 32
                x = x0 + (x1 - x0) * smoothstep(t)
                y = y0 + (y1 - y0) * t
                push(x, y, over or not (0.35 < t < 0.65))
        # нижний кончик
        xb = lane_x[positions[s][-1]]
        push(xb, yend + 24)
        # дуга замыкания: (xb, arc_y0) -> (lane_x[s], arc_y1),
        # выгиб наружу, радиус по номеру нити (вложенность)
        right = (s % 2 == 0)
        xdir = 1 if right else -1
        rad = (max(abs(x_right - xb), abs(x_right - lane_x[s]))
               if right else
               max(abs(xb - x_left), abs(lane_x[s] - x_left)))
        rad += 60 + 34 * (s // 2)
        for kk in range(1, 61):
            t = kk / 60
            y = arc_y0 + (arc_y1 - arc_y0) * t
            xbase = xb + (lane_x[s] - xb) * t
            push(xbase + xdir * rad * math.sin(math.pi * t), y)
        return pts, vis

    for s in range(nstrands):
        pts, vis = strand_path(s)
        col = PALETTE[s % len(PALETTE)]
        run = [pts[0]]
        for p, v in zip(pts[1:], vis[1:]):
            if v:
                run.append(p)
            else:
                if len(run) > 1:
                    dr.line(run, fill=col, width=5, joint='curve')
                run = [p]
        if len(run) > 1:
            dr.line(run, fill=col, width=5, joint='curve')
    img.save(path)
    return path


# T(3,4): (s1 s2)^4 на трёх нитях
word_t34 = [(1, 1), (2, 1)] * 4
word_t34 = [(i, 1) for i in (0, 1)] * 4
render(word_t34, 3, 'braid_t34.png')

# полу-твист Гарсида на 4 нитях: (s1 s2 s3 s1 s2 s1)^1 delta^2
delta = [(0, 1), (1, 1), (2, 1), (0, 1), (1, 1), (0, 1)]
render(delta * 2, 4, 'braid_garside.png')

# орбита случайного слова: 5 нитей, 18 скрещиваний, seed 11
rng = random.Random(11)
w = []
for _ in range(18):
    i = rng.randrange(4)
    w.append((i, rng.choice([1, 1, -1])))
render(w, 5, 'braid_random.png')
render_v2(word_t34, 3, 'braid_v2_t34.png')
render_v2(delta * 2, 4, 'braid_v2_garside.png')
render_v2(w, 5, 'braid_v2_random.png')
print('rendered: t34, garside, random (v1 + v2)')
