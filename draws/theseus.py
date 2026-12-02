"""theseus.png — one droplet, four time slices.
Same tracked boundary; members colored by birth generation —
the entity persists while its atoms are replaced. Measured run,
not an illustration."""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, 'F:/DEVIN_PLAYGROUND/vlife')
from engine import (CFG, step, turnover, label_clusters,
                    min_image, cluster_cm)

FLUX = dict(p_die=0.005, p_birth=0.03, n_cap=14, n_max=600)
WARM, MEAS, SAMPLE = 300, 1600, 5
SLICES = (400, 800, 1200, 1600)


def hull(points):
    pts = sorted(map(tuple, points))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    hi = []
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return np.array(lo[:-1] + hi[:-1])


def main():
    cfg = dict(CFG, N=250, wa=1.0, wc=0.3, wr=0.8, eta=0.3, **FLUX)
    rng = np.random.default_rng(7)
    L = cfg['L']
    px = rng.uniform(0, L, cfg['N']); py = rng.uniform(0, L, cfg['N'])
    th = rng.uniform(-np.pi, np.pi, cfg['N'])
    ids = np.arange(cfg['N']); next_id = cfg['N']
    birth = {i: 0 for i in range(cfg['N'])}
    counts = np.zeros(cfg['N'], dtype=int)
    prev_cells, anchor, jac_t, jac = None, None, [], []
    snaps = {}
    for t in range(WARM + MEAS + 1):
        if t > 0:
            px, py, th = step(px, py, th, cfg, rng, counts=counts)
            px, py, th, ids, next_id = turnover(
                px, py, th, ids, counts, cfg, rng, next_id)
            for i in ids:
                if i not in birth:
                    birth[int(i)] = t
            counts = np.zeros(len(px), dtype=int)
        if t < WARM or t % SAMPLE:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        if not cl:
            prev_cells = None
            continue
        tr = (max(cl, key=lambda c: len(c[0] & prev_cells))
              if prev_cells else max(cl, key=lambda c: len(c[1])))
        prev_cells = tr[0]
        mids = set(ids[tr[1]].tolist())
        if anchor is None and len(mids) >= 15:
            anchor = mids
        if anchor:
            jac.append(len(mids & anchor) / len(mids | anchor))
            jac_t.append(t)
        if t in SLICES:
            nx = int(np.ceil(L / cfg['r_int']))
            cx = (px // cfg['r_int']).astype(np.int64) % nx
            cy = (py // cfg['r_int']).astype(np.int64) % nx
            member = np.array([p in tr[0] for p in cy * nx + cx])
            snaps[t] = (px.copy(), py.copy(), member,
                        np.array([birth[int(i)] for i in ids]))

    fig = plt.figure(figsize=(15, 6.5), facecolor='#0d0d0f')
    gs = fig.add_gridspec(2, 4, height_ratios=[1.6, 1],
                          hspace=0.32, wspace=0.12)
    vmax = WARM + MEAS
    for k, t in enumerate(SLICES):
        ax = fig.add_subplot(gs[0, k])
        ax.set_facecolor('#0d0d0f')
        sx, sy, member, gens = snaps[t]
        cmx, cmy = cluster_cm(sx, sy, np.where(member)[0], L)
        vx = (sx - cmx + L / 2) % L
        vy = (sy - cmy + L / 2) % L
        ax.scatter(vx[~member], vy[~member], c='#555', s=7,
                   alpha=0.5, linewidths=0)
        ax.scatter(vx[member], vy[member], c=gens[member],
                   cmap='cividis', vmin=0, vmax=vmax, s=26,
                   linewidths=0.5, edgecolors='#eee')
        H = hull(np.column_stack([vx[member], vy[member]]))
        if len(H) > 2:
            Hc = np.vstack([H, H[:1]])
            ax.plot(Hc[:, 0], Hc[:, 1], color='#e8d44d', lw=1.3)
        ax.set_xlim(0, L); ax.set_ylim(0, L)
        ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f't={t}  ({member.sum()} атомов)', color='#ddd',
                     fontsize=10)
        for s in ax.spines.values():
            s.set_color('#3a3a40')

    ax4 = fig.add_subplot(gs[1, :])
    ax4.set_facecolor('#0d0d0f')
    ax4.plot(jac_t, jac, color='#7ea6e0', lw=1.6)
    for t in SLICES:
        ax4.axvline(t, color='#3a3a40', lw=0.7, ls=':')
    ax4.set_ylim(-0.02, 1.02)
    ax4.set_xlabel('тик', color='#999')
    ax4.set_ylabel('доля атомов-якоря', color='#999')
    ax4.set_title('та же граница — новые атомы (Jaccard к якорю '
                  'первого среза)', color='#ddd', fontsize=11)
    ax4.tick_params(colors='#888', labelsize=8)
    for s in ax4.spines.values():
        s.set_color('#3a3a40')
    fig.savefig('theseus.png', dpi=150, facecolor='#0d0d0f',
                bbox_inches='tight')
    print('saved; slices=%s jac=%.2f' % (list(snaps), jac[-1]))


if __name__ == '__main__':
    main()
