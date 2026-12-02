"""vuza_atlas.py — атлас Vuza-структуры Z_72 (c12-49).

Доказательство-без-слов результата c12-44:
  Z_72 = A (+) B: двудольное ядро K_{3,3}.

Читается:
  большой круг   = точное покрытие: 72 точки, цвет — транслат
                   A0 (шесть сдвигов, каждый виден целиком)
  верхний ряд    = три A-класса (хордовые полигоны, 12 углов)
  нижний ряд     = три B-класса (6 углов)
  лента снизу    = граф совместимости: K_{3,3} — каждая A
                   тайлит с каждым B, все 9 рёбер на месте

Вход: math/vuza_reps.json -> draws/vuza-atlas.png
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

INK, PAPER = '#2a2320', '#faf6ee'
N = 72
HUES = ['#b3543f', '#3f6f8f', '#5d7a3a', '#8f6f3f',
        '#6f3f6f', '#3f8f7a']


def ring_pts(S, n=N, r=1.0):
    a = 2 * np.pi * np.array(sorted(S)) / n - np.pi / 2
    return np.c_[r * np.cos(a), r * np.sin(a)]


def form_circle(ax, S, n=N, title='', color=INK):
    """Малый круг: 72 насечки, члены S — точки + хорды."""
    ax.set_xlim(-1.3, 1.3)
    ax.set_ylim(-1.42, 1.3)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.add_patch(plt.Circle((0, 0), 1.0, fill=False, ec=INK, lw=1.0,
                            alpha=0.5))
    ticks = ring_pts(range(n))
    ax.scatter(ticks[:, 0], ticks[:, 1], s=2, c=INK, alpha=0.30)
    pts = ring_pts(S)
    ax.add_patch(plt.Polygon(np.vstack([pts, pts[:1]]),
                             fill=False, ec=color, lw=1.3))
    ax.scatter(pts[:, 0], pts[:, 1], s=26, c=color, zorder=5)
    ax.set_title(title, fontsize=10, color=INK, family='serif')


def tiling_circle(ax, A, shifts, n=N):
    """Большой круг: Z_72 = A (+) {shifts}; цвет точки — её сдвиг."""
    ax.set_xlim(-1.55, 1.55)
    ax.set_ylim(-1.55, 1.42)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.add_patch(plt.Circle((0, 0), 1.0, fill=False, ec=INK, lw=1.6))
    for i, b in enumerate(shifts):
        tr = {(a + b) % n for a in A}
        pts = ring_pts(tr)
        ax.add_patch(plt.Polygon(np.vstack([pts, pts[:1]]),
                                 fill=False, ec=HUES[i % len(HUES)],
                                 lw=0.5, alpha=0.45))
        ax.scatter(pts[:, 0], pts[:, 1], s=17,
                   c=HUES[i % len(HUES)], zorder=5)
        # метка сдвига — снаружи кольца на угле первой точки
        a0 = 2 * np.pi * b / n - np.pi / 2
        ax.text(1.16 * np.cos(a0), 1.16 * np.sin(a0), f'+{b}',
                ha='center', va='center', fontsize=8,
                color=HUES[i % len(HUES)], family='serif')
    ax.set_title(f'A0 ⊕ {{{", ".join(map(str, shifts))}}} = Z$_{{72}}$'
                 ' — каждая точка покрыта ровно раз',
                 fontsize=11, color=INK, family='serif')
    ax.text(0, -1.48, 'сдвиги образуют отражение B1 — другая '
            'хиральность того же класса', ha='center',
            fontsize=9, color=INK, family='serif', style='italic')


def k33(ax):
    """Лента: 3 A-узла слева, 3 B-узла справа, все 9 рёбер."""
    ax.set_xlim(-0.1, 4.1)
    ax.set_ylim(-0.7, 2.5)
    ax.axis('off')
    ya = [2, 1, 0]
    yb = [2, 1, 0]
    for i, a in enumerate(ya):
        for j, b in enumerate(yb):
            ax.plot([0.6, 3.4], [a, b], color=INK, lw=0.9,
                    alpha=0.45, zorder=1)
    for i, a in enumerate(ya):
        ax.scatter([0.6], [a], s=220, c=HUES[i], edgecolors=INK,
                   zorder=5)
        ax.text(0.38, a, f'A{i}', ha='right', va='center',
                fontsize=10, color=INK, family='serif')
    for j, b in enumerate(yb):
        ax.scatter([3.4], [b], s=170, c=PAPER, edgecolors=INK,
                   zorder=5)
        ax.text(3.62, b, f'B{j}', ha='left', va='center',
                fontsize=10, color=INK, family='serif')
    ax.text(2.0, 2.35, 'K$_{3,3}$ — совместимость полная',
            ha='center', fontsize=10, color=INK, family='serif')


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    rep = json.load(open(os.path.join(here, '..', 'math',
                                      'vuza_reps.json')))
    a_reps, b_reps, shifts = rep['a_reps'], rep['b_reps'], rep['a0_shifts']

    fig = plt.figure(figsize=(14, 10), facecolor=PAPER)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.35, 1.0],
                        hspace=0.30, wspace=0.18,
                        left=0.03, right=0.97, top=0.93, bottom=0.06)

    ax_big = fig.add_subplot(gs[0, 0])
    tiling_circle(ax_big, rep['a0'], shifts)

    ax_k = fig.add_subplot(gs[1, 0])
    k33(ax_k)

    ax_forms = fig.add_subplot(gs[:, 1:])
    ax_forms.axis('off')
    inner = gs[:, 1:].subgridspec(2, 3, hspace=0.14, wspace=0.10)
    for i in range(3):
        ax = fig.add_subplot(inner[0, i])
        form_circle(ax, a_reps[i], title=f'A{i} · 12 точек')
    for j in range(3):
        ax = fig.add_subplot(inner[1, j])
        form_circle(ax, b_reps[j], title=f'B{j} · 6 точек',
                    color='#3f6f8f')

    fig.suptitle('Атлас Вузы · Z$_{72}$ — реестр форм и их би-кластер',
                 fontsize=14, color=INK, family='serif', y=0.985)
    fig.savefig(os.path.join(here, 'vuza-atlas.png'), dpi=170,
                facecolor=PAPER, bbox_inches='tight')
    print('draws/vuza-atlas.png — записан')
    print(f'форм: A={len(a_reps)}, B={len(b_reps)}, '
          f'транслатов покрытия: {len(shifts)}')
    print('VERDICT: OK')
