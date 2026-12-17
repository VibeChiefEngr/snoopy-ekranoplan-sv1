"""Roll-authority requirement -> minimum aileron span.  Single-DOF roll model (phi, p) with servo delay/lag, PD bank controller.
Aerodynamic derivatives from wing.py strip theory (Cl_da calibrated by eta0=0.8 to the SITL 0.20/rad; Cl_p strip theory -0.47 vs SITL -0.45)."""
import math, numpy as np
from wing import *
RHO = 1.225; IXX = 0.0633            # [SIM/CAD roll-up, Dyad v5 inertia tensor for v6.6]
# ---- ground-effect lift table used by the SITL physics (copied logic, snoopy_physics.py) ----
import csv
def _fv(c, k): return float(_R[c][k])
def _lin(c1, c2):
    a1, a2 = math.radians(1.5), math.radians(4.0)
    sCL = (_fv(c2, 'Cl_all') - _fv(c1, 'Cl_all')) / (a2 - a1)
    return np.array([_fv(c1, 'Cl_all') - sCL * a1, sCL])
from wing import _R
TAB = {0.2: _lin('h020_a15', 'h020_a40'), 0.3: _lin('h030_a15', 'h030_a40'), 0.5: _lin('h050_a15', 'h050_a40')}
FREE = _lin('free_a15', 'free_a40')
KL05 = _fv('h050_a15', 'Cl_all') / _fv('free_a15', 'Cl_all') - 1
HC = np.array([0.5, 1.0, 2.0, 4.0, 8.0]); GAIN = np.array([KL05, 0.1249 / 1.112 * 0.85, 0.1249 / 2.112 * 0.5, 0.1249 / 4.112 * 0.15, 0.0]) / KL05
def coeffs(hc):
    hc = max(hc, 0.2)
    if hc <= 0.3: w = (hc - 0.2) / 0.1; return TAB[0.2] * (1 - w) + TAB[0.3] * w
    if hc <= 0.5: w = (hc - 0.3) / 0.2; return TAB[0.3] * (1 - w) + TAB[0.5] * w
    gfr = np.interp(math.log(min(hc, 8.0)), np.log(HC), GAIN); return FREE + (TAB[0.5] - FREE) * gfr
def kge(hc): cc = coeffs(hc); return (cc[0] + cc[1] * math.radians(3)) / (FREE[0] + FREE[1] * math.radians(3))
def Cl_ge(phi, hw, CL, scale=1.0):   # SITL differential-GE roll moment [EST in SITL: factor 0.21, +-0.22 b lever]
    yL, yR = -0.22 * B, 0.22 * B
    hL = hw - math.sin(phi) * yL; hR = hw - math.sin(phi) * yR
    kL, kR = kge(max(hL, 0.02) / MAC), kge(max(hR, 0.02) / MAC)
    return scale * CL * 0.21 * (kL - kR) / (0.5 * (kL + kR))
def spring(hw, CL, scale=1.0):       # dCl/dphi at phi=0 (negative = restoring)
    e = 1e-3; return (Cl_ge(e, hw, CL, scale) - Cl_ge(-e, hw, CL, scale)) / (2 * e)
def CL_cruise(V, W=1.7758 * 9.81): return W / (0.5 * RHO * V * V * S)
# ---- plant ----
def sim_bank(Clda, V, dlim_deg, phi_cmd_deg=45.0, hw=None, ge_scale=1.0, Clp=None, Ixx=IXX, delay=0.08, lag=0.04, kp=None, kd=None, T=4.0, dt=0.002, gust=None, k_ge_dl=1.0):
    """gust = (Cl_gust_step, t_on, t_off) adds a rolling-moment coefficient. returns dict."""
    q = 0.5 * RHO * V * V; ph = B / (2 * V)
    hc = None if hw is None else hw / MAC
    Gf = 1.0 if hc is None else cla_wing(hc) / cla_wing(None)      # lift-slope amplification applies to Cl_da and Cl_p alike
    Clp_ = (Clp if Clp is not None else Clp_wing(hc)) if True else 0
    Cld = Clda * Gf * k_ge_dl
    amax = q * S * B * abs(Cld) * math.radians(dlim_deg) / Ixx
    n = int(T / dt); phi = 0.0; p = 0.0; dcmd_buf = [0.0] * int(round(delay / dt)); d = 0.0
    dl = math.radians(dlim_deg); tr = []; CLc = CL_cruise(V)
    phic = math.radians(phi_cmd_deg)
    for i in range(n):
        t = i * dt
        e = phic - phi
        # cascaded: sqrt-law rate command (kp=eps fraction of decel authority, kd=K rate gain) -> aileron
        pc = math.copysign(math.sqrt(2 * kp * amax * abs(e)), e)
        dc = kd * (pc - p)
        dc = dl if dc > dl else (-dl if dc < -dl else dc)
        dcmd_buf.append(dc); dd = dcmd_buf.pop(0)
        d += (dd - d) * dt / lag if lag > 0 else dd - d
        Cl = Cld * d + Clp_ * p * ph
        if hw is not None: Cl += Cl_ge(phi, hw, CLc, ge_scale)
        if gust and gust[1] <= t < gust[2]: Cl += gust[0]
        p += q * S * B * Cl / Ixx * dt; phi += p * dt
        tr.append((t, math.degrees(phi), math.degrees(p), math.degrees(d)))
    return np.array(tr)
def best_gains(Clda, V, dlim, **kw):
    best = None; kw.setdefault('T', 3.0); kw0 = kw
    for kp in (0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
        for kd in (0.3, 0.5, 0.8, 1.2, 2.0, 3.5):
            tr = sim_bank(Clda, V, dlim, kp=kp, kd=kd, **kw)
            ph = tr[:, 1]; tgt = 45.0
            idx = np.where(ph >= 0.93 * tgt)[0]
            if len(idx) == 0: continue
            t93 = tr[idx[0], 0]; over = ph.max() - tgt
            ok = over <= 5.0 and abs(ph[-1] - tgt) < 3.0
            if ok and (best is None or t93 < best[0]): best = (t93, kp, kd, over)
    return best
if __name__ == '__main__':
    print('spring dCl/dphi at hw 85mm,V13:', spring(0.085, CL_cruise(13)), ' at 270 mm:', spring(0.27, CL_cruise(13)))
    for V in (10, 13):
        for nm, yb in (('S274', .27375), ('S400', .40)):
            Cld = surface(yb, SEMI)['Cl_da']
            for dl in (25, 12.5):
                print(V, nm, dl, 'Cl_da %.3f' % Cld, best_gains(Cld, V, dl))
