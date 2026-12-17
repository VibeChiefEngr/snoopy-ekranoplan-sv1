"""validate.py - free-air and ground checks of gevlm."""
import numpy as np, json, time
from analysis import run_case


def llt_rect(AR, a0=2 * np.pi, N=60):
    """Glauert lifting line, rectangular wing: returns CL_alpha (/rad), e."""
    th = np.linspace(0, np.pi, N + 2)[1:-1]
    n = np.arange(1, 2 * N, 2)
    mu = a0 / (2 * AR) * 1.0  # c/(4b)*a0 with b/c = AR -> a0*c/(4b)= a0/(4AR)
    mu = a0 / (4 * AR)
    Amat = np.sin(np.outer(th, n)) * (mu * n[None, :] + np.sin(th)[:, None])
    rhs = mu * np.sin(th)            # alpha = 1 rad
    A = np.linalg.solve(Amat, rhs)
    CLa = np.pi * AR * A[0]
    delta = np.sum(n[1:] * (A[1:] / A[0]) ** 2)
    return CLa, 1 / (1 + delta)


def helmbold(AR):
    return 2 * np.pi * AR / (2 + np.sqrt(AR ** 2 + 4))


res = {}
th = 4.0
# 1) free-air rectangular AR 6 and AR 3.26, convergence in nx
for AR in (6.0, 3.2576):
    for nx, ny in ((8, 30), (16, 40), (24, 40)):
        r = run_case(h=50.0, theta=th, ground=False, config='rect', rect=(AR, 1.0), nx=nx, ny=ny)
        CLa = r['CL'] / np.radians(th)
        e = r['CL_tz'] ** 2 / (np.pi * AR * r['CDi'])
        res[f'free_rect_AR{AR:.2f}_nx{nx}_ny{ny}'] = dict(CLa=CLa, e=e, CL=r['CL'], CL_tz=r['CL_tz'], CDi=r['CDi'], CD_nf=r['CD_nf'])
    la, le = llt_rect(AR)
    res[f'LLT_AR{AR:.2f}'] = dict(CLa=la, e=le)
    res[f'Helmbold_AR{AR:.2f}'] = dict(CLa=helmbold(AR))
# 1b) independent cross-check: AeroSandbox VLM, same wing, free air
try:
    import aerosandbox as asb
    for AR in (6.0, 3.2576):
        w = asb.Wing(symmetric=True, xsecs=[asb.WingXSec(xyz_le=[0, 0, 0], chord=1, airfoil=asb.Airfoil("naca0001")),
                                           asb.WingXSec(xyz_le=[0, AR / 2, 0], chord=1, airfoil=asb.Airfoil("naca0001"))])
        ap = asb.Airplane(wings=[w], s_ref=AR, c_ref=1, b_ref=AR)
        r = asb.VortexLatticeMethod(airplane=ap, op_point=asb.OperatingPoint(velocity=15, alpha=th),
                                    spanwise_resolution=20, chordwise_resolution=16).run()
        res[f'aerosandbox_rect_AR{AR:.2f}'] = dict(CLa=float(r['CL'] / np.radians(th)),
                                                  e=float(r['CL'] ** 2 / (np.pi * AR * r['CD'])))
except Exception as ex:
    res['aerosandbox'] = str(ex)
# 2) ground: AR 6 rectangle, CDi ratio vs McCormick/Wieselsberger-type fit
#    phi = (16 h/b)^2/(1+(16 h/b)^2), h = height of wing (c/4) / span
out = []
AR = 6.0
for hc in (0.1, 0.25, 0.5, 1.0, 2.0):
    r = run_case(h=hc, theta=th, ground=True, config='rect', rect=(AR, 1.0), nx=16, ny=40)
    f = run_case(h=hc, theta=th, ground=False, config='rect', rect=(AR, 1.0), nx=16, ny=40)
    # compare induced-drag factor at equal CL: CDi/CL^2 ratio
    ratio = (r['CDi'] / r['CL_tz'] ** 2) / (f['CDi'] / f['CL_tz'] ** 2)
    hq = (hc + 0.75 * np.sin(np.radians(th))) / AR    # c/4 height / span
    mcc = (16 * hq) ** 2 / (1 + (16 * hq) ** 2)
    hb = hq
    wiesel = 1 - (1 - 1.32 * hb) / (1.05 + 7.4 * hb)   # Wieselsberger fit, 0.033<h/b<0.25
    out.append(dict(h_c=hc, h_c4_over_b=hq, vlm_ratio=ratio, mccormick=mcc, wieselsberger=wiesel,
                    CL_ratio=r['CL'] / f['CL']))
res['ground_AR6'] = out
json.dump(res, open('results/validation.json', 'w'), indent=1)
for k, v in res.items():
    print(k, v)
