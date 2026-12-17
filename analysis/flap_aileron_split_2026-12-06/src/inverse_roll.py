"""Inverse dynamics on the MEASURED SITL roll history: what aileron deflection does the logged roll-in demand, and does it match
the aileron the autopilot actually used?  (validates the roll model, then re-scales the demand to other speeds and Cl_da)."""
import csv, numpy as np, math
from roll import *
def gf(x, s):
    k = int(4 * s) + 1; w = np.exp(-0.5 * (np.arange(-k, k + 1) / s) ** 2); w /= w.sum()
    xp = np.r_[np.full(k, x[0]), x, np.full(k, x[-1])]; return np.convolve(xp, w, 'valid')
L = '<repo>/flight_sw/turn_scenarios_2026-12-06/logs/'
def load(n):
    R = [r for r in csv.DictReader(open(L + n + '/physics.csv')) if r['t_rel'] != '']
    f = lambda k: np.array([float(r[k]) for r in R])
    return f('t_rel'), np.radians(f('roll')), f('ail') * 20, f('V'), f('h_w')
def demand(n, Clda=0.20, Clp=-0.45, Vscale=None, ge_scale=1.0):
    t, roll, ail, V, hw = load(n); dt = 0.02
    rs = gf(roll, 3); p = np.gradient(rs, dt); pd = np.gradient(gf(p, 2), dt)
    Vv = V if Vscale is None else np.full_like(V, Vscale); q = 0.5 * RHO * Vv ** 2
    need = np.zeros_like(t)
    for i in range(len(t)):
        CLc = CL_cruise(max(Vv[i], 5))
        Cl = IXX * pd[i] / (q[i] * S * B) - Clp * p[i] * B / (2 * Vv[i]) - Cl_ge(rs[i], hw[i], CLc, ge_scale)
        need[i] = math.degrees(Cl / Clda)
    return t, roll, ail, need, p, pd, V
if __name__ == '__main__':
    for n in ('tsc5_pop45', 'tsc4_g20'):
        t, roll, ail, need, p, pd, V = demand(n)
        i0 = np.argmax(abs(roll) > math.radians(2)); m = (t > t[i0] - 0.3) & (t < t[i0] + 2.5)
        print(n, 'peak |ail| logged %.2f deg | inverse-dynamics %.2f deg | corr %.2f | peak rate %.1f dps | peak accel %.0f dps2' % (abs(ail[m]).max(), abs(need[m]).max(), np.corrcoef(ail[m], need[m])[0, 1], np.degrees(abs(p[m]).max()), np.degrees(abs(pd[m]).max())))
