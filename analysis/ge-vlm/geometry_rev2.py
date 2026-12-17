"""geometry_rev2.py - patch geometry.py with the REV 2 CAD planform (cad/src/rev2/params2.py via ../../shared_params.json).

Import this BEFORE analysis.py. Wing is unchanged (span 1.05, S 0.3384, taper .65, 15 deg LE sweep, root LE at x=0 here).
Tail (rev 2, traced from the A-90 3-view): span 0.876, c_root 0.241, c_tip 0.0665, LE sweep 45 deg, AR 5.7,
root LE 0.8398 m aft of the wing root LE (CAD x 1447.75 - 608), height 0.362 m above the wing bottom plane.
Extra kwarg for build()/run_case(): tail_inc = tail incidence [deg] (default -2).
"""
import json, os
import geometry as G
SH = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'shared_params.json')))
_old_dims = G.a90_dims
T = SH['tailplane']; W = SH['wing']
G.ASSUME['tail_le_sweep_deg'] = T['le_sweep_deg']

def a90_dims_rev2(scale=G.SCALE, taper=None):
    d = _old_dims(scale, taper)
    bt, crt, ctt = T['span_m'], T['root_chord_m'], T['tip_chord_m']
    St = 0.5 * (crt + ctt) * bt
    mact, ymact, xlemact = G.mac_of(bt, crt, ctt, T['le_sweep_deg'])
    xt0 = T['x_le_root_m'] - W['x_le_root_m']
    lt = (xt0 + xlemact + 0.25 * mact) - (d['xle_mac'] + 0.25 * d['mac'])
    d.update(bt=bt, St=St, crt=crt, ctt=ctt, mact=mact, xt0=xt0, lt=lt, zt=T['z_m'], Vh=St * lt / (d['S'] * d['mac']))
    return d
G.a90_dims = a90_dims_rev2

_old_build = G.build
def build_rev2(config, h, theta_deg, tail_inc=None, **kw):
    if tail_inc is not None:
        G.ASSUME['tail_incidence_deg'] = tail_inc
    try:
        return _old_build(config, h, theta_deg, **kw)
    finally:
        G.ASSUME['tail_incidence_deg'] = -2.0
G.build = build_rev2

if __name__ == '__main__':
    d = a90_dims_rev2()
    print({k: round(float(v), 4) for k, v in d.items()})
