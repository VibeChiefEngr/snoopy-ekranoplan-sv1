"""Project Snoopy: Orlyonok A-90 scale study.  Run:  python3 src/study.py   (from analysis/scale-study)
Sweeps model scales, picks the lightest COTS hardware set that fits and meets the flight/water/access constraints at
each scale, and writes results/*.csv + results/results.txt. Plots and the PDF are made by plots.py / make_pdf.py."""
import os, json, itertools, math, csv, numpy as np
from catalog import *
from physics import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'results'); os.makedirs(OUT, exist_ok=True)
SCALES = [30, 36, 40, 45, 48, 50, 55, 60, 64, 72]
LOG = []
def say(s=''): print(s); LOG.append(s)

# ------------------------------------------------------------------ constraints (A, chosen design rules)
REQ = dict(TW_min=0.70,          # static T/W, all motors (1:30 had 1.04-1.08)
           hump_margin_min=2.0,  # thrust at hump speed / hump resistance, all motors, no EDF-assist credit
           hump_tail_only_min=1.1,  # EDFs dead: tail alone must still beat the hump
           cruise_margin_min=2.0,   # tail thrust available at cruise / cruise drag
           endur_min=12.0,          # min cruise endurance [min] at 80 % usable capacity
           C_use=0.8,               # peak current <= 80 % of the pack C rating
           servo_torque_sf=3.0,
           I_peak_small=60.0)       # baseline-mode peak battery current [A] for scales 1:45 and smaller (t321u)     # servo stall torque >= 3 x estimated hinge moment

def geom(s):
    f = 30.0 / s
    g = dict(scale=s, f=f, L_mm=A90['length_m'] / s * 1000, L_cad_mm=G30['L_overall_mm'] * f, L_hull_mm=G30['L_hull_mm'] * f,
             span_mm=A90['span_m'] / s * 1000, S_m2=G30['S_m2'] * f**2, mac_mm=G30['mac_mm'] * f,
             root_c_mm=G30['root_c_mm'] * f, tip_c_mm=G30['tip_c_mm'] * f, B_mm=G30['hull_beam_mm'] * f,
             bow_w_mm=G30['bow_width_mm'] * f, height_mm=A90['height_m'] / s * 1000, prop_scale_mm=A90['prop_d_m'] / s * 1000,
             box_h_fwd_mm=(G30['box_z_hi_mm'] - G30['box_z_lo_mm']) * f, box_h_ctr_mm=(G30['box_z_hi_mm'] - G30['saddle_top_z_mm']) * f)
    g['wall_mm'] = max(WALL_MIN_MM, WALL30_MM * f)
    g['B_int_mm'] = g['B_mm'] - 2 * g['wall_mm']
    # dovetail rail (stringer) printed into the side wall at 2 waterlines per side: w x h [mm]
    g['rail_w_mm'] = max(3.0, 6.0 * f); g['rail_h_mm'] = max(2.5, 4.0 * f)
    g['tray_w_mm'] = g['B_int_mm'] - 2 * (g['rail_h_mm'] + 0.4) - 1.0          # sled width between rails
    g['hatch_w_mm'] = g['B_mm'] - 2 * max(5.0, 0.10 * g['B_mm'])                # deck hatch clear width (ledge + deck curve)
    g['wing_t_ail_mm'] = 0.14 * (g['tip_c_mm'] + 0.3 * (g['root_c_mm'] - g['tip_c_mm'])) * 0.85  # depth at servo bay (A)
    g['chord_ail_mm'] = g['tip_c_mm'] + 0.3 * (g['root_c_mm'] - g['tip_c_mm'])
    g['fin_t_mm'] = 0.10 * G30['fin_root_c_mm'] * f
    return g

# ------------------------------------------------------------------ modules (production-line chunks)
def modules(g):
    f = g['f']; Hhull = (170.8 + 21.5) * f; mods = []
    names = ["M1 swing nose + bow EDF module (nose hinges right, as the real A-90)", "M2 forward hull / battery bay (rails)",
             "M3 center hull + wing saddle / avionics bay (rails)", "M4 aft hull + planing step", "M5 tail cone + fin socket"]
    J = G30['hull_joints_mm']
    for i, n in enumerate(names):
        Lm = (J[i + 1] - J[i]) * f; W = (G30['bow_width_mm'] if i == 0 else G30['hull_beam_mm']) * f
        mods.append(dict(name=n, kind='printed hull', dims=(Lm, W, Hhull)))
    mods += [dict(name="W0 wing center section (bolts to M3; flap servos)", kind='wing', dims=(300 * f, 391 * f, 55 * f)),
             dict(name="W1/W2 outer wing panels x2 (aileron servos, float hard-points)", kind='wing', dims=(375 * f, 352 * f, 49 * f)),
             dict(name="F1/F2 endplate floats x2", kind='printed', dims=(385 * f, 18 * f + 6, 61 * f)),
             dict(name="T0 fin + tail nacelle + contra motor (plugs into M5)", kind='tail', dims=(320 * f, 245 * f, 255 * f)),
             dict(name="T1/T2 tailplane halves x2 (elevator)", kind='tail', dims=(438 * f, 241 * f, 25 * f))]
    bed = sorted(BED_MM, reverse=True)
    for m in mods:
        d = sorted(m['dims'], reverse=True)
        # pieces needed if the longest dim is split (each piece must fit the bed's 250 mm axis, others the 220 x 220)
        cross_ok = d[1] <= bed[1] and d[2] <= bed[2]
        m['pieces'] = math.ceil(d[0] / (bed[0] - 10)) if cross_ok else math.ceil(d[0] / (bed[0] - 10)) * 2
        m['fits_bed_one_piece'] = d[0] <= bed[0] and cross_ok
    return mods

# ------------------------------------------------------------------ mass build-up
AWG_G_PER_M = {10: 38.0, 12: 25.0, 14: 16.0, 16: 11.0, 18: 7.5, 20: 5.0, 22: 3.3}     # silicone wire (A)
AWG_OHM_PER_M = {10: 0.0033, 12: 0.0052, 14: 0.0083, 16: 0.0132, 18: 0.021, 20: 0.0333, 22: 0.053}
def awg_for(I): return 10 if I > 100 else 12 if I > 60 else 14 if I > 35 else 16 if I > 20 else 18 if I > 14 else 20
def wiring_raw(g, Itail_rotor, Ipk, Iedf, nserv):
    L = g['L_cad_mm'] / 1000
    return (6 * 0.62 * L * AWG_G_PER_M[awg_for(Itail_rotor)] + 2 * 0.25 * L * AWG_G_PER_M[awg_for(Ipk)] +
            6 * 0.15 * L * AWG_G_PER_M[awg_for(Iedf)] + nserv * 0.5 * L * 2.5 + 6 * (2 if Ipk > 60 else 1.2))
WIRE_K = None   # calibrated so the 1:30 baseline reproduces its 281 g CAD harness

def n_fastener_pts(g, mods):
    nh = sum(m['pieces'] for m in mods if m['kind'] == 'printed hull')
    return 4 * (nh - 1) + 6 + 6 + 4 + 4 + 4 * 3     # hull joints, wing, tail, floats, hatches, sled locks

def mass_buildup(g, mods, pick, I):
    f = g['f']; wf = g['wall_mm'] / WALL30_MM * 1.0; rf = max(RIB_MIN_MM / RIB30_MM, f)
    M = {}
    M['printed hull + hatches'] = M30['printed hull + hatches'] * f**2 * wf
    M['printed internal (outlets, bulkheads)'] = 0.4 * M30['printed internal (bays, outlets, cradle)'] * f**2 * wf
    Lbay = 0.40 * g['L_hull_mm']
    M['rails (4 dovetail stringers, PETG)'] = 4 * Lbay * g['rail_w_mm'] * g['rail_h_mm'] * 0.75 * 1.27e-3
    M['sleds (3 skeletal trays, PETG)'] = 3 * g['tray_w_mm'] * 0.10 * g['L_hull_mm'] * 1.2 * 0.4 * 1.27e-3
    M['printed floats + wand'] = M30['printed floats + wand'] * f**2 * wf
    M['printed tail nacelle + pylon'] = M30['printed tail nacelle + pylon'] * f**2 * wf
    M['balsa wing structure'] = M30['balsa wing structure'] * f**2 * rf
    M['wing film'] = M30['wing film'] * f**2
    M['tail + fin (balsa + film)'] = M30['tail + fin (balsa + film)'] * f**2 * rf
    M['linkages, wing joiners'] = M30['linkages, wing joiners'] * f**2
    mpt = 1.6 if g['scale'] < 45 else 0.7       # M3 insert+screw vs M2 (A)
    npts = n_fastener_pts(g, mods)
    M['fasteners, inserts, seals'] = 0.5 * M30['fasteners, inserts, sealant'] * f**2 + 0.5 * M30['fasteners, inserts, sealant'] * (npts * mpt) / (FAST30 * 1.6)
    M['wiring + harness'] = WIRE_K * wiring_raw(g, I['tail_rotor'], I['peak'], I['edf'], pick['nserv'])
    M['avionics'] = AVIONICS[pick['av']]['mass_g']
    M[f"servos ({pick['nserv']})"] = SERVOS[pick['servo']]['mass_g'] * pick['nserv']
    M['bow EDFs (2)'] = 2 * EDFS[pick['edf']]['mass_g']
    M['tail contra motor + props'] = TAILS[pick['tail']]['mass_g']
    M['battery'] = BATTS[pick['batt']]['mass_g']
    if pick['perception']: M['perception tier (Pi 5, cams)'] = M30['perception tier']
    return M

# ------------------------------------------------------------------ evaluation of one (scale, hardware) pair
# Takeoff power modes (t321u: lower the current). EDF thrust fraction k_T -> fan speed sqrt(k_T) -> power/current k_T^1.5.
# EDF-assist mode: outlets 30 deg down, so only cos(30) of the EDF thrust is horizontal; EDF-assist lift is NOT credited (conservative).
MODES = {'PAR50': dict(kT=0.5, horiz=math.cos(math.radians(30)), label='baseline: tail full + EDFs at 50 % thrust as EDF-assist blowers'),
         'TAIL':  dict(kT=0.0, horiz=0.0, label='tail only (EDFs off / idle)'),
         'FULL':  dict(kT=1.0, horiz=1.0, label='full throttle, all motors (outlets aft)')}
BASE_MODE = 'PAR50'

def takeoff_run(m_kg, W, S, Cx0, Vh, VLO, T_tail, P_tail, e_full, kT, horiz, Vb):
    """1-D water run to VLO. Returns time, distance, peak and mean battery current/power (EDF current ~ kT^1.5)."""
    CLrun = 0.7; v = x = tt = 0.0; dt = 0.005; Is = []; Ps = []
    while v < VLO:
        qq = 0.5 * RHO * v * v; Weff = W - qq * S * CLrun
        Te = 2 * e_full['T0'] * kT * max(0.0, 1 - v / e_full['Vj']) * horiz
        a = (T_tail(v) + Te - water_res(v, Weff, Vh) - qq * S * (Cx0 + K_GE * CLrun**2)) / m_kg
        P = P_tail(v) + 2 * e_full['Pb'] * kT**1.5
        Is.append(P / Vb); Ps.append(P)
        if a <= 0 or tt > 60: return dict(t=np.nan, x=np.nan, Ipk=max(Is), Iavg=np.mean(Is), Ppk=max(Ps), Pavg=np.mean(Ps))
        v += a * dt; x += v * dt; tt += dt
    return dict(t=tt, x=x, Ipk=max(Is), Iavg=np.mean(Is), Ppk=max(Ps), Pavg=np.mean(Ps))

_TT = {}; _ST = {}
def _static(tk, Vb, Rw):
    key = (tk, round(Vb, 3), round(Rw, 4))
    if key not in _ST: _ST[key] = contra_full(TAILS[tk], Vb, 0.0, Rw)
    return _ST[key]
def tail_table(tk, Vb, Rw):
    key = (tk, round(Vb, 3), round(Rw, 4))
    if key not in _TT:
        vg = np.linspace(0, 30, 31); ss = [contra_full(TAILS[tk], Vb, v, Rw) for v in vg]
        _TT[key] = (vg, np.array([x['T'] for x in ss]), np.array([x['Pb'] for x in ss]))
    return _TT[key]

def evaluate(g, mods, pick):
    b = BATTS[pick['batt']]; t = TAILS[pick['tail']]; e = EDFS[pick['edf']]
    ns = b['s']; Vb_to = ns * 3.575; Vb_cr = ns * 3.75          # (B) 14.3 V loaded 4S; (A) mid-SOC cruise
    L_run = 0.62 * g['L_cad_mm'] / 1000
    st = _static(pick['tail'], Vb_to, 0.0)
    Rw = 2 * L_run * AWG_OHM_PER_M[awg_for(st['Imax_rotor'])]
    st = _static(pick['tail'], Vb_to, Rw); ed = edf_state(e, Vb_to, 0.0)
    kb = MODES[BASE_MODE]['kT'] if g['scale'] != 30 else 1.0     # 1:30 harness was sized for full EDF current
    I = dict(tail_rotor=st['Imax_rotor'], edf=ed['I'] * kb**1.5, peak=(st['Pb'] + 2 * ed['Pb'] * kb**1.5) / Vb_to)
    M = mass_buildup(g, mods, pick, I); m = sum(M.values()); W = m / 1000 * G; S = g['S_m2']; mac = g['mac_mm'] / 1000
    V = 15.0
    for _ in range(6):
        Re = V * mac / NU
        Vs = {k: math.sqrt(2 * W / (RHO * S * clmax(k, Re))) for k in ('free', 'ge', 'ge_flap')}
        V = 1.27 * Vs['ge']
    Vcr = V; q = 0.5 * RHO * Vcr**2; CL = W / (q * S); Cx0 = cx0(Re)
    D_cr = q * S * (Cx0 + K_GE * CL**2); D_free = q * S * (Cx0 + K_FREE * CL**2)
    cr = contra_for_thrust(t, D_cr, Vb_cr, Vcr, Rw); tail_at_cr = np.interp(Vcr, *tail_table(pick['tail'], Vb_cr, Rw)[:2])
    P_av = AVIONICS[pick['av']]['P_W'] + (32.0 if pick['perception'] else 0.0)
    P_cr = cr['Pb'] + P_av; E_Wh = 0.8 * b['Ah'] * ns * 3.7; endur = E_Wh / P_cr * 60
    Vh = hump_speed(g['scale']); Rh = HUMP_RW * W; VLO = 1.1 * Vs['ge_flap']
    vg, Tt, Pt = tail_table(pick['tail'], Vb_to, Rw); Pt = Pt + P_av
    T_tail = lambda v: np.interp(v, vg, Tt); P_tail = lambda v: np.interp(v, vg, Pt)
    runs = {k: takeoff_run(m / 1000, W, S, Cx0, Vh, VLO, T_tail, P_tail, ed, md['kT'], md['horiz'], Vb_to) for k, md in MODES.items()}
    hm = {k: (T_tail(Vh) + 2 * edf_state(e, Vb_to, Vh)['T'] * md['kT'] * md['horiz']) / Rh for k, md in MODES.items()}
    T0 = st['T'] + 2 * ed['T0']
    zw = waterline(m / 1000, g['scale'], S); keel = G30['keel_z_mm'] * g['f']
    V_res = hull_total_volume(g['scale']) + S * 0.14 * mac * 0.68
    m_froude = A90['mtow_kg'] / g['scale']**3 / 1.025
    H = 0.5 * 0.5 * RHO * (1.4 * Vcr)**2 * 0.01961 * g['f']**2 * 0.0456 * g['f']
    r = dict(scale=g['scale'], mass_g=m, W_N=W, wl_gdm2=m / (S * 100), Vs_free=Vs['free'], Vs_ge=Vs['ge'], Vs_flap=Vs['ge_flap'],
             V_cruise=Vcr, V_froude=A90['cruise_kmh'] / 3.6 / math.sqrt(g['scale']), Re_cruise=Re, Re_stall=Vs['ge'] * mac / NU,
             D_cruise=D_cr, D_free=D_free, LD_ge=W / D_cr, T_static=T0, T_tail_static=st['T'], T_edf_static=2 * ed['T0'],
             TW=T0 / W, TW_base=(st['T'] + 2 * ed['T0'] * MODES[BASE_MODE]['kT'] * MODES[BASE_MODE]['horiz']) / W, TW_tail=st['T'] / W,
             hump_N=Rh, V_hump=Vh, hump_margin=hm[BASE_MODE], hump_tail_only=hm['TAIL'], hump_full=hm['FULL'],
             hump_excess_tail_N=T_tail(Vh) - Rh,
             cruise_margin=tail_at_cr / D_cr, P_cruise_W=P_cr, I_cruise=P_cr / Vb_cr, endur_min=endur,
             bus_V_loaded=Vb_to, cells=ns, tail_I_static=st['Pb'] / Vb_to, edf_I_each_full=ed['I'],
             t_takeoff=runs[BASE_MODE]['t'], x_takeoff=runs[BASE_MODE]['x'], VLO=VLO,
             z_wl_mm=zw, draft_mm=zw - keel, wing_immersion_mm=max(zw, 0), reserve_buoy=V_res * RHO_W / (m / 1000),
             m_froude_g=m_froude * 1000, mass_vs_froude=m / 1000 / m_froude, hinge_kgcm=H / G * 100, Rw_tail=Rw,
             ge_h_mm=0.15 * g['mac_mm'], wave_lo_mm=A90['wave_limit_m'][0] / g['scale'] * 1000,
             wave_hi_mm=A90['wave_limit_m'][1] / g['scale'] * 1000, tail_rpm=st['rpm'],
             prop_ratio=t['D_in'] * 25.4 / g['prop_scale_mm'])
    for k in MODES:
        for q_ in ('t', 'x', 'Ipk', 'Iavg', 'Ppk', 'Pavg'): r[f'{k}_{q_}'] = runs[k][q_]
    r['I_peak'] = runs[BASE_MODE]['Ipk']; r['C_peak'] = r['I_peak'] / b['Ah']; r['C_peak_full'] = runs['FULL']['Ipk'] / b['Ah']
    return r, M

# ------------------------------------------------------------------ fit / access checks
def fits(g, pick):
    why = []; e = EDFS[pick['edf']]; b = BATTS[pick['batt']]; sv = SERVOS[pick['servo']]
    if b['s'] not in e['cells']: why.append('EDF/pack voltage')
    if pick['tail'].startswith('CR2805') and b['s'] > 3: why.append('CR2805 is 2-3S')
    if 2 * e['od_mm'] + 6 > g['bow_w_mm']: why.append('EDF pair wider than scale bow')
    if e['od_mm'] + 4 > 174.0 * g['f'] * 0.6: why.append('EDF taller than 60 % of the bow section (174 mm at 1:30)')
    bd = sorted(b['dims'], reverse=True)
    if not (bd[1] <= g['tray_w_mm'] and bd[2] <= g['box_h_fwd_mm'] * 0.65 and bd[0] <= (600 - 380) * g['f'] - 10):
        why.append('pack does not fit the battery sled')
    fc = AVIONICS[pick['av']]['fc_dims']
    if min(fc[0], fc[1]) > g['tray_w_mm']: why.append('FC/ESC wider than sled')
    if sv['dims'][1] > 0.8 * g['wing_t_ail_mm'] and sv['dims'][1] > g['fin_t_mm'] * 0.8: why.append('servo too thick for wing/fin')
    if pick['perception'] and g['tray_w_mm'] < 60: why.append('Pi 5 does not fit')
    if pick['av'] == 'full' and g['scale'] > 40: why.append('full stack only >= 1:40')
    return why

def access(g):
    a = dict(scale=g['scale'], B_mm=g['B_mm'], B_int_mm=g['B_int_mm'], tray_w_mm=g['tray_w_mm'], hatch_w_mm=g['hatch_w_mm'],
             box_h_fwd_mm=g['box_h_fwd_mm'], box_h_ctr_mm=g['box_h_ctr_mm'], rail_wxh=f"{g['rail_w_mm']:.1f}x{g['rail_h_mm']:.1f}",
             rail_pitch_buttline_mm=g['B_int_mm'] - g['rail_h_mm'], wl_rail_z_mm=(0.25 * g['box_h_fwd_mm'], 0.70 * g['box_h_fwd_mm']))
    a['hand_entry'] = g['hatch_w_mm'] >= ACCESS['hand_entry_mm'][0]
    a['two_finger'] = g['hatch_w_mm'] >= ACCESS['two_finger_pinch_mm']
    a['ark4in1_on_sled'] = g['tray_w_mm'] >= ARK_4IN1_DIMS[1] + 1
    a['xt60_pinch_in_joint'] = min(g['B_int_mm'], g['box_h_fwd_mm']) >= ACCESS['two_finger_pinch_mm']
    a['joint_screws'] = 'internal flanges, reach by hand' if a['hand_entry'] else 'radial M2 screws from outside (flush, underside)'
    return a

# ------------------------------------------------------------------ main
def main():
    global WIRE_K, FAST30
    g30 = geom(30); mods30 = modules(g30); FAST30 = n_fastener_pts(g30, mods30) * 1.0
    base = dict(tail='CR2816+8x6E', edf='XFly50', batt='4S3300', servo='SavoxKST', av='full', nserv=9, perception=True)
    WIRE_K = 1.0
    st = contra_full(TAILS[base['tail']], 14.3, 0, 0.032); ed = edf_state(EDFS['XFly50'], 14.3, 0)
    raw = wiring_raw(g30, st['Imax_rotor'], (st['Pb'] + 2 * ed['Pb']) / 14.3, ed['I'], 9); WIRE_K = 281.0 / raw
    r30, M30b = evaluate(g30, mods30, base)
    say('  1:30 modes: ' + ' | '.join(f"{k}: TO {r30[k+'_t']:.2f} s, I pk/avg {r30[k+'_Ipk']:.0f}/{r30[k+'_Iavg']:.0f} A" for k in MODES)
        + f"; tail-only hump excess {r30['hump_excess_tail_N']:.1f} N (1:30 Julia: 12.1 N)")
    say('PROJECT SNOOPY: Orlyonok A-90 scale study  (Python port; validated against the 1:30 Julia study)')
    say(f'wiring calibration k = {WIRE_K:.2f}; fastener points at 1:30 = {FAST30:.0f}')
    say('VALIDATION 1:30 walk tier (this script vs analysis/propulsion-sizing/results):')
    say(f"  mass {r30['mass_g']:.0f} g (3380) | Vs free/GE/flap {r30['Vs_free']:.1f}/{r30['Vs_ge']:.1f}/{r30['Vs_flap']:.1f} (12.3/11.8/10.7)")
    say(f"  cruise {r30['V_cruise']:.1f} m/s drag {r30['D_cruise']:.2f} N (15 m/s, 2.35 N) | tail static {r30['T_tail_static']:.1f} N (19.3) "
        f"| EDF pair {r30['T_edf_static']:.1f} N (16.6) | T/W {r30['TW']:.2f} (1.08)")
    say(f"  endurance {r30['endur_min']:.0f} min (26 on 3300) | peak {r30['I_peak']:.0f} A (~105-118) | takeoff no-EDF-assist {r30['t_takeoff']:.2f} s "
        f"{r30['x_takeoff']:.1f} m (1.84 s, 11.0 m)")
    rows = []; picks_all = {}; builds = {}; acc_rows = []; mod_rows = []
    for s in SCALES:
        g = geom(s); mods = modules(g); best = None; cands = 0
        for tl, ef, bt, sv, av in itertools.product(TAILS, EDFS, BATTS, SERVOS, AVIONICS):
            for perc in ([True, False] if av == 'full' else [False]):
                nserv = 9 if s <= 48 else 7
                pk = dict(tail=tl, edf=ef, batt=bt, servo=sv, av=av, nserv=nserv, perception=perc)
                if s == 30: pk = dict(base)
                if fits(g, pk) and s != 30: continue
                r, M = evaluate(g, mods, pk)
                sf = SERVOS[pk['servo']]['torque_kgcm'] / max(r['hinge_kgcm'], 1e-6)
                ok = (r['TW'] >= REQ['TW_min'] and r['hump_margin'] >= REQ['hump_margin_min'] and r['hump_tail_only'] >= REQ['hump_tail_only_min']
                      and r['cruise_margin'] >= REQ['cruise_margin_min'] and r['endur_min'] >= REQ['endur_min']
                      and r['I_peak'] <= REQ['C_use'] * BATTS[pk['batt']]['C'] * BATTS[pk['batt']]['Ah'] and sf >= REQ['servo_torque_sf']
                      and not np.isnan(r['t_takeoff']) and not np.isnan(r['TAIL_t'])
                      and (s < 45 or r['I_peak'] <= REQ['I_peak_small']))
                cands += 1
                # objective: lightest; ties broken toward ARK carry-over (compact/full) and scale-like props
                # objective (A): grams + 2 g per A of baseline peak current - 6 g per minute of endurance
                #   + 40 g penalty for leaving the ARK stack + 30 g per 1.0 of prop oversize beyond 1.4x scale
                key = (not ok, r['mass_g'] + 2.0 * r['I_peak'] - 6.0 * r['endur_min'] + (0 if pk['av'] != 'micro' else 40)
                       + 30 * max(0, r['prop_ratio'] - 1.4))
                if best is None or key < best[0]: best = (key, pk, r, M, ok, sf)
                if s == 30: break
            if s == 30: break
        if best is None:
            say(f'1:{s}: no hardware set fits'); continue
        _, pk, r, M, ok, sf = best
        r.update(dict(L_mm=g['L_mm'], L_in=g['L_mm'] / 25.4, span_mm=g['span_mm'], S_dm2=g['S_m2'] * 100, mac_mm=g['mac_mm'],
                      height_mm=g['height_mm'], feasible=ok, servo_sf=sf, n_candidates=cands,
                      tail=pk['tail'], edf=pk['edf'], batt=pk['batt'], servo=pk['servo'], av=pk['av'], nserv=pk['nserv'],
                      perception=pk['perception'], mass_lb=r['mass_g'] / 453.6))
        rows.append(r); picks_all[s] = pk; builds[s] = M
        a = access(g); acc_rows.append(a)
        for mm in mods: mod_rows.append(dict(scale=s, module=mm['name'], kind=mm['kind'], L=mm['dims'][0], W=mm['dims'][1], H=mm['dims'][2],
                                             fits_one_piece=mm['fits_bed_one_piece'], print_pieces=mm['pieces']))
    # ------------------------------------------------------------ write
    def wcsv(name, rr):
        keys = list(rr[0].keys())
        with open(os.path.join(OUT, name), 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
            for x in rr: w.writerow({k: (f'{v:.4g}' if isinstance(v, float) else v) for k, v in x.items()})
    wcsv('scale_sweep.csv', rows); wcsv('access_rails.csv', acc_rows); wcsv('modules.csv', mod_rows)
    allg = sorted({k for M in builds.values() for k in M})
    with open(os.path.join(OUT, 'mass_buildup.csv'), 'w') as fh:
        fh.write('group,' + ','.join(f'1:{s}' for s in SCALES) + '\n')
        for k in allg: fh.write(f'"{k}",' + ','.join(f"{builds[s].get(k, 0):.1f}" for s in SCALES) + '\n')
        fh.write('TOTAL,' + ','.join(f"{sum(builds[s].values()):.1f}" for s in SCALES) + '\n')
    json.dump(dict(picks=picks_all, req=REQ, wire_k=WIRE_K), open(os.path.join(OUT, 'picks.json'), 'w'), indent=1)
    say('\nSWEEP (best feasible hardware set per scale):')
    hdr = ' scale  L mm  span  S dm2  MAC  mass g  g/dm2  Vs/VsGE/flap   Vcr  Re_cr  T/W  hump  tailonly endur  TO s/m   wl mm m/mF  feas  picks'
    say(hdr)
    for r in rows:
        say(f" 1:{r['scale']:<3d} {r['L_mm']:5.0f} {r['span_mm']:5.0f} {r['S_dm2']:5.1f} {r['mac_mm']:4.0f} {r['mass_g']:6.0f} {r['wl_gdm2']:6.1f} "
            f"{r['Vs_free']:4.1f}/{r['Vs_ge']:4.1f}/{r['Vs_flap']:4.1f} {r['V_cruise']:5.1f} {r['Re_cruise']/1e3:5.0f}k {r['TW']:4.2f} {r['hump_margin']:4.1f}x "
            f"{r['hump_tail_only']:4.1f}x {r['endur_min']:5.1f} {r['t_takeoff']:4.1f}/{r['x_takeoff']:4.1f} {r['z_wl_mm']:5.1f} {r['mass_vs_froude']:4.2f} "
            f"{'Y' if r['feasible'] else 'N'}  {r['tail']} | 2x{r['edf']} | {r['batt']} | {r['nserv']}x{r['servo']} | {r['av']}")
    say('\nACCESS / RAILS:')
    for a in acc_rows:
        say(f" 1:{a['scale']:<3d} beam {a['B_mm']:5.1f}  int {a['B_int_mm']:5.1f}  sled w {a['tray_w_mm']:5.1f}  hatch {a['hatch_w_mm']:5.1f}  "
            f"box h fwd/ctr {a['box_h_fwd_mm']:5.1f}/{a['box_h_ctr_mm']:5.1f}  rail {a['rail_wxh']}  hand {a['hand_entry']}  2-finger {a['two_finger']}  "
            f"ARK4in1 sled {a['ark4in1_on_sled']}  joints: {a['joint_screws']}")
    open(os.path.join(OUT, 'results.txt'), 'w').write('\n'.join(LOG) + '\n')

if __name__ == '__main__':
    main()
