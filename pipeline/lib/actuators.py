#!/usr/bin/env python3
"""STAGE (FAST) actuators -> work/actuators.json : servo bandwidth / rate / torque limits per surface and motor/EDF response, with hinge-load torque margins from CAD areas.
Source of truth order: (1) Dyad model outputs (snoopy_actuators.dyad / snoopy_propulsion.dyad run results) when present, (2) INTERIM python model in inputs/actuators_interim.json.
Dyad ingestion contract (see PIPELINE.md): drop  <dyad_outputs>/sA_airframe_servos/actuators_for_pipeline.json  (same schema as inputs/actuators_interim.json, fields servo.*, surfaces.*, propulsion.*)
 and/or  servo_bode.csv (freq_hz,mag_db,phase_deg of surface deflection / command: -3 dB bandwidth and phase delay are extracted)  and/or  propulsion_step.csv (t_s,thrust_frac)."""
import os, sys, math, csv, glob, json, copy
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np
import servo_model as SM, servo_gate as SG
RHO = 1.225
DYAD_DIRS = ['dyad/outputs/sA_airframe_servos', 'outputs/sA_airframe_servos', 'analysis/dyad_2026-12-06/outputs/sA_airframe_servos', 'analysis/dyad/outputs/sA_airframe_servos']

def find_dyad():
    for d in DYAD_DIRS + [p for p in glob.glob(P('**/outputs/sA_airframe_servos'), recursive=True) if 'pyenv' not in p and 'venv' not in p]:
        dd = d if os.path.isabs(d) else P(d)
        if os.path.isdir(dd): return dd
    return None

def bode_bw(path):
    f, m, ph = [], [], []
    for r in csv.DictReader(open(path)): f.append(float(r['freq_hz'])); m.append(float(r['mag_db'])); ph.append(float(r['phase_deg']))
    f, m, ph = map(np.array, (f, m, ph)); m0 = m[0]; i = np.where(m < m0 - 3.0)[0]
    bw = float(np.interp(m0 - 3.0, m[:i[0] + 1][::-1], f[:i[0] + 1][::-1])) if len(i) else float(f[-1])
    ph_at = float(np.interp(bw, f, ph)); return bw, ph_at

def sv_hz(A): return float(A['servo'].get('update_hz', 50))
def bode_fit(path):
    """first-order lag + pure delay fitted to the Dyad servo Bode (normalised to the 0.1 Hz gain; phase lag + magnitude, 0.1-12 Hz)"""
    from scipy.optimize import least_squares
    r = list(csv.DictReader(open(path))); f = np.array([float(x['freq_hz']) for x in r]); m = np.array([float(x['mag_db']) for x in r]); ph = np.array([float(x['phase_deg']) for x in r])
    k = f <= 12.0; f, m, ph = f[k], m[k] - m[0], ph[k]
    def res(p):
        tau, td = p; w = 2 * np.pi * f; mod = -10 * np.log10(1 + (w * tau) ** 2); phm = -np.degrees(np.arctan(w * tau) + w * td)
        return np.concatenate([(phm - ph) / 3.0, (mod - m) / 0.5])
    try: o = least_squares(res, [0.015, 0.015], bounds=([1e-4, 0.0], [0.2, 0.2]))
    except Exception: return None
    rp = res(o.x)[:len(f)] * 3.0
    return dict(tau_s=float(o.x[0]), delay_s=float(o.x[1]), rms_phase_deg=float(np.sqrt(np.mean(rp ** 2))), file=os.path.basename(path))
def main():
    A = copy.deepcopy(jload(os.path.join(PIPE, 'inputs', 'actuators_interim.json'))); params = need('params'); D = need('derivatives'); gm = params['geometry']
    src = 'interim'; notes = []; dd = find_dyad()
    # ---- INTERIM actuator = the ES08MA II servo model of model_geom/servo_model.py (same code the HEAVY SITL flies): rate + torque limit, deadband, 50 Hz ZOH + 5 ms latency, aileron linkage table.
    SG.apply_params(params)                                   # surface areas from the CAD roll-up (split-specific)
    sp5 = SM.servo_spec(5.0); h_ = A['hinge_load_case']; hv = 13.0
    rate_ail = SM.achievable('aileron', hv, 'thin', 6.0, 5.0); rate_ele = SM.achievable('elevator', hv, 'thin', 6.0, 5.0)
    A['servo'].update(model='EMAX ES08MA II (model_geom/servo_model.py)', supply_v=5.0, no_load_speed_s_per_60deg=round(sp5['t60'], 4), stall_torque_kgfcm=round(sp5['stall_kgcm'], 3),
                      small_signal_lag_s=1.0 / SM.KP, latency_s=SM.LATENCY, update_hz=SM.F_CMD, deadband_deg=SM.DEADBAND_DEG, deadband_surface_deg=SM.DEADBAND_DEG * SM.R_ELEV,
                      rate_dps_aileron=rate_ail['rate_full_load_dps'], rate_dps_elevator=rate_ele['rate_full_load_dps'], linkage_efficiency=1.0, horn_over_hinge_arm=1.0)
    A['servo']['_t3'] = '[ASSUMED, servo_model.KP = 25 /s analog-servo P loop] 40 ms small-signal lag (-3 dB 4.0 Hz); 50 Hz ZOH is the controller frame (modelled in the Julia loop delay), servo latency 5 ms'
    A['servo']['_t5'] = '[ASSUMED] 0.2 deg servo-angle deadband (servo_model.DEADBAND_DEG)'
    if dd:
        j = os.path.join(dd, 'actuators_for_pipeline.json')
        if os.path.exists(j):
            Dj = json.load(open(j))
            def _merge(a, b):                                   # deep merge: keys present in the Dyad file override, everything else keeps the interim value (chord fractions, linkage, ...)
                for k_, v_ in b.items(): a[k_] = _merge(a[k_], v_) if isinstance(v_, dict) and isinstance(a.get(k_), dict) else v_
                return a
            for k in ('servo', 'surfaces', 'propulsion', 'hinge_load_case'):
                if k in Dj: A[k] = _merge(A[k], Dj[k]) if isinstance(A.get(k), dict) else Dj[k]
            for k in Dj:
                if k.startswith('surfaces_'): A[k] = Dj[k]
            src = 'dyad'; notes.append(f'ingested Dyad parameters from {os.path.relpath(j, ROOT)}')
        b = os.path.join(dd, 'servo_bode.csv')
        if os.path.exists(b):
            bw, ph = bode_bw(b); A['servo']['small_signal_lag_s'] = 1 / (2 * math.pi * bw); A['servo']['bode_bw_hz'] = bw; A['servo']['bode_phase_at_bw_deg'] = ph; src = 'dyad'; notes.append(f'servo -3 dB bandwidth {bw:.2f} Hz from Dyad Bode')
            fit = bode_fit(b)                                       # the Dyad Bode (surface/command incl. 50 Hz hold + 5 ms latency + P-loop servo) as first-order lag + pure delay
            if fit:
                A['servo']['small_signal_lag_s'] = fit['tau_s']; A['servo']['bode_fit'] = fit; A['servo']['latency_s'] = max(0.0, fit['delay_s'] - 0.5 / sv_hz(A))   # the mean 50 Hz hold (half a frame) is already inside the controller-frame delay of the loops: do not count it twice
                notes.append(f"Dyad Bode fit: lag tau {fit['tau_s'] * 1e3:.1f} ms + delay {fit['delay_s'] * 1e3:.1f} ms (rms phase error {fit['rms_phase_deg']:.1f} deg over 0.1-12 Hz); tuner servo delay = fit - half a 50 Hz frame = {A['servo']['latency_s'] * 1e3:.1f} ms")
    # ---- propulsion lags: Dyad contract file (sA_airframe_servos/propulsion_step.csv) first, else the mirrored Dyad s1_electrical step response (lib/dyad_sync.py converts it); servo source is independent
    mirror = os.path.join(P(CFG['paths']['dyad_ingest_dir']), 'outputs'); psrc = 'interim'
    def _step63(f):
        t, y = np.loadtxt(f, delimiter=',', skiprows=1, unpack=True)[:2]; k = np.where(y >= 0.632 * y[-1])[0]; return float(t[k[0]]) if len(k) else None
    for key, fn, field in (('contra', 'propulsion_step.csv', 'contra_lag_s'), ('edf', 'propulsion_step_edf.csv', 'edf_lag_s')):
        cands = ([os.path.join(dd, fn)] if dd else []) + [os.path.join(mirror, 'sA_airframe_servos', fn), os.path.join(mirror, 's1_electrical', fn)]
        f = next((c for c in cands if os.path.exists(c)), None)
        if f:
            v = _step63(f)
            if v: A['propulsion'][field] = v; psrc = 'dyad'; notes.append(f"{key} thrust lag {v * 1e3:.0f} ms (63 %, incl. dead time) from Dyad {os.path.relpath(f, ROOT)}")
    A['propulsion']['source'] = psrc
    pj = os.path.join(mirror, 's1_electrical', 'propulsion_dyad.json')
    if psrc == 'dyad' and os.path.exists(pj):
        pd_ = json.load(open(pj)); A['propulsion']['dyad'] = {k: v for k, v in pd_.items() if k.endswith(('tau63_s', 'soc'))}
        cb = [r for r in pd_.get('chirp', []) if r['unit'] == 'contra']; eb = [r for r in pd_.get('chirp', []) if r['unit'] == 'edf']
        if cb: A['propulsion']['contra_bw3dB_hz'] = min(float(r['bw_3dB_Hz_chirp']) for r in cb); A['propulsion']['contra_lag_deg_2Hz'] = max(float(r['lag_deg_2Hz_chirp']) for r in cb)
        if eb: A['propulsion']['edf_bw3dB_hz'] = min(float(r['bw_3dB_Hz_chirp']) for r in eb); A['propulsion']['edf_lag_deg_2Hz'] = max(float(r['lag_deg_2Hz_chirp']) for r in eb)
    if src == 'interim': notes.append('INTERIM actuator model (no Dyad sA_airframe_servos outputs found): ES08MA II servo model from model_geom/servo_model.py (rate/torque limit, 0.2 deg deadband, 50 Hz ZOH + 5 ms latency, aileron linkage table); superseded by the Dyad model of record when its outputs appear')
    sv = A['servo']; tau = sv['small_signal_lag_s']; bw_hz = A.get('servo', {}).get('bode_bw_hz', 1 / (2 * math.pi * tau))
    d_update = sv.get('latency_s', 0.5 / sv['update_hz']) if (src != 'dyad' or 'bode_fit' in sv) else 0.5 / sv['update_hz']             # interim: 5 ms servo latency (the ZOH frame is in the controller loop delay); dyad: half a PWM frame
    rate = 60.0 / sv['no_load_speed_s_per_60deg']; stall = sv['stall_torque_kgfcm'] * 0.0980665                  # horn deg/s (no load), N m
    if src == 'dyad': sv['rate_dps_elevator'] = rate * SM.R_ELEV; sv['rate_dps_aileron'] = rate * 0.78
    q = 0.5 * RHO * A['hinge_load_case']['speed_mps'] ** 2; al = math.radians(A['hinge_load_case']['alpha_deg'])
    tail, w, fn = gm['tail'], gm['wing'], gm['fin']
    area = {'aileron': (gm['aileron']['area_m2'], gm['aileron']['chord_m']), 'flap': (gm['flap']['area_m2'], gm['flap']['chord_m'])}
    cfe = A['surfaces']['elevator'].get('chord_frac', SM.SURF['elevator'].get('E', 0.3)); ce = cfe * tail['MAC_m']; area['elevator'] = (tail['S_m2'] * cfe / 2, ce)       # chord_frac missing in a Dyad file -> servo_consts value (0.3)       # per half: 30 % chord strip of half the tailplane
    cfr = A['surfaces']['rudder'].get('chord_frac', SM.SURF['rudder'].get('E', 0.3)); cr = cfr * fn['S_m2'] / fn['h_m']; area['rudder'] = (fn['S_m2'] * cfr, cr)
    Lm = D['limits']
    for nm_, k_ in (('aileron', 'DA_MAX'), ('elevator', 'DE_MAX'), ('rudder', 'DR_MAX')):
        if src != 'dyad': A['surfaces'][nm_]['travel_deg'] = round(math.degrees(Lm[k_]), 1)       # travel = the limits the sim flies with
    M = {'actuator_source': src, 'servo_bw_hz': round(bw_hz, 2), 'servo_rate_dps': round(rate, 0), 'servo_stall_Nm': round(stall, 4), 'servo_delay_ms': round(1e3 * d_update, 1)}
    hinge = {}
    for nm, (S_f, c_f) in ({} if src != 'dyad' else area).items():
        sf = A['surfaces'][nm]; dmax = math.radians(sf['travel_deg']); H = q * S_f * c_f * (sf['Ch_delta'] * dmax + sf['Ch_alpha'] * al) * sf.get('surfaces_per_servo', 1)
        avail = stall * sv['linkage_efficiency'] * sv['horn_over_hinge_arm'] / SM.r_of(nm); hinge[nm] = dict(H_Nm_per_servo=H, avail_Nm=avail, margin=avail / H, S_f_m2=S_f, c_f_m=c_f)
        M[f'servo_torque_margin_{nm}'] = round(avail / H, 2)
        if 'torque_sf_16' in sf: M[f'servo_dyad_sf16_{nm}'] = sf['torque_sf_16']        # Dyad's own worst-case (16 m/s, alpha 8) torque SF for the S274 / v6.6 linkage
    if src != 'dyad':           # interim: hinge load / torque limit from the servo model (thin-airfoil Ch, conservative; worst case supply 4.8 V, speed and alpha of hinge_load_case)
        for nm in ('aileron', 'flap', 'elevator', 'rudder'):
            a_ = SM.achievable(nm, h_['speed_mps'], 'thin', h_['alpha_deg'], 4.8); S_f = SM.SURF[nm]
            hinge[nm] = dict(H_Nm_per_servo=a_['torque_full_Nm'], avail_Nm=a_['stall_Nm'], margin=a_['SF'], S_f_m2=S_f['area'], c_f_m=S_f['chord'], reach_deg=a_['surf_reach_deg'], need_deg=a_['surf_need_deg'], rate_full_load_dps=a_['rate_full_load_dps'])
            M[f'servo_torque_margin_{nm}'] = round(a_['SF'], 2)
    M['servo_torque_margin_min'] = min(M[f'servo_torque_margin_{n}'] for n in area)
    # surface rate needed to follow a rate-limited command at the plant bandwidth is checked in the controls tuning stage; here: slew vs travel
    M['servo_full_travel_time_s_aileron'] = round(A['surfaces']['aileron']['travel_deg'] * 2 / sv['rate_dps_aileron'], 3)
    M['surf_rate_aileron_dps'] = round(sv['rate_dps_aileron'], 0); M['surf_rate_elevator_dps'] = round(sv['rate_dps_elevator'], 0); M['servo_deadband_deg'] = sv['deadband_deg']
    # propulsion: thrust gain at cruise from the Julia thrust tables (same file the sim uses)
    D_ = D['thrust_max_N']; T125 = D_['12.5']; M['thrust_max_12p5_N'] = round(T125, 3); M['contra_lag_s'] = A['propulsion']['contra_lag_s']; M['edf_lag_s'] = A['propulsion']['edf_lag_s']; M['propulsion_source'] = A['propulsion'].get('source', 'interim')
    for k_ in ('contra_bw3dB_hz', 'edf_bw3dB_hz', 'contra_lag_deg_2Hz', 'edf_lag_deg_2Hz'):
        if k_ in A['propulsion']: M['dyad_' + k_] = round(A['propulsion'][k_], 2)
    stage_out('actuators', dict(actuators=A, hinge=hinge, source=src, servo_tf=dict(tau_s=tau, delay_s=d_update, rate_dps=rate, rate_dps_aileron=sv['rate_dps_aileron'], rate_dps_elevator=sv['rate_dps_elevator'], stall_Nm=stall, deadband_deg=sv.get('deadband_surface_deg', sv['deadband_deg']))), M, notes=notes)
    print(M)
if __name__ == '__main__': main()
