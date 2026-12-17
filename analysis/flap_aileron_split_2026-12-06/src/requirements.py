"""Requirement -> minimum aileron span.  All numbers printed with tags.  Writes outputs/requirements.json + sensitivity.csv."""
import json, math, numpy as np, csv
from roll import *
from inverse_roll import demand, load, gf
DL_FULL = 25.0                       # [ASSUMED/prompt] mechanical surface travel +-25 deg
def Clda_of(yb, eta0=None):          # per rad, strip theory, free-air lift slope
    return cl_da_fast(yb, SEMI, eta0=eta0)
def peak_demand(Cl_da, V, tscale=1.0, Clp=None, ge_scale=1.0, Ixx=IXX, run='tsc5_pop45'):
    """peak aileron (deg) needed to fly the MEASURED pop-up roll-in (0->46 deg in 0.98 s) at speed V (inverse dynamics, free air)."""
    t, roll, ail, V0, hw = load(run); dt = 0.02
    # time-scale the measured bank history about the roll-in start (tscale>1 = slower roll-in)
    i0 = np.argmax(abs(roll) > math.radians(2)); ts = t[i0]
    tt = ts + (t - ts) * tscale; r2 = np.interp(t, tt, roll)
    rs = gf(r2, 3); p = np.gradient(rs, dt); pd = np.gradient(gf(p, 2), dt)
    q = 0.5 * RHO * V ** 2; Clp_ = Clp_wing(None) if Clp is None else Clp
    CLc = CL_cruise(V); out = 0
    for i in range(len(t)):
        Cl = Ixx * pd[i] / (q * S * B) - Clp_ * p[i] * B / (2 * V) - Cl_ge(rs[i], hw[i], CLc, ge_scale)
        out = max(out, abs(math.degrees(Cl / Cl_da)))
    return out
def gust_hold(Cl_da, V, w, phi_allow_deg=3.0, hw=0.085, ge_scale=1.0, eta_ge=True, Clspring=None, blockage=1.0):
    """aileron deflection (deg) to hold |phi| <= phi_allow against a sustained one-wing vertical gust w [m/s] at wing height hw (GE spring helps)."""
    hc = hw / MAC; a = cla_wing(hc); Gf = a / cla_wing(None)
    Clg = blockage * a * (w / V) * I(0, SEMI) / (S * B)                 # rolling-moment coeff from a gust on ONE half wing
    K = spring(hw, CL_cruise(V), ge_scale) if Clspring is None else Clspring       # dCl/dphi (<0)
    Cl_need = max(Clg + K * math.radians(phi_allow_deg), 0.0)         # K<0: spring takes part of the moment
    return math.degrees(Cl_need / (Cl_da * Gf)), Clg, K
def t45_bangbang(Cl_da, V, dl_deg, delay=0.08, lag=0.04, Clp=None, Ixx=IXX, dt=0.002, tgt=45.0):
    """minimum-time 0->tgt roll (ideal feed-forward bang-bang) with servo delay+lag.  physics lower bound on roll-in time."""
    q = 0.5 * RHO * V * V; ph = B / (2 * V); Clp_ = Clp_wing(None) if Clp is None else Clp
    dl = math.radians(dl_deg)
    def run(ts):
        phi = p = d = 0.0; buf = [0.0] * int(round(delay / dt)); t = 0.0
        while t < 4.0:
            cmd = dl if t < ts else -dl
            if t >= ts and p <= 0: return t, math.degrees(phi), math.degrees(p)
            buf.append(cmd); dd = buf.pop(0); d += (dd - d) * dt / lag
            p += q * S * B * (Cl_da * d + Clp_ * p * ph) / Ixx * dt; phi += p * dt; t += dt
        return t, math.degrees(phi), 0.0
    lo, hi = 0.0, 2.0
    for _ in range(30):
        mid = 0.5 * (lo + hi); t, ph_, _p = run(mid)
        if ph_ > tgt: hi = mid
        else: lo = mid
    return run(0.5 * (lo + hi))[0]
def yb_for_Clda(target, eta0=None):
    ys = np.linspace(0.15, 0.51, 361); cl = np.array([Clda_of(y, eta0) for y in ys])
    if target >= cl[0]: return ys[0]
    if target <= cl[-1]: return ys[-1]
    return float(np.interp(target, cl[::-1], ys[::-1]))
if __name__ == '__main__':
    out = {}
    cur = Clda_of(0.27375)
    out['Cl_da_current_strip'] = cur; out['Cl_p_strip_free'] = Clp_wing(None); out['Cl_p_strip_GE35'] = Clp_wing(0.35)
    out['spring_85mm_V13'] = spring(0.085, CL_cruise(13)); out['spring_270mm_V13'] = spring(0.27, CL_cruise(13))
    out['CL_cruise_13'] = CL_cruise(13); out['CL_cruise_10'] = CL_cruise(10); out['CL_cruise_12p5'] = CL_cruise(12.5)
    # --- R1 pop-up roll-in as flown
    R1 = {}
    for V in (13, 10):
        R1[V] = dict(peak_deg_current=peak_demand(cur, V))
        R1[V]['Cl_da_min_at_50pct'] = R1[V]['peak_deg_current'] * cur / (0.5 * DL_FULL)
        R1[V]['Cl_da_min_at_100pct'] = R1[V]['peak_deg_current'] * cur / DL_FULL
        R1[V]['yb_max_50pct'] = yb_for_Clda(R1[V]['Cl_da_min_at_50pct'])
    out['R1_popup_as_flown'] = R1
    # --- R2 gust hold
    R2 = {}
    for V in (13, 10):
        for w in (0.5, 1.0, 2.0):
            d, Clg, K = gust_hold(cur, V, w)
            R2[f'V{V}_w{w}'] = dict(delta_deg_current=d, Cl_gust=Clg, spring=K, Cl_da_min_50pct=d * cur / (0.5 * DL_FULL), yb_max_50pct=yb_for_Clda(d * cur / (0.5 * DL_FULL)))
    out['R2_gust_hold'] = R2
    # --- capability bound
    out['t45_bangbang'] = {f'V{V}_dl{dl}': t45_bangbang(cur, V, dl) for V in (13, 10) for dl in (25, 12.5)}
    json.dump(out, open('../outputs/requirements.json', 'w'), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))
