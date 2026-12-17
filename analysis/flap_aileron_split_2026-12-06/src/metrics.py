"""Per-split metrics table: roll, aileron margin, flap lift (free / GE 85 mm), trim, hinge/servo, torsion, mass.  Also sensitivity (tornado)."""
import json, math, csv, numpy as np
from roll import *
from requirements import *
SPL = [('S274 (current)', 0.27375), ('S310', 0.310), ('S337 (wood CAD)', 0.337), ('S370', 0.370), ('S400', 0.400), ('FLAPERON (full span)', None)]
T_SERVO = 1.6 * 9.81e-2          # N m, ES08MA II stall 1.6 kg.cm @4.8 V [BOM datasheet, CONFIRMED spec]
AMP_AIL = 40.0 / 30.0            # servo-deg per surface-deg of the CAD aileron linkage (table in Dyad A: 40 -> ~30/-30) [CAD]
GJ_STEEL2 = 79e9 * math.pi / 32 * 0.002 ** 4      # N m^2 [DER]
GJ_CF43 = 4.5e9 * math.pi / 32 * (0.004 ** 4 - 0.003 ** 4)   # [ASSUMED G=4.5 GPa]
Q = lambda V: 0.5 * RHO * V * V
HC85 = 0.085 / MAC
KGE85 = None
def kge_julia(hc): return 1 + 0.1669 / (max(hc, 0.17) + 0.38) ** 2.2        # the takeoff model's K_ge [SIM]
rows = []
cur = None
for nm, yb in SPL:
    fl = surface(Y_ROOT, yb if yb else SEMI); al = surface(yb if yb else Y_ROOT, SEMI)
    ha = hinge_coeffs(al['E_mean']); hf = hinge_coeffs(fl['E_mean'])
    Cld = al['Cl_da']; r = dict(split=nm, y_break_mm=round(1e3 * (yb if yb else SEMI), 1))
    r['flap_span_mm'] = round(1e3 * fl['span'], 1); r['ail_span_mm'] = round(1e3 * (SEMI - yb), 1) if yb else round(1e3 * (SEMI - Y_ROOT), 1)
    r['flap_area_cm2_side'] = round(1e4 * fl['area'], 1); r['ail_area_cm2_side'] = round(1e4 * al['area'], 1)
    r['Cl_da_per_rad'] = round(Cld, 4)
    # roll power: steady roll rate at 12.5 deg and 25 deg, V=10, 13 (free air)
    for V in (10, 13):
        for dl in (12.5, 25):
            r[f'p_ss_dps_V{V}_d{dl}'] = round(math.degrees(Cld * math.radians(dl) / abs(Clp_wing(None)) * 2 * V / B), 1)
        for dl in (12.5, 25):
            r[f't45_bb_s_V{V}_d{dl}'] = round(t45_bangbang(Cld, V, dl), 3)
    # demands
    for V in (13, 10):
        pk = peak_demand(Cld, V); r[f'R1_popup_peak_deg_V{V}'] = round(pk, 2); r[f'R1_margin_V{V}_x'] = round(25 / pk, 2)
    for V in (10, 13):
        for w in (0.5, 1.0, 2.0):
            d, Clg, K = gust_hold(Cld, V, w); r[f'R2_gust{w}_V{V}_deg'] = round(d, 2); r[f'R2_margin_w{w}_V{V}_x'] = round(25 / d, 2) if d > 0 else 99
    # flap lift
    for d in (15, 30):
        k = fl['dCL_drad'] * (eta_delta(d) / ETA0) * math.radians(d)
        r[f'dCL_free_d{d}'] = round(k, 4); r[f'dCL_GE85_d{d}'] = round(k * kge_julia(HC85), 4)
        dcm = fl['dCm_drad'] * (eta_delta(d) / ETA0) * math.radians(d)
        r[f'dCm_ac_d{d}'] = round(dcm, 4)
        # net pitching moment about CG at 45% MAC (lift at a.c. 25% MAC) and elevator to trim (Cm_de -1.76/rad SIM)
        Kf = kge_julia(HC85); net = Kf * (k * 0.20 + dcm)
        r[f'dCm_cg_GE85_d{d}'] = round(net, 4); r[f'elev_trim_deg_d{d}'] = round(math.degrees(net / 1.76), 2)
    # liftoff speed estimate from CLmax (analytic cross-check): V=sqrt(2W/(rho S (CLmax + psi dCL)))
    W = 1.7758 * 9.81
    for d in (15, 30):
        k = fl['dCL_drad'] * (eta_delta(d) / ETA0) * math.radians(d)
        r[f'VLO_analytic_d{d}'] = round(math.sqrt(2 * W / (RHO * S * (1.2 + 0.8 * k))), 2)
    r['VLO_analytic_d0'] = round(math.sqrt(2 * W / (RHO * S * 1.2)), 2)
    # hinge moments (thin-airfoil Ch, upper bound) and the Dyad assumed Ch (lower): per side [N m]
    Sf_a = al['area']; Sf_f = fl['area']; cf = TE
    def H(Sf, Cha, Chd, q, d_deg, a_deg): return q * Sf * cf * (abs(Cha) * math.radians(a_deg) + abs(Chd) * math.radians(d_deg))
    def H_dy(Sf, q, d_deg, a_deg): return q * Sf * cf * (0.2 * math.radians(a_deg) + 0.55 * math.radians(d_deg))
    if yb:
        Ha_hi = H(Sf_a, ha[0], ha[1], Q(16), 25, 3); Ha_lo = H_dy(Sf_a, Q(16), 25, 3)
        Hf_hi = H(Sf_f, hf[0], hf[1], Q(10), 30, 8); Hf_lo = H_dy(Sf_f, Q(10), 30, 8)
        Hf13 = H(Sf_f, hf[0], hf[1], Q(13), 15, 5)
        r['H_ail_25deg_16ms_hi_Nm'] = round(Ha_hi, 4); r['H_ail_25deg_16ms_lo_Nm'] = round(Ha_lo, 4)
        r['SF_ail_servo_hi'] = round(T_SERVO * AMP_AIL / (2 * Ha_hi), 2); r['SF_ail_servo_lo'] = round(T_SERVO * AMP_AIL / (2 * Ha_lo), 2)
        r['H_flap_30deg_10ms_hi_Nm'] = round(Hf_hi, 4); r['SF_flap_servo_30deg_10ms_hi'] = round(T_SERVO / (2 * Hf_hi), 2); r['SF_flap_servo_30deg_10ms_lo'] = round(T_SERVO / (2 * Hf_lo), 2)
        r['SF_flap_servo_15deg_13ms_hi'] = round(T_SERVO / (2 * Hf13), 2)
        # torsional wind-up at the surface tip (root-driven): steel 2 mm aileron rod, CF 4/3 flap tube
        L_to_ail = yb - 0.1145; La = SEMI - yb
        r['twist_ail_tip_deg_25deg_16ms'] = round(math.degrees(Ha_hi * (L_to_ail + La / 2) / GJ_STEEL2), 2)
        r['twist_flap_tip_deg_30deg_10ms'] = round(math.degrees(Hf_hi * (yb - Y_ROOT) / 2 / GJ_CF43 + 0), 2)
        # mass change vs current (two sides, g): surfaces + carbon tube length
        dy = yb - 0.27375
        r['dmass_g'] = round(2 * (dy * M_FLAP_PER_M - dy * M_AIL_PER_M + dy * M_TUBE_PER_M), 2)
    else:
        # flaperon: one surface/servo per side, full span; worst case 15 deg collective + 25 diff at 13 m/s, and 30+10 at 10 m/s
        both = surface(Y_ROOT, SEMI)
        Hh = H(both['area'], ha[0], ha[1], Q(13), 15 + 25, 5); Hl = H_dy(both['area'], Q(13), 15 + 25, 5)
        Hh2 = H(both['area'], ha[0], ha[1], Q(16), 25, 3)
        r['H_flaperon_15+25_13ms_hi_Nm'] = round(Hh, 4); r['SF_servo_flaperon_15+25_13ms_hi'] = round(T_SERVO / Hh, 2); r['SF_servo_flaperon_15+25_13ms_lo'] = round(T_SERVO / Hl, 2)
        r['SF_servo_flaperon_25_16ms_hi'] = round(T_SERVO / Hh2, 2)
        H30 = H(both['area'], ha[0], ha[1], Q(10), 30 + 10, 8); r['SF_servo_flaperon_30+10_10ms_hi'] = round(T_SERVO / H30, 2)
        r['twist_flaperon_tip_deg_15+25_13ms_steel2mm'] = round(math.degrees(Hh * (0.0365 + (SEMI - Y_ROOT) / 2) / GJ_STEEL2), 2)
        # mass: one surface per side at mean g/m + rod; delete carbon tube + brass sleeves(0.9 g) + flap horns (1.4 g)
        mean_gpm = (5.9 + 8.9) / (0.12412 + 0.2452)
        cur_surf = 2 * (5.9 + 8.9); new_surf = 2 * (SEMI - Y_ROOT) * mean_gpm
        r['dmass_g'] = round(new_surf - cur_surf - 2 * 0.1590 * M_TUBE_PER_M - 0.9 - 1.4, 2)
        r['Cl_da_eff_with_30deg_flap'] = round(Cld * eta_delta(30 + 12.5) / ETA0, 4)
    rows.append(r)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open('../outputs/split_metrics.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r['split'], {k: v for k, v in r.items() if k in ('Cl_da_per_rad', 'R1_popup_peak_deg_V13', 'R2_gust1.0_V10_deg', 'dCL_free_d30', 'dCL_GE85_d30', 'elev_trim_deg_d30', 'SF_ail_servo_hi', 'SF_flap_servo_30deg_10ms_hi', 'twist_ail_tip_deg_25deg_16ms', 'twist_flap_tip_deg_30deg_10ms', 'dmass_g', 'VLO_analytic_d30', 'SF_servo_flaperon_15+25_13ms_hi', 'twist_flaperon_tip_deg_15+25_13ms_steel2mm')})
