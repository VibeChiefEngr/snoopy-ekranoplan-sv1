"""Airliner-style (737-like) splits: long inboard flaps + short outboard ailerons, same total TE span (148.5 -> 519.75 mm).
ail/flap span ratio 0.25 (A25) and 0.333 (A33); also the existing S274/S337 for reference.  VLM (GE 85 mm) + strip theory + servo model + 1-DOF roll."""
import json, math, csv, numpy as np
from aircraft import *
import wing, servo_model as SM
from servo_model import Channel, ail_eff, RHO
H = '..'
Y0, YE = 0.1485, 0.51975; TOT = YE - Y0
def yb_for(ratio): return YE - ratio / (1 + ratio) * TOT         # aileron/flap = ratio
SPL = {'S274': 0.27375, 'S337': 0.337, 'A33': yb_for(1 / 3), 'A25': yb_for(0.25)}
if __name__ == '__main__':
    GD = json.load(open(f'{H}/outputs/geom_derivs.json'))
    # --- VLM for the new splits (merge into geom_derivs.json) ---
    import geom_derivs as gdv
    for nm in [n for n in ('A33', 'A25') if n not in GD['splits']]:
        GD['splits'][nm] = {}
        for hc in (0.3, 0.35, None):
            m = Model(hc=hc, y_b=SPL[nm]); R = gdv.raw(m); D, RAW = gdv.combine(R)
            key = 'free' if hc is None else str(hc)
            GD['splits'][nm][key] = {k: D[k] for k in ('Cl_da', 'Cn_da', 'CY_da', 'CL_df', 'Cm_df', 'CD_df', 'CL_dfail', 'Cm_dfail', 'CD_dfail')}
            GD['splits'][nm][key]['RAW_Cl_da'] = RAW['Cl_da']; GD['splits'][nm][key]['RAW_CL_df'] = RAW['CL_df']
        print(nm, {k: round(v, 4) for k, v in GD['splits'][nm]['0.35'].items()}, flush=True)
    json.dump(GD, open(f'{H}/outputs/geom_derivs.json', 'w'), indent=1)
    import shutil; shutil.copy(f'{H}/outputs/geom_derivs.json', f'{H}/model_geom/data/geom_derivs.json')
    # --- metrics ---
    D35 = GD['table']['0.35']['D']; ClP = D35['Cl_p']; SPR = D35['roll_spring']; CLG = D35['gust_Cl_per_mps']
    IXX = 0.0633; B = 1.0395; S = 0.24896; V = 13.0; q = 0.5 * RHO * V * V
    CLc = 1.7758 * 9.81 / (q * S)
    spr13 = SPR * CLc / D35['CL_trim_vlm'] * D35['CL_trim_vlm'] / 0.731      # spring scales with CL (0.731 at 12.5 m/s)
    spr13 = SPR * (12.5 / V) ** 2
    spr270 = GD['table']['1.0']['D']['roll_spring'] * (12.5 / V) ** 2
    def roll_run(Cld, delta_eff_deg, T=4.0, dt=0.0005, full=False, K=None):
        """step aileron command giving delta_eff (deg) through the servo model; return t20, p_peak, bank(t)"""
        c = Channel('aileron'); u = delta_eff_deg / 25.0
        phi = p = 0.0; hist = []
        for i in range(int(T / dt)):
            t = i * dt; th = c.step(u if t > 0.05 else 0.0, dt, q, 6.0); de = ail_eff(th)
            Cl = Cld * math.radians(de) + ClP * p * B / (2 * V) + (spr13 if K is None else K) * phi
            p += q * S * B * Cl / IXX * dt; phi += p * dt; hist.append((t, math.degrees(phi), math.degrees(p), de))
        hh = np.array(hist); idx = np.where(hh[:, 1] >= 20.0)[0]
        return (hh[idx[0], 0] - 0.05 if len(idx) else float('nan')), hh[:, 2].max(), hh
    rows = []; names = list(SPL)
    for nm in names:
        yb = SPL[nm]; s35 = GD['splits'][nm]['0.35']; sf = GD['splits'][nm]['free']
        al = wing.surface(yb, wing.SEMI); fl = wing.surface(wing.Y_ROOT, yb)
        strip_free = al['Cl_da']; strip_ge = wing.surface(yb, wing.SEMI, hc=0.35)['Cl_da']
        Cld = s35['Cl_da']; r = dict(split=nm, y_break_mm=round(1e3 * yb, 1), flap_span_mm=round(1e3 * (yb - Y0), 1), ail_span_mm=round(1e3 * (YE - yb), 1), ail_over_flap=round((YE - yb) / (yb - Y0), 3))
        r['ail_area_cm2_side'] = round(1e4 * wing.TE * (YE - yb), 1); r['flap_area_cm2_side'] = round(1e4 * wing.TE * (yb - Y0), 1)
        r['ail_mean_arm_over_semi'] = round(0.5 * (yb + YE) / YE, 3)
        r['Cl_da_VLM_GE85'] = round(Cld, 4); r['Cl_da_strip_GE85'] = round(strip_ge, 4); r['Cl_da_strip_free'] = round(strip_free, 4)
        for dem in (4.5, 5.8):   # current turns' peak aileron use ~4-5 deg; pop-up peak (13 m/s) ~5.8 deg in the geom model
            t20, pk, h = roll_run(Cld, dem, K=spr270); t20n, pkn, _h = roll_run(Cld, dem, K=0.0)
            r[f't20_s_d{dem}_270mm'] = round(t20, 2); r[f't20_s_d{dem}_nospring'] = round(t20n, 2); r[f'p_peak_dps_d{dem}'] = round(pkn, 1)
            r[f'phi_ss_deg_d{dem}_85mm'] = round(math.degrees(Cld * math.radians(dem) / abs(spr13)), 1)
            r[f'p_ss_dps_d{dem}'] = round(math.degrees(Cld * math.radians(dem) / abs(ClP) * 2 * V / B), 1)
        t20m, pkm, hm = roll_run(Cld, 25.0, K=spr270); r['t20_s_d25_full_270mm'] = round(t20m, 2); r['p_peak_dps_d25_full'] = round(pkm, 1)
        t20m2, _p, _h = roll_run(Cld, 25.0); r['t20_s_d25_full_85mm'] = round(t20m2, 2); r['phi_ss_deg_d25_85mm'] = round(math.degrees(Cld * math.radians(25) / abs(spr13)), 1)
        # aileron needed to reproduce the roll acceleration the current turns get with 4.5 / 5.8 deg of the current aileron
        for dem in (4.5, 5.8):
            need = dem * GD['splits']['S274']['0.35']['Cl_da'] / Cld; r[f'ail_deg_to_match_S274_{dem}'] = round(need, 1); r[f'travel_pct_to_match_{dem}'] = round(100 * need / 25.0, 0)
        # gust-hold R2 at 10 m/s, 1 and 2 m/s (3 deg bank hold)
        for w in (1.0, 2.0):
            Clg = abs(CLG) * w * 12.5 / 10; K = abs(SPR) * (12.5 / 10) ** 2; d = math.degrees(max(Clg - K * math.radians(3), 0) / Cld); r[f'R2_deg_w{w}_V10'] = round(d, 1); r[f'R2_travel_pct_w{w}_V10'] = round(100 * d / 25, 0)
        # flap lift
        e30 = math.radians(30) * (1 - 0.5 * 30 / 45.0); e15 = math.radians(15) * (1 - 0.5 * 15 / 45.0)
        r['dCL_free_d30'] = round(sf['CL_df'] * e30, 3); r['dCL_GE85_d30'] = round(s35['CL_df'] * e30, 3); r['dCL_GE85_d15'] = round(s35['CL_df'] * e15, 3)
        r['dCL_GE85_d30_strip'] = round(fl['dCL_drad'] * (wing.eta_delta(30) / wing.ETA0) * math.radians(30) * (1 + 0.1669 / (0.35 + 0.38) ** 2.2), 3)
        r['VLO_analytic_d30_mps'] = round(math.sqrt(2 * 1.7758 * 9.81 / (1.225 * 0.24896 * (1.2 + 0.8 * r['dCL_free_d30']))), 2)
        r['Cm_CG_GE85_d30'] = round(s35['Cm_df'] * e30, 4)
        # servo torque SF (flap: one servo drives both flaps; aileron: both ailerons) at 13 / 16 m/s, thin-airfoil Ch (upper bound) and Dyad Ch
        for Vq in (13, 16):
            qq = 0.5 * RHO * Vq ** 2
            ca_f, cd_f = wing.hinge_coeffs(wing.TE / np.mean(wing.c(np.linspace(wing.Y_ROOT, yb, 21))))
            Hf = 2 * qq * wing.TE * (yb - Y0) * wing.TE * (abs(ca_f) * math.radians(8) + abs(cd_f) * math.radians(30))
            r[f'SF_flap_30deg_V{Vq}_thin'] = round(SM.SPEC_MIN['stall_Nm'] / Hf, 1)
            ca_a, cd_a = wing.hinge_coeffs(wing.TE / np.mean(wing.c(np.linspace(yb, YE, 21))))
            slope = 0.75
            Ha = 2 * qq * wing.TE * (YE - yb) * wing.TE * (abs(cd_a) * math.radians(25)) * slope           # alpha term cancels across the two sides (table slopes of opposite sign)
            r[f'SF_ail_25deg_V{Vq}_thin'] = round(SM.SPEC_MIN['stall_Nm'] / Ha, 1)
        # torsion: steel 2 mm rod from the aileron servo-side horn to the surface centroid (L ~ centroid station - 0.1145), 25 deg at 16 m/s per side
        GJ = 79e9 * math.pi / 32 * 0.002 ** 4; qq = 0.5 * RHO * 16 ** 2; ca_a, cd_a = wing.hinge_coeffs(wing.TE / np.mean(wing.c(np.linspace(yb, YE, 21))))
        Hside = qq * wing.TE * (YE - yb) * wing.TE * (abs(cd_a) * math.radians(25) + abs(ca_a) * math.radians(3))
        r['twist_ail_tip_deg_25deg_16ms'] = round(math.degrees(Hside * (0.5 * (yb + YE) - 0.1145) / GJ), 2)
        dy = yb - 0.27375; r['dmass_g_vs_S274'] = round(2 * (dy * wing.M_FLAP_PER_M - dy * wing.M_AIL_PER_M + dy * wing.M_TUBE_PER_M), 1)
        rows.append(r)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(f'{H}/outputs/airliner_splits.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)
