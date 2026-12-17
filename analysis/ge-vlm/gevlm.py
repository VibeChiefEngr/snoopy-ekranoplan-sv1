"""gevlm.py - vortex-ring lattice method (VLM) with a ground plane (mirror images).

Coordinates (SI, metres): x aft (free stream along +x), y to starboard, z up.
Ground plane is z = 0. Every vortex segment gets a mirror image at z -> -z with
circulation -Gamma, which makes w = 0 on the ground (Katz & Plotkin, Low-Speed
Aerodynamics, 2nd ed., sec. 12.3 + image method).

Surfaces are ruled quadrilateral lattices given by a (ni+1, nj+1, 3) array of
corner points; index i runs chordwise (LE -> TE), j runs spanwise or vertically.
Each panel carries a vortex ring whose leading segment sits on the panel's 1/4
line and whose collocation point is at the panel's 3/4 point (K&P sec. 12.3).
The last ring of each strip is closed at TE + 1/4 panel and continues into a
single long, flat wake ring running parallel to the ground (+x) to x_far.

Forces: Kutta-Joukowski on every bound segment with the full local velocity
(free stream + all induced, including images), so the ground-image bound vortex
"chord-dominated" effect on lift and moment is captured.
Induced drag: Trefftz plane with 2-D point vortices of the far wake and their
images (robust for endplates/vertical surfaces).
"""
import numpy as np

RCORE = 1e-6  # m, Rankine-like cutoff for points on a filament


def seg_velocity(P, A, B, rcore=RCORE):
    """Velocity at points P (M,3) induced by straight segments A->B (N,3) of unit
    circulation (Biot-Savart). Returns (M,N,3)."""
    r1 = P[:, None, :] - A[None, :, :]
    r2 = P[:, None, :] - B[None, :, :]
    r0 = B - A
    c = np.cross(r1, r2)
    c2 = np.einsum('mnk,mnk->mn', c, c)
    n1 = np.linalg.norm(r1, axis=2)
    n2 = np.linalg.norm(r2, axis=2)
    dot = np.einsum('nk,mnk->mn', r0, r1 / np.maximum(n1, rcore)[..., None]
                    - r2 / np.maximum(n2, rcore)[..., None])
    L2 = np.einsum('nk,nk->n', r0, r0)
    bad = (c2 < (rcore ** 2) * L2[None, :]) | (n1 < rcore) | (n2 < rcore)
    K = np.where(bad, 0.0, dot / (4 * np.pi * np.where(bad, 1.0, c2)))
    return K[..., None] * c


class Surface:
    def __init__(self, name, corners, wake=True):
        self.name = name
        self.C = np.asarray(corners, float)  # (ni+1, nj+1, 3)
        self.wake = wake


def build_lattice(surfaces, x_far=None):
    """Turn surfaces into rings. Returns dict of arrays."""
    rings, coll, normals, area, surf_id, is_te, strip = [], [], [], [], [], [], []
    wake_rings, wake_owner = [], []
    allx = np.concatenate([s.C[..., 0].ravel() for s in surfaces])
    if x_far is None:
        x_far = allx.max() + 60.0 * (allx.max() - allx.min() + 1.0)
    n0 = 0
    for sid, s in enumerate(surfaces):
        C = s.C
        ni, nj = C.shape[0] - 1, C.shape[1] - 1
        # quarter lines: point along each j-line at panel i's 1/4
        Q = C[:-1] + 0.25 * (C[1:] - C[:-1])                    # (ni, nj+1)
        Qte = C[-1] + 0.25 * (C[-1] - C[-2])                    # TE + 1/4 panel
        Q = np.concatenate([Q, Qte[None]], axis=0)              # (ni+1, nj+1)
        T = C[:-1] + 0.75 * (C[1:] - C[:-1])                    # 3/4 points on j-lines
        for i in range(ni):
            for j in range(nj):
                a, b = Q[i, j], Q[i, j + 1]
                cpt, d = Q[i + 1, j + 1], Q[i + 1, j]
                rings.append([a, b, cpt, d])   # a->b->c->d->a
                coll.append(0.5 * (T[i, j] + T[i, j + 1]))
                p1, p2, p3, p4 = C[i, j], C[i, j + 1], C[i + 1, j + 1], C[i + 1, j]
                nv = np.cross(p3 - p1, p2 - p4)
                area.append(0.5 * np.linalg.norm(nv))
                normals.append(nv / np.linalg.norm(nv))
                surf_id.append(sid)
                is_te.append(i == ni - 1)
                strip.append((sid, j))
        if s.wake:
            for j in range(nj):
                a, b = Q[ni, j], Q[ni, j + 1]
                b2 = np.array([x_far, b[1], b[2]]); a2 = np.array([x_far, a[1], a[2]])
                wake_rings.append([a, b, b2, a2])
                wake_owner.append(n0 + (ni - 1) * nj + j)
        n0 += ni * nj
    L = dict(rings=np.array(rings), coll=np.array(coll), normals=np.array(normals),
             area=np.array(area), surf_id=np.array(surf_id), is_te=np.array(is_te),
             wake=np.array(wake_rings).reshape(-1, 4, 3), wake_owner=np.array(wake_owner, int))
    # normals: make the main lifting surfaces point "up" (+z) and endplates outboard
    return L


def _ring_segments(R):
    A = R[:, [0, 1, 2, 3], :]
    B = R[:, [1, 2, 3, 0], :]
    return A, B


def influence(P, R, ground=True, chunk=None):
    """Velocity at P (M,3) from rings R (N,4,3) of unit circulation (+ images)."""
    A, B = _ring_segments(R)
    V = np.zeros((P.shape[0], R.shape[0], 3))
    for k in range(4):
        V += seg_velocity(P, A[:, k], B[:, k])
        if ground:
            Ai = A[:, k] * [1, 1, -1]; Bi = B[:, k] * [1, 1, -1]
            V -= seg_velocity(P, Ai, Bi)
    return V


def solve(L, Vinf, ground=True):
    """Vinf: free-stream vector (3,). Returns circulation per ring."""
    P, n = L['coll'], L['normals']
    V = influence(P, L['rings'], ground)
    if len(L['wake']):
        Vw = influence(P, L['wake'], ground)
        V[:, L['wake_owner']] += Vw          # wake owners are unique per strip
    Amat = np.einsum('mnk,mk->mn', V, n)
    rhs = -n @ Vinf
    G = np.linalg.solve(Amat, rhs)
    return G


def velocity_at(Pts, L, G, Vinf, ground=True):
    Gw = G[L['wake_owner']] if len(L['wake']) else np.zeros(0)
    V = np.einsum('mnk,n->mk', influence(Pts, L['rings'], ground), G)
    if len(Gw):
        V += np.einsum('mnk,n->mk', influence(Pts, L['wake'], ground), Gw)
    return V + Vinf


def forces(L, G, Vinf, rho=1.225, ground=True, ref=np.zeros(3)):
    """Kutta-Joukowski on all bound segments (skipping TE-closing segments, which
    cancel against the wake). Returns total force (3,), moment about ref (3,),
    per-surface z-force, and per-segment force arrays."""
    R = L['rings']
    A, B = _ring_segments(R)
    use = np.ones((R.shape[0], 4), bool)
    use[L['is_te'], 2] = False            # segment c->d is the TE closing segment
    owner = np.repeat(np.arange(R.shape[0])[:, None], 4, 1)[use]
    Aa, Bb = A[use], B[use]
    mid = 0.5 * (Aa + Bb)
    V = velocity_at(mid, L, G, Vinf, ground)
    dl = Bb - Aa
    F = rho * G[owner][:, None] * np.cross(V, dl)
    M = np.cross(mid - ref, F)
    Fz_surf = np.bincount(L['surf_id'][owner], weights=F[:, 2])
    return F.sum(0), M.sum(0), Fz_surf, (mid, F, owner)


def trefftz(L, G, Vinf_mag, rho=1.225, ground=True):
    """Trefftz-plane induced drag and lift from the far wake (2-D point vortices).
    Each wake ring j spans edge a->b in the (y,z) plane; far downstream its
    side legs are infinite line vortices."""
    W = L['wake']
    if len(W) == 0:
        return 0.0, 0.0
    Gw = G[L['wake_owner']]
    a = W[:, 0, 1:]; b = W[:, 1, 1:]           # (y,z) of strip edges at the TE
    # ring a->b->b2->a2: leg b->b2 runs +x with +G, leg a2->a runs -x (=-G along +x)
    pv = np.concatenate([b, a]); gv = np.concatenate([Gw, -Gw])
    if ground:
        pv = np.concatenate([pv, pv * [1, -1]]); gv = np.concatenate([gv, -gv])
    mids = 0.5 * (a + b)
    r = mids[:, None, :] - pv[None, :, :]
    r2 = np.maximum((r ** 2).sum(-1), 1e-12)
    vy = (-r[..., 1]) * gv / (2 * np.pi * r2)
    vz = (r[..., 0]) * gv / (2 * np.pi * r2)
    v = np.stack([vy.sum(1), vz.sum(1)], -1)
    ds = b - a                                   # segment vector in (y,z)
    # lift: rho V sum G dy ; drag: -(rho/2) sum G (v x ds)_x  -> v_n with n = (-dz, dy)
    Lft = rho * Vinf_mag * np.sum(Gw * ds[:, 0])
    vn = v[:, 1] * ds[:, 0] - v[:, 0] * ds[:, 1]   # w*dy - v*dz
    Di = -0.5 * rho * np.sum(Gw * vn)
    return Lft, Di
