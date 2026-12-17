#!/usr/bin/env python3
"""Pop-up + glide-back Monte Carlo, Project Snoopy v6.7 (longitudinal 3-DoF + prescribed coordinated bank).
Plant: aero tables of the SITL physics model (OpenFOAM 3D RANS v6.4 sweep, CL/CD/Cm vs h/c & alpha) [OF3D-v6.4],
control/damping derivatives [EST, physics model], water contact spring-damper [physics model], thrust tables [JL prop tables x1.23].
Mass/inertia v6.7: 1.7845 kg, Iyy 0.1847 kg m2, CG 45 % MAC, z_cg 78.4 mm [DYAD-HL Prompt A summary].
Controller: Python port of snoopy_popup.lua (HOLD/ACCEL/CLIMB/TURN/ROLLOUT/DESCEND, slew_h, height->gamma->theta->q) +
ArduPlane pitch-rate PID (FF/P/I/D) with the headless-Dyad tuned gains [tuned_gains.json], 50 Hz frame, Lua->rate one-frame lag.
Servo: ES08MA II elevator on the E1b 7.0 mm hole: tau 19.3 ms (8.23 Hz -3 dB), delay 15.3 ms (incl 4 ms gyro), surface rate 269 deg/s,
deadband 0.115 deg, travel -25/+23.9 deg (reach at 16 m/s a8) [DYAD-HL/JL Prompt A]. Height sensor: 25 ms latency, ToF noise 3 mm, wand <0.17 m noise 4 mm.
usage: popup_mc.py N SEED OUTDIR
"""
import sys, os, math, json, csv, random
HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.81; RHO = 1.225; S = 0.24896; MAC = 0.24305; B = 1.0395
# ------------------------------------------------ aero tables (copied from the SITL physics model)
R = {r['case']: r for r in csv.DictReader(open(f'{HERE}/data/of_cases.csv'))}
fv = lambda c, k: float(R[c][k])
def lin(c1, c2):
    a1, a2 = math.radians(1.5), math.radians(4.0)
    sCL = (fv(c2, 'Cl_all') - fv(c1, 'Cl_all')) / (a2 - a1); sCm = (fv(c2, 'Cm_all') - fv(c1, 'Cm_all')) / (a2 - a1)
    k = (fv(c2, 'Cd_all') - fv(c1, 'Cd_all')) / (fv(c2, 'Cl_all') ** 2 - fv(c1, 'Cl_all') ** 2)
    return [fv(c1, 'Cl_all') - sCL * a1, sCL, fv(c1, 'Cm_all') - sCm * a1, sCm, fv(c1, 'Cd_all') - k * fv(c1, 'Cl_all') ** 2, k]
TAB = {0.2: lin('h020_a15', 'h020_a40'), 0.3: lin('h030_a15', 'h030_a40'), 0.5: lin('h050_a15', 'h050_a40')}
FREE = lin('free_a15', 'free_a40')
KL05 = fv('h050_a15', 'Cl_all') / fv('free_a15', 'Cl_all') - 1
HC = [0.5, 1.0, 2.0, 4.0, 8.0]; GAIN = [x / KL05 for x in [KL05, 0.1249 / 1.112 * 0.85, 0.1249 / 2.112 * 0.5, 0.1249 / 4.112 * 0.15, 0.0]]
def interp(x, xs, ys):
    if x <= xs[0]: return ys[0]
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]: w = (x - xs[i]) / (xs[i + 1] - xs[i]); return ys[i] * (1 - w) + ys[i + 1] * w
    return ys[-1]
def mix(a, b, w): return [a[i] * (1 - w) + b[i] * w for i in range(6)]
def coeffs(hc):
    hc = max(hc, 0.2)
    if hc <= 0.3: return mix(TAB[0.2], TAB[0.3], (hc - 0.2) / 0.1)
    if hc <= 0.5: return mix(TAB[0.3], TAB[0.5], (hc - 0.3) / 0.2)
    gfr = interp(math.log(min(hc, 8.0)), [math.log(x) for x in HC], GAIN)
    return [FREE[i] + (TAB[0.5][i] - FREE[i]) * gfr for i in range(6)]
CLMAX = 1.2; A_STALL = (CLMAX - FREE[0]) / FREE[1]
CL_DE, CM_DE, CM_Q = 0.62, -1.76, -20.0
TT = [list(map(float, l.split(','))) for l in open(f'{HERE}/data/thrust_vs_airspeed.csv').read().split('\n')[1:] if l.strip()]
VT = sorted(set(r[0] for r in TT)); THL = sorted(set(r[1] for r in TT))
TC = [[0.0] * len(VT) for _ in THL]
for r in TT: TC[THL.index(r[1])][VT.index(r[0])] = r[2] * 1.23
def thrust(V, thr):
    if thr <= 0.02: return 0.0
    rows = [interp(V, VT, TC[i]) for i in range(len(THL))]
    if thr < THL[0]: return max(0.0, rows[0] * (thr / THL[0]) ** 2)
    return interp(thr, THL, rows)
GA_ = json.load(open(f'{HERE}/data/tuned_gains.json'))['gains']; GA = GA_
KAP = math.pi / 4
def run(seed, disp=True, trace=False, mode='turn', hold_s=1.5, gains='it7', servo='e1b', GC=None, slew=False, T_END=None, gust_scale=1.0, chop_max=0.015, vbias=-0.6, qfix=False):
    rnd = random.Random(seed); U = (lambda a, b: rnd.uniform(a, b)) if disp else (lambda a, b: 0.5 * (a + b)); N = (lambda s: rnd.gauss(0, s)) if disp else (lambda s: 0.0)
    d = dict(m=1.7845 * (1 + N(0.02)), Iyy=0.1847 * (1 + N(0.05)), dcg=N(0.01), kCL=1 + N(0.03), kCme=1 + N(0.08), kT=1 + N(0.05), kCD=1 + N(0.05),
             tau=0.01934 * (1 + N(0.15)), dly=max(0.008, 0.01526 + N(0.003)), hdly=max(0.010, 0.025 + N(0.005)), hbias=N(0.003),
             chop=U(0.0, chop_max), lam=U(1.0, 2.5), ph=U(0, 2 * math.pi),
             gw=N(0.5) * gust_scale, gu=N(0.7) * gust_scale, gt=U(10.0, 20.0), gL=U(4.0, 12.0), trig=U(6.0, 6.5))
    m, Iyy = d['m'], d['Iyy']; ZCG = 0.0784
    # contact points body (x fwd, z down) rel CG; floats at y=+-0.534 [physics model PTS], bow [EST]
    PTS = [(-0.138, 0.534, 0.1003), (0.151, 0.534, 0.093), (-0.138, -0.534, 0.1003), (0.151, -0.534, 0.093), (0.0, 0.0, 0.0945), (-0.35, 0.0, 0.083), (0.50, 0.0, 0.070)]
    DT = 1 / 400.0; NFR = 8; nd = max(1, round(d['dly'] / DT)); nh = max(1, round(d['hdly'] / DT))
    # state: x, z (up, CG height above still water), u_e, w_e (earth, up +), theta, q, phi
    hw0 = 0.085; x = 0.0; z = hw0 + ZCG; V = 12.5; gam = 0.0; al = math.radians(3.0); q = 0.0; phi = 0.0; th = al
    s_el = 0.0; buf = [0.0] * nd; bi = 0; hb = [hw0] * nh; hi = 0; thr_s = 0.5
    # controller state
    st = 'HOLD'; t_st = 0.0; Iq = 0.0; dprev = 0.0; dfilt = 0.0; qcmd = 0.0; qcmd_next = 0.0; ncmd = 0.0; igam = 0.0; iv = 0.0; ih = 0.0; HT = None; hdotf = 0.0; hm_prev = hw0
    turned = 0.0; phic = 0.0; settle = 0.0; thrc = 50.0; qn_prev = 0.0; prate = 0.0
    P = dict(H_CRUISE=0.085, H_TURN=0.80, V_CRUISE=12.5, V_TURN=14.0, BANK=45.0, K_H=GA_['SGT_K_H'], CLIMB=0.8, SINK=0.6, K_GAM=4.0, I_GAM=GA_['SGT_I_GAM'],
             K_PHI=GA_['SGT_K_PHI'], RRATE=60.0, THR_TRIM=50.0, K_V=GA_['SGT_K_V'], I_V=GA_['SGT_I_V'], PTCH_MAX=15.0, PTCH_MIN=-6.0, ACC_TOUT=3.0, V_ENTRY=14.0,
             K_TH=GA_['SGT_K_TH'], TH_TRIM=3.5, K_GAM_GE=GA_['SGT_K_GAM_GE'], GE_H=0.25, I_H=0.1, ROLLIN=0.6, LIM_A=0.041, LIM_R=0.544, LIM_OFF=10.8)
    if gains == 'it7':   # SITL tsc5 gains (lua defaults + snoopy_sitl.parm) for validation against the SITL trace
        P.update(K_H=1.5, K_TH=3.0, K_GAM_GE=1.5, I_GAM=0.5, K_V=10.0, I_V=4.0, K_PHI=3.0)
        GA = dict(GA_, PTCH_RATE_FF=0.70, PTCH_RATE_P=0.20, PTCH_RATE_I=0.10, PTCH_RATE_D=0.003)
    elif gains == 'julia':
        P.update(K_H=0.53032, K_TH=3.8806, K_GAM_GE=2.0, I_GAM=0.5, K_V=20.0, I_V=10.0, K_PHI=4.8481)
        GA = dict(GA_, PTCH_RATE_FF=0.45381, PTCH_RATE_P=0.48875, PTCH_RATE_I=1.9458, PTCH_RATE_D=0.0046037)
    else: GA = GA_
    if GC:      # candidate: SGT_* (without prefix) into P, PTCH_RATE_* into GA
        GA = dict(GA)
        for kk, vv in GC.items():
            if kk.startswith('PTCH_RATE_'): GA[kk] = vv
            elif kk in P: P[kk] = vv
    gq = dict(FF=GA['PTCH_RATE_FF'] / KAP, P=GA['PTCH_RATE_P'] / KAP, I=GA['PTCH_RATE_I'] / KAP, D=GA['PTCH_RATE_D'] / KAP); IMAX = 0.3 / KAP
    wd = 2 * math.pi * 20.0
    if servo == 'sitl': d['tau'] = 0.005; d['dly'] = 0.0025; nd = 1
    rate_n = math.radians(269.2) / math.radians(25.0); db_n = math.radians(0.115) / math.radians(25.0)
    def water(xx, tt): return d['chop'] * math.sin(2 * math.pi * xx / d['lam'] + d['ph'])
    def phimax(h): a = (h + P['LIM_A']) / P['LIM_R']; return 90.0 if a >= 1 else max(0.0, math.degrees(math.asin(max(-1, a))) - P['LIM_OFF'])
    T_END = T_END or 30.0; k = 0;
    hstep_t = 20.0 if mode == 'step' else 1e9
    hsum = []
    out = dict(t_first=None, strikes_after=0, peak_h=0.0, min_gap=9.0, min_gap_after=9.0, strikes=0, nose_in=0, t_settle=None, t_desc=None, minV=99.0, maxpitch=-99, maxn=0.0, maxde=0.0, sat_frac=0.0)
    tr = []; nsat = 0; inband = 0.0; t_trig = d['trig'] if mode not in ('hold', 'step') else 1e9
    while k * DT < T_END:
        t = k * DT
        # ---------- geometry / aero  (wind-axis states: V, gam inertial; al inertial AoA; theta = gam + al cos(phi))
        gfac = 0.5 * (1 - math.cos(2 * math.pi * (t - d['gt']) * 12.5 / d['gL'])) if d['gt'] <= t < d['gt'] + d['gL'] / 12.5 else 0.0
        cphi = math.cos(phi); sph = math.sin(phi)
        th = gam + al * cphi
        vx = V * math.cos(gam); vz = V * math.sin(gam)
        vxa = vx + d['gu'] * gfac; vza = vz - d['gw'] * gfac; Va = math.hypot(vxa, vza); gama = math.atan2(vza, vxa); dl_ = gama - gam
        ala = al - dl_ / max(cphi, 0.5)
        hw = z - ZCG - water(x, t); hc = hw / MAC
        c = coeffs(hc); qd = 0.5 * RHO * Va * Va
        de = -s_el * math.radians(25.0)
        if ala > A_STALL: CL = (c[0] + c[1] * A_STALL) * d['kCL'] - 2.5 * (ala - A_STALL); CDx = 1.2 * (ala - A_STALL)
        else: CL = (c[0] + c[1] * ala) * d['kCL']; CDx = 0.0
        CL += CL_DE * de
        CLf = FREE[0] + FREE[1] * ala
        CD = (c[4] + c[5] * CL * CL) * d['kCD'] + 0.15 * max(0.0, CLf - 0.65) ** 2 + CDx
        Cm = c[2] + c[3] * ala + CM_DE * d['kCme'] * de + CM_Q * q * 0.5 * MAC / max(Va, 3) + CL * d['dcg']
        T = thrust(Va, thr_s) * d['kT']
        L = qd * S * CL; D = qd * S * CD
        Fa = T * math.cos(al) - D * math.cos(dl_) + L * math.sin(dl_) * cphi       # along the inertial path
        Fn = L * math.cos(dl_) + D * math.sin(dl_) + T * math.sin(al)              # in the lift plane, normal to the path
        My = qd * S * MAC * Cm - (0.3113 - ZCG) * T
        # water contact (earth-frame vertical normal force + friction, as in the SITL physics model)
        contact = False; gapmin = 9.0; nose = False; Nz = 0.0; Fxc = 0.0
        sth, cth = math.sin(th), math.cos(th)
        for i, (px, py, pz) in enumerate(PTS):
            zr = (pz * cphi - py * sph)
            ze = z + px * sth - zr * cth      # point height (up)
            xe = x + px * cth + zr * sth
            gap = ze - water(xe, t)
            if i < 4: gapmin = min(gapmin, gap)
            if gap < 0:
                vze = vz + q * px * cth
                Nf = 4000 * (-gap) + 60 * max(-vze, 0)
                Nz += Nf; Fxc -= 0.6 * Nf; My += Nf * px * cth - 0.6 * Nf * pz; contact = True
                if i == 6: nose = True
        Fa += Fxc * math.cos(gam) + Nz * math.sin(gam); Fnc = -Fxc * math.sin(gam) + Nz * math.cos(gam)
        # ---------- sensors (delayed height) and controller at 50 Hz
        if k % NFR == 0:
            hmeas = hb[hi] + d['hbias'] + (random.Random(seed * 100003 + k).gauss(0, 0.003 if hb[hi] > 0.17 else 0.0025))
            raw = (hmeas - hm_prev) / (NFR * DT); hm_prev = hmeas; hdotf += (max(-5, min(5, raw)) - hdotf) * 0.25
            hdot = vz; Vm = V + vbias; dtc = NFR * DT; tsec = t - t_st
            # state machine
            if st == 'HOLD':
                tgt = (P['H_CRUISE'], P['V_CRUISE'], 0.0)
                if t >= t_trig and out['t_desc'] is None and turned == 0.0: st = 'ACCEL'; t_st = t
            elif st == 'ACCEL':
                ve = max(P['V_ENTRY'], P['V_TURN']); tgt = (P['H_CRUISE'] + 0.02, ve, 0.0)
                if Vm >= ve - 0.3 or tsec > P['ACC_TOUT']: st = 'CLIMB'; t_st = t
            elif st == 'CLIMB':
                tgt = (P['H_TURN'], P['V_TURN'], 0.0)
                if mode == 'hop':
                    if hmeas >= P['H_TURN'] - 0.05: st = 'LEVEL'; t_st = t
                elif phimax(hmeas) >= P['ROLLIN'] * P['BANK'] or hmeas > 1.15: st = 'TURN'; t_st = t
            elif st == 'LEVEL':
                tgt = (P['H_TURN'], P['V_TURN'], 0.0)
                if tsec >= hold_s: st = 'DESCEND'; t_st = t; igam = 0.0; iv = 0.0; ih = 0.0; out['t_desc'] = t
            elif st == 'TURN':
                tgt = (P['H_TURN'], P['V_TURN'], P['BANK'])
                psid = math.degrees(G * math.tan(abs(phi)) / max(Vm, 5)); lead = psid * (abs(math.degrees(phi)) / P['RRATE']) * 0.5 + 2
                if turned >= 180 - lead: st = 'ROLLOUT'; t_st = t
            elif st == 'ROLLOUT':
                tgt = (P['H_TURN'], P['V_TURN'], 0.0)
                if abs(math.degrees(phi)) < 3: st = 'DESCEND'; t_st = t; igam = 0.0; iv = 0.0; ih = 0.0; out['t_desc'] = t
            elif st == 'DESCEND':
                tgt = (P['H_CRUISE'], P['V_CRUISE'], 0.0)
                settle = settle + dtc if abs(hmeas - P['H_CRUISE']) < 0.03 else 0.0
                if settle > 0.5: st = 'HOLD2'; t_st = t
            else: tgt = (P['H_CRUISE'], P['V_CRUISE'], 0.0)
            ht, vt, phit = tgt
            if t >= hstep_t and st == 'HOLD': ht = P['H_CRUISE'] + 0.015
            # slew
            if HT is None: HT = hmeas
            if not slew or ht >= HT: HT = ht
            else: HT = max(ht, HT - (0.4 if HT > 0.18 else 0.04) * dtc)
            # bank (limited by height rule)
            pm = phimax(hmeas) if hmeas < 1.15 else 45.0
            phic = max(-pm, min(pm, phit))
            # pitch rate loop (uses q_cmd from the previous Lua frame)
            scal = min(2.0, max(0.5, 13.0 / max(Vm, 5))) ** 2
            err = qcmd - q; Iq = max(-IMAX, min(IMAX, Iq + gq['I'] * err * dtc)); dde = (err - dprev) / dtc; dprev = err; dfilt += (dde - dfilt) * (1 - math.exp(-wd * dtc))
            ncmd = max(-1, min(1, scal * (gq['FF'] * qcmd + gq['P'] * err + Iq + gq['D'] * dfilt)))
            # Lua: height -> climb rate -> gamma -> theta -> q
            eh = HT - hmeas
            if hmeas < P['GE_H']: ih = max(-0.1, min(0.1, ih + P['I_H'] * eh * dtc))
            hdc = max(-P['SINK'], min(P['CLIMB'], P['K_H'] * eh + ih))
            gm = math.degrees(math.asin(max(-1, min(1, hdot / max(Vm, 5))))); gc = math.degrees(math.asin(max(-1, min(1, hdc / max(Vm, 5))))); e = gc - gm
            igam = max(-6, min(6, igam + P['I_GAM'] * e * dtc))
            bank_ff = P['TH_TRIM'] * (1 / max(cphi, 0.5) - 1)
            kg = P['K_GAM_GE'] if hmeas < P['GE_H'] else P['K_GAM']
            thc = max(P['PTCH_MIN'], min(P['PTCH_MAX'], P['TH_TRIM'] + bank_ff + gc + 0.25 * kg * e + igam))
            psidot = G * math.tan(phi) / max(Vm, 5); qff = psidot * math.sin(phi) * cth
            if qfix: qn = max(-45, min(45, max(-20, min(20, P['K_TH'] * (thc - math.degrees(th)))) + math.degrees(qff)))
            else: qn = P['K_TH'] * (thc - math.degrees(th)) + math.degrees(qff); qn = max(-20, min(20, qn))
            pd = math.degrees(th)
            if pd > P['PTCH_MAX']: qn = min(qn, 2.0 * (P['PTCH_MAX'] - pd))
            if pd < P['PTCH_MIN']: qn = max(qn, 2.0 * (P['PTCH_MIN'] - pd))
            qcmd = math.radians(qn_prev); qn_prev = qn      # Lua output is consumed by the rate loop at the next frame
            ev = vt - Vm; iv = max(-30, min(40, iv + P['I_V'] * ev * dtc)); thrc = max(0, min(100, P['THR_TRIM'] + P['K_V'] * ev + iv))
            if st == 'CLIMB' and Vm < P['V_TURN']: thrc = 100
            # heading bookkeeping
            if st in ('TURN', 'ROLLOUT'): turned += math.degrees(L * abs(math.sin(phi)) / (m * max(Vm, 5))) * dtc
        # ---------- actuators
        dl = buf[bi]; buf[bi] = ncmd; bi = (bi + 1) % nd
        ee = max(-1, min(1, dl)) - s_el
        ds = 0.0 if abs(ee) < 0.5 * db_n else max(-rate_n, min(rate_n, ee / d['tau']))
        s_el = max(-1.0, min(23.89 / 25.0, s_el + ds * DT)); nsat += abs(ds) >= rate_n * 0.999
        thr_s += DT * (thrc / 100 - thr_s) / 0.08
        pcmd = max(-60.0, min(60.0, P['K_PHI'] * (phic - math.degrees(phi))))          # deg/s, roll-rate demand
        prate += DT * (pcmd - prate) / 0.12                                             # roll-rate loop lag [EST]
        phi += math.radians(prate) * DT
        # ---------- integrate (semi-implicit Euler), wind-axis equations with bank
        q += My / Iyy * DT
        Vs = max(V, 3.0)
        gdot = (Fn * cphi + Fnc) / (m * Vs) - G * math.cos(gam) / Vs
        adot = q - (Fn + Fnc * cphi) / (m * Vs) + G * math.cos(gam) * cphi / Vs
        V += (Fa / m - G * math.sin(gam)) * DT; gam += gdot * DT; al += adot * DT
        x += vx * DT; z += vz * DT
        hb[hi] = hw; hi = (hi + 1) % nh
        # ---------- metrics
        if t >= t_trig:
            out['peak_h'] = max(out['peak_h'], hw); out['min_gap'] = min(out['min_gap'], gapmin); out['minV'] = min(out['minV'], V)
            out['maxpitch'] = max(out['maxpitch'], math.degrees(th)); out['maxn'] = max(out['maxn'], L / (m * G)); out['maxde'] = max(out['maxde'], abs(math.degrees(de)))
            if contact: out['strikes'] += 1
            if nose: out['nose_in'] = 1
        if out['t_desc'] is not None:
            out['min_gap_after'] = min(out['min_gap_after'], gapmin)
            if abs(hw - 0.085) < 0.015: inband += DT
            else: inband = 0.0; out['t_settle'] = None
            if inband >= 2.0 and out['t_settle'] is None: out['t_settle'] = t - 2.0 - out['t_desc']
            if out['t_first'] is None and abs(hw - 0.085) < 0.015 and t - out['t_desc'] > 1.0: out['t_first'] = t - out['t_desc']
            out['strikes_after'] += contact
        if mode in ('hold', 'step') and t > 4.0 and k % 8 == 0: hsum.append((t, hw, gapmin))
        if trace and k % 8 == 0: tr.append((round(t - t_trig, 3), round(hw, 4), round(math.degrees(th), 2), round(V, 2), round(math.degrees(phi), 1), round(math.degrees(de), 2), st, round(gapmin, 4)))
        if hw > 3 or V < 4: out['diverged'] = 1; break
        k += 1
    out['hold'] = hsum
    out['sat_frac'] = nsat / max(k, 1); out['strike_s'] = out['strikes'] * DT; out.update({'d_' + kk: v for kk, v in d.items()}); out['seed'] = seed
    out['t_trig'] = t_trig; out['t_desc_rel'] = None if out['t_desc'] is None else out['t_desc'] - t_trig
    return out, tr

if __name__ == '__main__':
    n, seed0, od = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; GS = sys.argv[4] if len(sys.argv) > 4 else 'dyad'; os.makedirs(od, exist_ok=True)
    rows = []; traces = {}
    nom, trn = run(0, disp=False, trace=True, mode='hop', gains=GS); traces['nominal'] = trn; rows.append(dict(nom, case='nominal'))
    for i in range(n):
        o, tr = run(seed0 + i, disp=True, trace=True, mode='hop', gains=GS); traces[str(seed0 + i)] = tr; rows.append(dict(o, case='mc'))
        if i % 50 == 0: print(i, round(o['peak_h'], 3), o['t_settle'], round(o['min_gap_after'], 4), o['strikes'], flush=True)
    keys = sorted(set().union(*[r.keys() for r in rows]))
    with open(f'{od}/mc_runs.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in rows]
    json.dump(traces, open(f'{od}/mc_traces.json', 'w'))
    print('done', len(rows))
