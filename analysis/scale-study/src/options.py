"""Project Snoopy scale study - tail propulsor options (contra vs single vs twin side-by-side, t322u) and bus-voltage
trade (2S/3S/4S/6S, t321u) for the recommended (1:60) and runner-up (1:55) scales. Run after study.py."""
import os, csv, json, math, numpy as np
from catalog import *
from physics import *
import study
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
REC, RUN = 60, 55
sweep = {int(r['scale']): r for r in csv.DictReader(open(os.path.join(OUT, 'scale_sweep.csv')))}
HC2805 = dict(Kv=1430, R=0.245, I0=0.6, Imax=11.0)          # (V) Himax HC2805-1430 manual
CR2816 = dict(Kv=1100, R=0.048, I0=0.6, Imax=20.0)          # (B)
def mot(base, prop, D): d = dict(base); d.update(prop=prop, D_in=D); return d
# config: kind, motor dict, mass g (A: 27 g/motor + APC prop 6-10 g + mount/pylon), y offset rule
CONFIGS = {
  'contra CR2805 + 6x4E/EP (pick)': ('contra', mot(HC2805, '6x4E', 6.0), 73.0),
  'contra CR2805 + 7x5E/EP (Himax combo)': ('contra', mot(HC2805, '7x5E', 7.0), 77.0),
  'single HC2805-1430 + 7x5E': ('single', mot(HC2805, '7x5E', 7.0), 27 + 8 + 6.0),
  'single HC2805-1430 + 8x6E': ('single', mot(HC2805, '8x6E', 8.0), 27 + 10 + 6.0),
  'twin HC2805-1430 + 6x4E (side by side)': ('twin', mot(HC2805, '6x4E', 6.0), 2 * (27 + 6) + 14.0),
  'twin HC2805-1430 + 7x5E (side by side)': ('twin', mot(HC2805, '7x5E', 7.0), 2 * (27 + 8) + 14.0),
}
def capped_single(m, Vb, V, Rw):
    d = DMAX; s = rotor_ss(m, d, Vb, V, Rw)
    if s['I'] <= m['Imax']: return s
    lo, hi = 0.05, DMAX
    for _ in range(40):
        d = 0.5 * (lo + hi); s = rotor_ss(m, d, Vb, V, Rw)
        if s['I'] > m['Imax']: hi = d
        else: lo = d
    return rotor_ss(m, lo, Vb, V, Rw)
def state(kind, m, Vb, V, Rw, duty=None):
    if kind == 'contra': return contra_full(m, Vb, V, Rw) if duty is None else contra_ss(m, duty, Vb, V, Rw)
    s = capped_single(m, Vb, V, Rw) if duty is None else rotor_ss(m, duty, Vb, V, Rw)
    if kind == 'single': return dict(T=s['T'], Pb=s['Pb'], I=s['I'])
    return dict(T=2 * s['T'], Pb=2 * s['Pb'], I=2 * s['I'])
def for_thrust(kind, m, T, Vb, V, Rw):
    lo, hi = 0.02, DMAX
    for _ in range(45):
        d = 0.5 * (lo + hi)
        if state(kind, m, Vb, V, Rw, d)['T'] < T: lo = d
        else: hi = d
    s = state(kind, m, Vb, V, Rw, hi); s['ok'] = s['T'] >= T * 0.99; return s

rows = []
for sc in (REC, RUN):
    g = study.geom(sc); f = g['f']; r = sweep[sc]; Vb = 3 * 3.575; Vcr = float(r['V_cruise']); D_cr = float(r['D_cruise'])
    W = float(r['W_N']); Rw = float(r['Rw_tail']); Vlo = float(r['VLO'])
    T_ref = 0.35 * W     # (A) common comparison point: static thrust = 35 % of weight (tail-only hump needs 20 % W)
    # geometry for clearance / yaw (1:30 CAD values scaled)
    fin_half_t = 0.5 * 0.10 * 320 * f          # fin top chord 320 mm, NACA0010
    tail_half_span = 438 * f; x_fin_ac = 1290 * f; x_cg = 834 * f; arm_v = (x_fin_ac - x_cg) / 1000
    S_fin = 0.0574 * f**2; a_v = 1.98; tau = 0.5; dmax = math.radians(25)
    for name, (kind, m, mass) in CONFIGS.items():
        R_mm = m['D_in'] * 25.4 / 2
        s0 = state(kind, m, Vb, 0.0, Rw); sT = for_thrust(kind, m, T_ref, Vb, 0.0, Rw)
        scr = for_thrust(kind, m, D_cr, 3 * 3.75, Vcr, Rw); full_cr = state(kind, m, 3 * 3.75, Vcr, Rw)
        y = (R_mm + fin_half_t + 8.0) if kind == 'twin' else 0.0       # prop hub offset from the fin plane
        clear = dict(contra=f"on fin-top nacelle (A-90 layout); disc {2*R_mm:.0f} mm vs scale {g['prop_scale_mm']:.0f} mm; "
                            f"axial gap rear prop -> stab LE {157*f:.0f} mm",
                     single=f"on fin-top nacelle; disc {2*R_mm:.0f} mm; same nacelle, one prop",
                     twin=f"hubs at y = +/-{y:.0f} mm on stab-LE pods; tip-to-fin gap 8 mm; outer tip at {y+R_mm:.0f} mm "
                          f"vs stab half-span {tail_half_span:.0f} mm")[kind]
        if kind == 'twin':
            one = capped_single(m, Vb, 0.0, Rw); N_out = one['T'] * y / 1000
            def rud(V): return 0.5 * RHO * V**2 * S_fin * a_v * tau * dmax * arm_v
            Vmc = math.sqrt(N_out / (0.5 * RHO * S_fin * a_v * tau * dmax * arm_v))
            yaw = (f"one-motor-out yaw {N_out*1000:.0f} N-mm static; rudder max {rud(Vlo)*1000:.0f} N-mm at liftoff "
                   f"{Vlo:.1f} m/s, {rud(Vcr)*1000:.0f} at cruise; rudder balances full asym. thrust only above ~{Vmc:.1f} m/s "
                   f"-> FC must cut the good motor below that (auto). Differential thrust gives +/-{N_out*1000:.0f} N-mm of yaw "
                   f"at zero speed (water taxi)")
        else: yaw = 'no asymmetric-thrust case (on centreline)'
        fid = dict(contra='matches A-90 (NK-12MK, contra AV-60 on fin top)', single='minor: one prop instead of a contra pair',
                   twin='major visible deviation: two props on the stab instead of one contra unit on the fin')[kind]
        rows.append(dict(scale=sc, config=name, kind=kind, mass_g=mass, T_static_N=s0['T'], I_static_A=s0['Pb'] / Vb,
                         P_static_W=s0['Pb'], T_ref_N=T_ref, I_at_Tref_A=(sT['Pb'] / Vb if sT['ok'] else float('nan')),
                         P_at_Tref_W=(sT['Pb'] if sT['ok'] else float('nan')),
                         cruise_I_A=(scr['Pb'] / (3 * 3.75) if scr['ok'] else float('nan')), cruise_P_W=(scr['Pb'] if scr['ok'] else float('nan')),
                         T_cruise_avail_N=full_cr['T'], disc_area_cm2=(2 if kind == 'twin' else 1) * math.pi * R_mm**2 / 100,
                         prop_vs_scale=2 * R_mm / g['prop_scale_mm'], clearance=clear, yaw=yaw, fidelity=fid))
with open(os.path.join(OUT, 'tail_options.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader()
    for x in rows: w.writerow({k: (f'{v:.3g}' if isinstance(v, float) else v) for k, v in x.items()})

# ------------------------------------------------------------------ bus trade at the recommended scale
r = sweep[REC]; P_pk = float(r['PAR50_Ppk']); P_full = float(r['FULL_Ppk']); P_cr = float(r['P_cruise_W'])
def conn(I): return 'XT30 ok (est. rule: <= 25 A peak)' if I <= 25 else 'XT60' if I <= 55 else 'XT90'   # (A) rule of thumb, check Amass ratings
bus = []
notes = {2: 'QX-Motor 30 mm QF1611-14000Kv is 2S-only (215 g, 19.3 A each @7.4 V - ideal-condition data); CR2805 on 2S needs 9x4.7/8x6 props (Himax: uncommon, not sold as combo) = 2.4x scale prop',
         3: 'PICK: CR2805-1430 combo is 3S; AEO 30 mm 8000Kv and XFly 40 mm both rated 3S; CNHL 3S packs fit the sled',
         4: 'XFly 40 mm is 3-4S, but CR2805 is 2-3S only -> needs a different tail motor (not in catalog); 4S packs ~35-37 mm thick',
         6: 'no 30-40 mm EDF or 28-size contra in the catalog rated 6S; 6S packs too long/thick for a 50 mm sled; not practical at 1:60'}
for n in (2, 3, 4, 6):
    Vb = n * 3.575
    bus.append(dict(cells=n, V_loaded=Vb, V_full=n * 4.2, I_takeoff_PAR50_A=P_pk / Vb, I_takeoff_full_A=P_full / Vb,
                    I_cruise_A=P_cr / (n * 3.75), connector=conn(P_full / Vb), wire_awg=study.awg_for(P_full / Vb), hardware=notes[n]))
with open(os.path.join(OUT, 'bus_trade_1to60.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(bus[0].keys())); w.writeheader()
    for x in bus: w.writerow({k: (f'{v:.3g}' if isinstance(v, float) else v) for k, v in x.items()})
for x in rows: print(x['scale'], x['config'][:40].ljust(40), 'm %.0f T0 %.2f N I %.1f A P %.0f W | @Tref %.2f N: %.1f A | cruise %.2f A | disc %.0f cm2 | %s' %
                     (x['mass_g'], x['T_static_N'], x['I_static_A'], x['P_static_W'], x['T_ref_N'], x['I_at_Tref_A'], x['cruise_I_A'], x['disc_area_cm2'], x['yaw'][:120]))
for b in bus: print(b)
