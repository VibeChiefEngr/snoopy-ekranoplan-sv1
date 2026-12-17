"""Tail volumes, neutral-point estimate, CG band, float/tip roll clearance and speed table (m/s + mph).
Run once per wing variant: SNOOPY_WING=scale|semi.  Method (A, hand estimate; a VLM/Dyad check is queued as 'heavy work'):
  a_w, a_t: Helmbold (tail with its 45 deg sweep), downwash at a high T-tail 0.40 free air (0.69 x ~0.6), 0.25 in ground effect,
  tail efficiency 0.9.  x_np = x_ac + V_H (a_t/a_w)(1 - deps) eta MAC.
  CG band: 42-52 % of the (new) MAC, the validated h3 band (Irodov height-stability), kept in %MAC because the airfoil,
  the wing height/MAC and the tail volume are kept; the free-air static margin is reported as a cross-check."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import geom40 as G
MPH = 2.23694
def helm(A, sweep=0.0): return 2 * math.pi * A / (2 + math.sqrt(A * A * (1 + math.tan(math.radians(sweep)) ** 2) + 4))
def main():
    S = G.S_REF; b = G.SPAN; mac = G.MAC; xac = G.X_MAC_LE + 0.25 * mac; A = b * b / S
    T = G.TAIL; St = T['b'] * (T['cr'] + T['ct']) / 2; At = T['b'] ** 2 / St
    mt = (2 / 3) * (T['cr'] + T['ct'] - T['cr'] * T['ct'] / (T['cr'] + T['ct'])); ymt = (T['b'] / 6) * (T['cr'] + 2 * T['ct']) / (T['cr'] + T['ct'])
    xact = T['x_le'] + math.tan(math.radians(T['sweep'])) * ymt + 0.25 * mt; lt = xact - xac; VH = St * lt / (S * mac)
    F = G.FIN; Sv = F['h'] * (F['c_root'] + F['c_top']) / 2; xv = 0.5 * (F['x_le_root'] + F['x_le_top']) + 0.25 * 0.5 * (F['c_root'] + F['c_top']); VV = Sv * (xv - xac) / (S * b)
    aw, at = helm(A), helm(At, T['sweep'])
    np_free = xac + VH * (at / aw) * (1 - 0.40) * 0.9 * mac; np_ge = xac + VH * (at / aw) * (1 - 0.25) * 0.9 * mac
    band = (G.X_MAC_LE + 0.42 * mac, G.X_MAC_LE + 0.52 * mac)
    # float / tip roll clearance (keel datum: wing bottom z = 0, keel -16.1, float bottom FLT zb)
    zf = G.FLT['zb']; semi = G.SEMI + G.FLT['w'] * 0.5
    clr = {}
    for hm in (0.15, 0.30, 0.50):
        hw = hm * mac; c = hw + zf               # float bottom above the water with the wing bottom hw above it
        clr[f'h_wing_{hm:.2f}MAC'] = dict(h_wing_mm=hw, float_clear_mm=c, bank_deg_to_touch=math.degrees(math.atan2(max(c, 0), semi)))
    out = dict(wing=G.WING, span=b, S_dm2=S / 1e4, AR=A, CR=G.CR, CT=G.CT, taper=G.CT / G.CR, MAC=mac, X_MAC_LE=G.X_MAC_LE, x_ac=xac,
               tail_b=T['b'], tail_cr=T['cr'], tail_ct=T['ct'], St_dm2=St / 1e4, tail_AR=At, lt=lt, V_H=VH, Sv_dm2=Sv / 1e4, V_V=VV,
               a_w=aw, a_t=at, x_np_free=np_free, np_free_pct=(np_free - G.X_MAC_LE) / mac, x_np_ge=np_ge, np_ge_pct=(np_ge - G.X_MAC_LE) / mac,
               cg_band_mm=band, cg_46_mm=G.X_MAC_LE + 0.46 * mac, SM_free_at_46=(np_free - (G.X_MAC_LE + 0.46 * mac)) / mac,
               float_zb=zf, float_zt=G.FLT['zt'], roll_clearance=clr, flap_y=G.FLAP_Y, ail_y=G.AIL_Y, te_chord=G.TE_CHORD)
    json.dump(out, open(os.path.join(ROOT, 'reports', f'{G.TAG}_stability.json'), 'w'), indent=1, default=float)
    for k, v in out.items(): print(k, v)
if __name__ == '__main__':
    main()
