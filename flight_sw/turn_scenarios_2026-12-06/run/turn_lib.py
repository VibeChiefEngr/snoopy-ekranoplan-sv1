"""Shared loader / metrics for the turn scenarios."""
import os, csv, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HC = 0.085
SC = [('tsc1_lazy',  '1  lazy 2.6 deg @ 85 mm'),
      ('tsc2_g5',    '2  gentle 5 deg @ 140 mm'),
      ('tsc3_g10r',  '3  gentle 10 deg @ 180 mm + rudder assist'),
      ('tsc4_g20',   '4  gentle 20 deg @ 270 mm'),
      ('tsc5_pop45', '5  pop-up 45 deg @ 0.8 m (it7)')]
EXTRA = [('tsc3b_g10', '3b gentle 10 deg, no rudder assist'), ('tsc5b_pop45rf', '5b pop-up 45 deg + working rudder')]
def load(run):
    R = [r for r in csv.DictReader(open(f'{ROOT}/logs/{run}/physics.csv')) if r['phase'] == 'FREE']
    g = lambda k: np.array([float(r[k]) if r[k] != '' else np.nan for r in R])
    return {k: g(k) for k in ('t_rel', 'N', 'E', 'h_w', 'clr_min', 'roll', 'pitch', 'yaw', 'V', 'beta', 'CLf_over_CLmax', 'n', 'thr', 'rud', 'ch7')}
def metrics(d):
    t = d['t_rel']; i0 = int(np.argmax(d['ch7'] >= 1900)); t0 = t[i0]
    yaw = np.degrees(np.unwrap(np.radians(d['yaw']))); dy = yaw - yaw[i0]
    sgn = np.sign(dy[np.argmax(np.abs(dy) > 20)]) or 1.0
    k180 = np.where((np.abs(dy) >= 175) & (t > t0))[0]; i180 = int(k180[0]) if len(k180) else None
    t180 = t[i180] if i180 is not None else np.nan
    # back in GE: |h - HC| < 30 mm for 1 s after the 180
    iback = None
    if i180 is not None:
        ok = np.abs(d['h_w'] - HC) < 0.03
        for i in range(i180, len(t) - 50):
            if ok[i:i + 50].all(): iback = i; break
    iend = iback if iback is not None else len(t) - 1
    h0 = math.radians(d['yaw'][i0])
    n, e = d['N'] - d['N'][i0], d['E'] - d['E'][i0]
    lat = -n * math.sin(h0) + e * math.cos(h0)            # offset perpendicular to the initial heading
    sl = slice(i0, (i180 if i180 is not None else iend) + 1)
    w = float(lat[sl].max() - lat[sl].min()); R = None
    seg = slice(i0, iend + 1); turn = slice(i0, (i180 if i180 is not None else iend) + 1)
    banked = np.abs(d['roll'][seg]) > 3
    return dict(t_trigger=round(float(t0), 1), width_m=round(w, 1), peak_h_m=round(float(d['h_w'][seg].max()), 3),
                min_float_gap_mm=round(float(np.nanmin(d['clr_min'][seg])) * 1000, 1),
                min_gap_banked_mm=round(float(np.nanmin(d['clr_min'][seg][banked])) * 1000, 1) if banked.any() else None,
                max_bank_deg=round(float(np.abs(d['roll'][seg]).max()), 1), max_load_factor=round(float(np.nanmax(d['n'][seg])), 2),
                max_CL_over_CLmax=round(float(np.nanmax(d['CLf_over_CLmax'][seg])), 2),
                thr_mean_pct=round(float(np.nanmean(d['thr'][turn])) * 100, 1), thr_max_pct=round(float(np.nanmax(d['thr'][turn])) * 100, 1),
                V_min=round(float(np.nanmin(d['V'][seg])), 2), V_mean=round(float(np.nanmean(d['V'][turn])), 2),
                max_sideslip_deg=round(float(np.nanmax(np.abs(d['beta'][seg]))), 1), max_rudder=round(float(np.nanmax(np.abs(d['rud'][seg]))), 2),
                heading_change_deg=round(float(abs(dy[i180 if i180 is not None else iend])), 1),
                t_180_s=round(float(t180 - t0), 1) if i180 is not None else None,
                t_back_in_GE_s=round(float(t[iback] - t0), 1) if iback is not None else None,
                completed=bool(iback is not None)), (i0, i180, iend, lat, n, e, h0, sgn)
