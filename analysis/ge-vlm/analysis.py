"""analysis.py - run one VLM case and reduce to coefficients."""
import numpy as np
import gevlm
from geometry import build

U = 15.0      # m/s (coefficients are speed-independent in potential flow)
RHO = 1.225


def run_case(h, theta, ground=True, **kw):
    surfs, ref = build(h=h, theta_deg=theta, **kw)
    L = gevlm.build_lattice(surfs)
    Vinf = np.array([U, 0, 0.0])
    G = gevlm.solve(L, Vinf, ground=ground)
    _, _, Fz_s, (mid, Fseg, owner) = gevlm.forces(L, G, Vinf, RHO, ground, ref=ref['ref'])
    # Endplate panels: drop their KJ forces from lift and pitching moment. On a thin
    # vertical plate the only physical pressure force is lateral (cancels by symmetry);
    # the z-force KJ finds there is potential-flow suction at the sharp bottom edge,
    # which a real sharp edge does not sustain. (Size is reported as CL_endplate.)
    sid = L['surf_id'][owner]
    ep_ids = [i for i, s in enumerate(surfs) if s.name == 'endplate']
    keep = ~np.isin(sid, ep_ids)
    F = Fseg[keep].sum(0)
    M = np.cross(mid[keep] - ref['ref'], Fseg[keep]).sum(0)
    Lt, Dt = gevlm.trefftz(L, G, U, RHO, ground)
    q = 0.5 * RHO * U ** 2
    S, c = ref['Sref'], ref['cref']
    names = [s.name for s in surfs]
    out = dict(h=h, theta=theta, CL=F[2] / (q * S), CD_nf=F[0] / (q * S),
               CL_tz=Lt / (q * S), CDi=Dt / (q * S),
               Cm=M[1] / (q * S * c),          # about wing MAC LE, nose-up +
               cref=c, Sref=S, bref=ref['bref'])
    for nm in set(names):
        out['CL_' + nm] = sum(Fz_s[i] for i, n in enumerate(names) if n == nm) / (q * S)
    return out


def derivatives(h, theta, dth=0.25, dh_rel=0.05, dh_min=0.0025, **kw):
    """Central differences at constant lowest-TE clearance (theta) and constant
    pitch (h). Returns base + derivatives + aero centres (fraction of cref aft of
    the wing MAC leading edge)."""
    b = run_case(h, theta, **kw)
    tp, tm = run_case(h, theta + dth, **kw), run_case(h, theta - dth, **kw)
    dh = max(dh_rel * h, dh_min)
    hm = max(h - dh, 0.5 * h)
    hp, hmn = run_case(h + dh, theta, **kw), run_case(hm, theta, **kw)
    dthr = np.radians(2 * dth)
    CLth = (tp['CL'] - tm['CL']) / dthr; Cmth = (tp['Cm'] - tm['Cm']) / dthr
    CLh = (hp['CL'] - hmn['CL']) / (h + dh - hm); Cmh = (hp['Cm'] - hmn['Cm']) / (h + dh - hm)
    # centre of the incremental lift, aft of MAC LE (x aft): X = -dCm/dCL
    b.update(CL_th=CLth, Cm_th=Cmth, CL_h=CLh, Cm_h=Cmh,
             X_th=-Cmth / CLth, X_h=-Cmh / CLh)
    # Irodov (book x points upstream): SSM = x_h - x_theta = X_th - X_h  (>0 stable)
    b['SSM'] = b['X_th'] - b['X_h']
    return b
