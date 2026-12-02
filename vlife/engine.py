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


def step(px, py, th, cfg, rng, cells=None, counts=None, v=None,
         wca=None):
    L, cs = cfg['L'], cfg['r_int']
    nx = int(np.ceil(L / cs))
    if cells is None:
        cells = {}
        cx = (px // cs).astype(np.int64) % nx
        cy = (py // cs).astype(np.int64) % nx
        for i in range(len(px)):
            cells.setdefault(int(cy[i]) * nx + int(cx[i]), []).append(i)
    N = len(px)
    if counts is not None:
        counts[:] = 0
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
        cone = cfg.get('cone', np.pi)
        for a in range(len(m)):
            sel = mask[a]
            js = cand[sel]
            phi_a = np.arctan2(dy[a][sel], dx[a][sel])
            rr = np.hypot(dx[a][sel], dy[a][sel])
            if cone < np.pi:
                ahead = np.abs(np.angle(
                    np.exp(1j * (phi_a - th[m[a]])))) <= cone
                js, phi_a, rr = js[ahead], phi_a[ahead], rr[ahead]
            if counts is not None:
                counts[m[a]] += len(js)
            if len(js) == 0:
                continue
            align[a] = np.exp(1j * th[js]).sum()
            near = rr <= cfg['r_rep']
            coh[a] = np.exp(1j * phi_a[~near]).sum() if (~near).any() else 0
            rep[a] = np.exp(1j * phi_a[near]).sum() if near.any() else 0
        wcv = cfg['wc'] if wca is None else wca[m]
        steer = cfg['wa'] * align + wcv * coh - cfg['wr'] * rep
        ok = np.abs(steer) > 1e-9
        th_new[m[ok]] = np.angle(steer[ok])
    th_new += rng.uniform(-cfg['eta'], cfg['eta'], N)
    if v is None:
        v = cfg['v0']
    px = (px + v * np.cos(th_new)) % L
    py = (py + v * np.sin(th_new)) % L
    return px, py, th_new


def turnover(px, py, th, ids, counts, cfg, rng, next_id,
             extras=None):
    """Particle metabolism: deaths at rate p_die; births at rate
    p_birth, suppressed where local density >= n_cap (logistic on
    crowding). Child inherits parent heading + jitter AND parent
    extras (sort, v, wc...). Returns updated arrays + next_id +
    updated extras list."""
    L = cfg['L']
    die = rng.random(len(px)) < cfg['p_die']
    px, py, th, ids = px[~die], py[~die], th[~die], ids[~die]
    counts = counts[~die]
    if extras is not None:
        extras = [e[~die] for e in extras]
    can = counts < cfg['n_cap']
    born = (rng.random(len(px)) < cfg['p_birth']) & can
    if len(px) >= cfg.get('n_max', 600):
        born[:] = False
    nnew = int(born.sum())
    if nnew:
        cx = px[born] + rng.normal(0, 0.4, nnew)
        cy = py[born] + rng.normal(0, 0.4, nnew)
        cth = th[born] + rng.uniform(-0.3, 0.3, nnew)
        px = np.concatenate([px, cx]) % L
        py = np.concatenate([py, cy]) % L
        th = np.concatenate([th, cth])
        ids = np.concatenate([ids, np.arange(next_id, next_id + nnew)])
        if extras is not None:
            extras = [np.concatenate([e, e[born]]) for e in extras]
        next_id += nnew
    return px, py, th, ids, next_id, extras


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
    snaps = []
    for t in range(measure):
        px, py, th = step(px, py, th, cfg, rng)
        if cfg.get('verbose') and t % 200 == 0:
            print(f'  step {t}/{measure}', flush=True)
        if t % sample:
            continue
        if cfg.get('snap_path'):
            snaps.append((px.copy(), py.copy(), th.copy()))
        if cfg.get('nocluster'):
            frames.append(dict(t=t, ncl=0, s1=0, sizes=[],
                               pol=float(abs(np.exp(1j*th).mean())),
                               nparts=len(th)))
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
                           sizes=sizes[:5],
                           pol=float(abs(np.exp(1j*th).mean())),
                           nparts=len(th)))
    if cfg.get('snap_path') and snaps:
        np.savez_compressed(cfg['snap_path'], snaps=np.array(snaps, dtype=object))
    return frames, np.array(cm_path), (px.copy(), py.copy(), th.copy())


def fast_step(px, py, th, cfg, rng):
    """Полновекторный шаг: O(N^2) матрицы вместо cell-list.
    Семантика step() один-в-один: align по соседям в r_int,
    cohesion к дальним, repulsion от ближних (r_rep), шум после.
    При N~1200 полная матрица 11MB — дешевле python-циклов."""
    L = cfg['L']
    dx = min_image(px[None, :] - px[:, None], L)
    dy = min_image(py[None, :] - py[:, None], L)
    r2 = dx * dx + dy * dy
    mask = r2 <= cfg['r_int'] ** 2
    np.fill_diagonal(mask, False)
    phi = np.arctan2(dy, dx)
    rr = np.sqrt(r2)
    near = mask & (rr <= cfg['r_rep'])
    far = mask & ~near
    ejt = np.exp(1j * th)
    align = (mask * ejt[None, :]).sum(axis=1)
    ejp = np.exp(1j * phi)
    coh = (far * ejp).sum(axis=1)
    rep = (near * ejp).sum(axis=1)
    steer = cfg['wa'] * align + cfg['wc'] * coh - cfg['wr'] * rep
    th_new = th.copy()
    ok = np.abs(steer) > 1e-9
    th_new[ok] = np.angle(steer[ok])
    th_new = th_new + rng.uniform(-cfg['eta'], cfg['eta'], len(th))
    v = cfg['v0']
    return (px + v * np.cos(th_new)) % L, (py + v * np.sin(th_new)) % L, th_new
