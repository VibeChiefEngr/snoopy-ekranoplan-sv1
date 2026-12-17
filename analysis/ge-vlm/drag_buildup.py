"""drag_buildup.py - zero-lift (parasite) drag estimate for the 1:30 model, C_x0
referred to wing area S. Component build-up (Raymer-style form factors). All SI."""
import numpy as np
from geometry import a90_dims

NU = 1.5e-5      # m^2/s, air at ~15-20 C


def cf(Re, lam_frac):
    """Blend of laminar Blasius and turbulent (Prandtl 1/5-power) flat-plate Cf."""
    return lam_frac * 1.328 / np.sqrt(Re) + (1 - lam_frac) * 0.074 / Re ** 0.2


def buildup(U=15.0):
    d = a90_dims(); S = d['S']
    comps = []
    # name, wetted area m^2, ref length m, laminar fraction, form factor
    tc = 0.12
    comps.append(('wing (t/c 12%, balsa/film)', 2.04 * S * 0.95, d['mac'], 0.5, 1 + 2 * tc + 60 * tc ** 4))
    L, D = 58.1 / 30, 4.8 / 30          # hull length; equivalent diameter (assumed 4.8 m full scale)
    f = L / D
    comps.append(('hull (boxy, planing steps)', np.pi * D * L * 0.8, L, 0.1, (1 + 60 / f ** 3 + f / 400) * 1.25))
    comps.append(('horizontal tail', 2.04 * d['St'], d['mact'], 0.5, 1 + 2 * 0.09 + 60 * 0.09 ** 4))
    comps.append(('fin (assumed 70 m^2 full scale)', 2.04 * 70 / 900, 6.0 / 30, 0.5, 1.2))
    comps.append(('tip floats / endplates (2x)', 2 * 2 * 0.6 * d['ct'] * 0.06, 0.6 * d['ct'], 0.3, 1.3))
    rows, tot = [], 0.0
    for nm, Sw, l, lf, FF in comps:
        Re = U * l / NU
        c = cf(Re, lf) * FF * Sw / S
        rows.append((nm, Sw, Re, cf(Re, lf), FF, c)); tot += c
    misc = 0.004   # cruise-motor nacelle on fin, nose EDF inlets/outlets, hinge gaps
    total = (tot + misc) * 1.10   # +10% interference
    return rows, misc, total, S


if __name__ == '__main__':
    rows, misc, total, S = buildup()
    for r in rows:
        print(f'{r[0]:34s} Swet={r[1]:.3f} m2  Re={r[2]:.2e}  Cf={r[3]:.4f}  FF={r[4]:.2f}  dCx0={r[5]:.4f}')
    print(f'misc {misc:.4f}; total incl. 10% interference: Cx0 = {total:.4f} (S = {S:.4f} m^2)')
