"""control_surfaces.py - 1:30 A-90 control-surface geometry + thin-airfoil hinge-moment
coefficients -> data/control_surfaces.csv (read by src/electrical.jl).

Geometry: wing/tail from ../analysis/ge-vlm/geometry.py (a90_dims). Fin, flap/aileron/elevator
chord ratios and spans are ASSUMPTIONS (A-90 drawings, scaled 1:30; see README_electrical).
Hinge coefficients: 2-D thin-airfoil theory (Glauert), solved numerically for a plain flap of
chord ratio E with the hinge at its leading edge, no gap, no aero balance. Ch_alpha is reduced by
the 3-D lift-slope factor AR/(AR+2); Ch_delta is kept at its 2-D value (thin-airfoil theory
over-predicts both by ~1.3-2x versus wind-tunnel data, so this is conservative).
Sign: Ch > 0 tends to deflect the surface trailing-edge DOWN. Hinge moment H = Ch q S_f c_f.
"""
import sys, os, csv, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'analysis', 'ge-vlm'))

def hinge_coeffs(E, n=4000):
    """2-D thin-airfoil Ch_alpha, Ch_delta [1/rad] and Cl_delta for a plain flap, chord ratio E."""
    xh = 1 - E
    th = (np.arange(n) + 0.5) * np.pi / n            # midpoint rule in Glauert angle
    x = 0.5 * (1 - np.cos(th)); dx = 0.5 * np.sin(th) * np.pi / n
    def dcp(alpha, delta):
        slope = np.where(x > xh, -delta, 0.0)        # dz/dx, TE-down deflection
        A0 = alpha - np.sum(slope) / n
        N = 200
        An = [2 / n * np.sum(slope * np.cos(k * th)) for k in range(1, N + 1)]
        cp = 4 * A0 * (1 + np.cos(th)) / np.sin(th)
        for k, a in enumerate(An, 1):
            cp += 4 * a * np.sin(k * th)
        return cp
    def ch(alpha, delta):
        cp = dcp(alpha, delta); m = x > xh
        return -np.sum(cp[m] * (x[m] - xh) * dx[m]) / E**2, np.sum(cp * dx)
    cha, _ = ch(1.0, 0.0); chd, cld = ch(0.0, 1.0)
    return cha, chd, cld

SP = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'shared_params.json')))   # rev 2.1 CAD values
CSd = SP['control_surfaces']; TP = SP['tailplane']; FN = SP['fin']; WG = SP['wing']
wing_AR = WG['span_m'] ** 2 / WG['area_m2']; tail_AR = TP['AR']; fin_AR = 2 * FN['height_m'] ** 2 / (FN['area_m2'])   # T-tail endplate -> effective AR x2
note = {'elevator': 'T-tail elevator, 2 halves split by fin (1 servo each); rev 2 tail AR %.1f' % tail_AR,
        'rudder': 'fin rudder 198 mm (deck->tailplane), 30 % chord; T-tail endplate -> effective AR x2',
        'flap': 'inboard TE flap y 150-291 mm, EDF-assist takeoff/landing (down only)', 'aileron': 'outboard aileron y 291-525 mm (roll; in GE also height trim)'}
HOST_AR = dict(elevator=tail_AR, rudder=fin_AR, flap=wing_AR, aileron=wing_AR); DMAX = dict(elevator=20, rudder=25, flap=30, aileron=20)
surfs = [(k, CSd[k]['qty'], CSd[k]['span_m'], CSd[k]['host_chord_m'], CSd[k]['E'], HOST_AR[k], DMAX[k], note[k]) for k in ('elevator', 'rudder', 'flap', 'aileron')]
rows = []
for name, qty, span, chost, E, AR, dmax, note in surfs:
    cha2, chd, cld = hinge_coeffs(E)
    cha = cha2 * AR / (AR + 2)
    cf = E * chost
    rows.append(dict(surface=name, qty=qty, span_m=round(span, 4), host_chord_m=round(chost, 4), E=E,
                     cf_m=round(cf, 4), Sf_m2=round(span * cf, 5), AR=round(AR, 2),
                     Ch_alpha_2d=round(cha2, 4), Ch_alpha=round(cha, 4), Ch_delta=round(chd, 4),
                     Cl_delta_2d=round(cld, 3), dmax_deg=dmax, note=note))
# bow EDF outlet deflector: not an aerodynamic flap - jet-turning load, handled in electrical.jl
rows.append(dict(surface='outlet', qty=2, span_m=0.05, host_chord_m=0.06, E=1.0, cf_m=0.03, Sf_m2=0.0015, AR=0,
                 Ch_alpha_2d=0, Ch_alpha=0, Ch_delta=0, Cl_delta_2d=0, dmax_deg=40,
                 note='swivelling bow-EDF exhaust outlet (pivot 10 mm off jet axis), load = jet thrust x offset'))
out = os.path.join(os.path.dirname(__file__), '..', 'data', 'control_surfaces.csv')
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
print('check E=0.3 2-D:', [round(v, 3) for v in hinge_coeffs(0.3)], '(expect Cl_delta ~3.4-3.5/rad; Ch_d ~ -0.8..-0.9)')
