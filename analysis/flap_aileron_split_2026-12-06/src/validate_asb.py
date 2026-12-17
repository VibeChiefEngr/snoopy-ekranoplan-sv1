"""Independent cross-check: control derivatives, rate derivatives and lift slopes of my VLM vs AeroSandbox's VLM (different code, free air, wing alone), plus vs OpenFOAM tables."""
import numpy as np, math, json, aerosandbox as asb
from aircraft import *
out = {}
def wing_asb(yb, kind):
    xs = []
    def xs_at(y, cs=None):
        return asb.WingXSec(xyz_le=[XW - XCG + TAN * y, y, 0], chord=cw(y), airfoil=asb.Airfoil('naca0002'), control_surfaces=cs or [])
    hp = lambda y: 1 - TE / cw(y)
    ys = [0.0, 0.1485, yb, SEMI]
    cs = {0.1485: asb.ControlSurface(name='flap', symmetric=True, hinge_point=hp(0.23)), yb: asb.ControlSurface(name='ail', symmetric=False, hinge_point=hp(0.5 * (yb + SEMI)))}
    xsecs = [xs_at(0.0), xs_at(0.1485, [cs[0.1485]]), xs_at(yb, [cs[yb]]), xs_at(SEMI)]
    return asb.Airplane(wings=[asb.Wing(name='w', symmetric=True, xsecs=xsecs)], xyz_ref=[0, 0, 0], c_ref=MACm, b_ref=Bm, s_ref=S)
yb = 0.27375
ap = wing_asb(yb, 'ail'); op = asb.OperatingPoint(velocity=12.5, alpha=3.5)
def vlm(ap, defl=None):
    a = ap.with_control_deflections(defl) if defl else ap
    return asb.VortexLatticeMethod(a, op, spanwise_resolution=8, chordwise_resolution=8).run()
base = vlm(ap)
op2 = asb.OperatingPoint(atmosphere=asb.Atmosphere(altitude=0), velocity=12.5, alpha=3.5)
ap14 = None
h = 2.0; r2 = 1 / (2 * math.radians(h))
import wing as WG
apb = wing_asb(yb, 'ail')                                           # NACA 0002 section is fine for the VLM; AeroBuildup needs a real section -> rebuild with naca0014 (Clark-Y thickness)
def mk(code): return code
import re
ap14 = asb.Airplane(wings=[asb.Wing(name='w', symmetric=True, xsecs=[asb.WingXSec(xyz_le=x.xyz_le, chord=x.chord, airfoil=asb.Airfoil('naca0014'), control_surfaces=x.control_surfaces) for x in apb.wings[0].xsecs])], xyz_ref=[0, 0, 0], c_ref=MACm, b_ref=Bm, s_ref=S)
ab = lambda a: asb.AeroBuildup(a, op2).run()
asb_Clda = float(np.ravel(abs((ab(ap14.with_control_deflections({'ail': +h}))['Cl'] - ab(ap14.with_control_deflections({'ail': -h}))['Cl']) * r2))[0])
asb_CLdf = float(np.ravel((ab(ap14.with_control_deflections({'flap': +h}))['CL'] - ab(ap14.with_control_deflections({'flap': -h}))['CL']) * r2)[0])
# analytic 2-D strip (thin-airfoil tau, section slope 2 pi, no 3-D loss, eta = 1)
yy = np.linspace(0.27375, SEMI, 400); cc = np.array([cw(y) for y in yy]); tt = np.array([WG.tau(TE / c_) for c_ in cc])
strip2d = 2 * 2 * math.pi * np.trapezoid(tt * cc * yy, yy) / (S * Bm)
yf = np.linspace(0.1485, 0.27375, 400); cf_ = np.array([cw(y) for y in yf]); tf = np.array([WG.tau(TE / c_) for c_ in cf_]); strip2d_f = 2 * 2 * math.pi * np.trapezoid(tf * cf_, yf) / S
m = Model(hc=None, parts=('wing',), CLt=0, alpha0=math.radians(3.5), y_b=yb)
ca = control(m, {'ail_R': -1, 'ail_L': +1}); cf = control(m, {'flap': 1})
stab = asb.VortexLatticeMethod(ap, op, spanwise_resolution=8, chordwise_resolution=8).run_with_stability_derivatives()
mine = derivatives(m)
rows = [('Cl_da: mine VLM(eta=1) vs 2-D strip (upper bound)', ca[3], strip2d), ('Cl_da: mine VLM(eta=1) vs ASB AeroBuildup', ca[3], asb_Clda), ('CL_df: mine VLM(eta=1) vs 2-D strip', cf[0], strip2d_f), ('CL_df: mine VLM(eta=1) vs ASB AeroBuildup', cf[0], asb_CLdf),
        ('CL_alpha wing', mine['CL_a'], float(stab['CLa'])), ('Cl_p wing', mine['Cl_p'], float(stab['Clp'])), ('Cn_p wing', mine['Cn_p'], float(stab['Cnp'])), ('Cl_beta wing', mine['Cl_b'], float(stab['Clb'])), ('Cm_q wing', mine['Cm_q'], float(stab['Cmq']))]
print('%-48s %10s %10s %8s' % ('quantity', 'mine', 'AeroSandbox', 'diff %'))
res = []
for n, a, b_ in rows:
    print('%-48s %10.4f %10.4f %+7.1f' % (n, a, b_, 100 * (a - b_) / abs(b_))); res.append(dict(q=n, mine=float(a), asb=float(b_), pct=float(100 * (a - b_) / abs(b_))))
# OpenFOAM comparison of whole-aircraft lift slope and Cm slope (VLM with tail/fin, no hull), from t_ge.py logic
import csv
R = {r['case']: r for r in csv.DictReader(open('<repo>/flight_sw/turn_scenarios_2026-12-06/model/data/of_cases.csv'))}
fv = lambda c, k: float(R[c][k]); a1, a2 = math.radians(1.5), math.radians(4.0)
of = lambda c1, c2, k: (fv(c2, k) - fv(c1, k)) / (a2 - a1)
oc = []
for n, hc, c1, c2 in (('free', None, 'free_a15', 'free_a40'), ('h/c 0.5', 0.5, 'h050_a15', 'h050_a40'), ('h/c 0.3', 0.3, 'h030_a15', 'h030_a40'), ('h/c 0.2', 0.2, 'h020_a15', 'h020_a40')):
    ma = Model(hc=hc, CLt=0, alpha0=math.radians(3.5)); d = derivatives(ma)
    oc.append(dict(case=n, CLa_vlm=d['CL_a'], CLa_of=of(c1, c2, 'Cl_all'), CLa_pct=100 * (d['CL_a'] / of(c1, c2, 'Cl_all') - 1), Cma_vlm=d['Cm_a'], Cma_of=of(c1, c2, 'Cm_all'), Cma_pct=100 * (d['Cm_a'] / of(c1, c2, 'Cm_all') - 1)))
    print(oc[-1])
json.dump(dict(asb=res, of=oc), open('../outputs/validation_vs_independent.json', 'w'), indent=1)
