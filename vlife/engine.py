"""vlife — velocity-native particle world (Vicsek steering).

Positions change ONLY by stepping along the heading. Steering is a
vector sum: alignment (mean neighbor heading) + cohesion (toward
neighbors beyond r_rep) + repulsion (away from neighbors within
r_rep). No positional forces — the lesson of c12-46: motility must
be native to the physics, not injected into an equilibrium.
"""
import numpy as np

CFG = dict(
    N=1200, L=56.0, v0=1.0,
    r_int=3.0,
    r_rep=1.2,
    wa=1.0, wc=0.3, wr=0.8,
    eta=0.3,
)


def min_image(d, L):
    return d - L * np.round(d / L)


def step(px, py, th, cfg, rng, cells=None):
    L, cs = cfg['L'], cfg['r_int']
    nx = int(np.ceil(L / cs))
    if cells is None:
        cells = {}
        cx = (px // cs).astype(np.int64) % nx
        cy = (py // cs).astype(np.int64) % nx
        for i in range(len(px)):
            cells.setdefault(int(cy[i]) * nx + int(cx[i]), []).append(i)
    N = len(px)
    th_new = th.copy()
    for key, members in cells.items():
        cy0, cx0 = divmod(key, nx)
        nb = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                k = ((cy0 + dy) % nx) * nx + ((cx0 + dx) % nx)
                if k in cells:
                    nb.append(cells[k])
        cand = np.concatenate(nb)
        m = np.array(members)
        dx = min_image(px[cand][None, :] - px[m][:, None], L)
        dy = min_image(py[cand][None, :] - py[m][:, None], L)
        r2 = dx * dx + dy * dy
        mask = (r2 <= cfg['r_int'] ** 2)
        np.fill_diagonal(mask, False)
        align = np.zeros(len(m), complex)
        coh = np.zeros(len(m), complex)
        rep = np.zeros(len(m), complex)
        for a in range(len(m)):
            js = cand[mask[a]]
            if len(js) == 0:
                continue
            align[a] = np.exp(1j * th[js]).sum()
            phi = np.arctan2(dy[a][mask[a]], dx[a][mask[a]])
            near = r2[a][mask[a]] <= cfg['r_rep'] ** 2
            coh[a] = np.exp(1j * phi[~near]).sum() if (~near).any() else 0
            rep[a] = np.exp(1j * phi[near]).sum() if near.any() else 0
        steer = cfg['wa'] * align + cfg['wc'] * coh - cfg['wr'] * rep
        ok = np.abs(steer) > 1e-9
        th_new[m[ok]] = np.angle(steer[ok])
    th_new += rng.uniform(-cfg['eta'], cfg['eta'], N)
    px = (px + cfg['v0'] * np.cos(th_new)) % L
    py = (py + cfg['v0'] * np.sin(th_new)) % L
    return px, py, th_new


def occupancy(px, py, L, cs):
    """Set of occupied grid cells at resolution cs."""
    nx = int(np.ceil(L / cs))
    ids = (py // cs).astype(np.int64) % nx * nx + (px // cs).astype(np.int64) % nx
    return set(ids.tolist()), nx


def label_clusters(px, py, L, cs, min_size=8):
    """Connected components of occupied cells (8-conn).
    Returns list of clusters: each is (set_of_cell_ids, member_idx)."""
    occ, nx = occupancy(px, py, L, cs)
    cx = (px // cs).astype(np.int64) % nx
    cy = (py // cs).astype(np.int64) % nx
    pid = cy * nx + cx
    cell_members = {}
    for i in range(len(px)):
        cell_members.setdefault(int(pid[i]), []).append(i)
    seen = set()
    clusters = []
    for c in occ:
        if c in seen:
            continue
        comp, stack = {c}, [c]
        seen.add(c)
        cy0, cx0 = divmod(c, nx)
        while stack:
            cur = stack.pop()
            a, b = divmod(cur, nx)
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    if da == 0 and db == 0:
                        continue
                    k = ((a + da) % nx) * nx + ((b + db) % nx)
                    if k in occ and k not in seen:
                        seen.add(k)
                        comp.add(k)
                        stack.append(k)
        members = []
        for cell in comp:
            members.extend(cell_members[cell])
        if len(members) >= min_size:
            clusters.append((comp, np.array(members)))
    return clusters


def cluster_cm(px, py, members, L):
    """Torus-aware CM via min-image around first member."""
    refx, refy = px[members[0]], py[members[0]]
    dx = min_image(px[members] - refx, L)
    dy = min_image(py[members] - refy, L)
    return (refx + dx.mean()) % L, (refy + dy.mean()) % L


def run(cfg, warmup=300, measure=700, sample=5, seed=7):
    """Returns per-frame metrics: time, n_clusters, largest_size,
    and the unwrapped CM path of the tracked largest cluster."""
    rng = np.random.default_rng(seed)
    L = cfg['L']
    px = rng.uniform(0, L, cfg['N'])
    py = rng.uniform(0, L, cfg['N'])
    th = rng.uniform(-np.pi, np.pi, cfg['N'])
    for t in range(warmup):
        px, py, th = step(px, py, th, cfg, rng)
    frames, cm_path, prev_cells = [], [], None
    for t in range(measure):
        px, py, th = step(px, py, th, cfg, rng)
        if t % sample:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        sizes = sorted((len(m) for _, m in cl), reverse=True)
        # track cluster with max cell overlap vs previous frame
        track = None
        if cl:
            if prev_cells is None:
                track = max(cl, key=lambda c: len(c[1]))
            else:
                track = max(cl, key=lambda c: len(c[0] & prev_cells))
                if len(track[0] & prev_cells) == 0:
                    track = max(cl, key=lambda c: len(c[1]))
            prev_cells = track[0]
            cm = cluster_cm(px, py, track[1], L)
            if cm_path:
                dx = min_image(cm[0] - cm_path[-1][0], L)
                dy = min_image(cm[1] - cm_path[-1][1], L)
                cm_path.append((cm_path[-1][0] + dx,
                                cm_path[-1][1] + dy))
            else:
                cm_path.append(cm)
        frames.append(dict(t=t, ncl=len(cl), s1=sizes[0] if sizes else 0,
                           sizes=sizes[:5]))
    return frames, np.array(cm_path)
