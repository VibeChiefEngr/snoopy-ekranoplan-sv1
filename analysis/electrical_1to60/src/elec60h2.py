"""Project Snoopy Rev A HYBRID (1:60) - electrical sizing [copy of elec60.py: XT90 + 12 AWG main lead, 3.5 mm bullets on the EDF,
5 A UBEC, 2 x ES08MA II wing servos in the hull + 3 x ES9051, battery in M3, ESC/FC + PAB/BEC in M2]: one-line diagram, branch current budget vs ratings, wire/connector drop,
physical fit of the electrical parts against the CAD hull.  Currents from the scale study (824 g) re-scaled to the CAD mass."""
import os, sys, json, csv, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
CAD = os.path.join(ROOT, '..', '..', 'cad', 'snoopy_1to60'); sys.path.insert(0, os.path.join(CAD, 'src')); import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid_h2'
SS = next(r for r in csv.DictReader(open(os.path.join(ROOT, '..', 'scale-study', 'results', 'scale_sweep.csv'))) if r['scale'] == '60')
MC = json.load(open(os.path.join(CAD, 'reports', f'{G.TAG}_mass_cg.json'))); m = MC['configs']['crawl']['mass_g']; k = m / float(SS['mass_g'])
VB = float(SS['bus_V_loaded'])
# ---------------- branch currents (A) ----------------
I_av = 0.35 + 0.15 + 0.05 + 0.1           # FC+GPS+RX+CANnode @ bus, ~0.65 A (A)
I_cam = 0.7 * 5 / VB / 0.9                 # Thumb Pro max 700 mA @ 5 V (V) via BEC
I_srv_typ, I_srv_stall = 2 * 0.20 + 3 * 0.12, 2 * 0.75 + 3 * 0.35   # 2 x ES08MA II + 3 x ES9051 typical / stall (A: stall not published)
tail_full = float(SS['tail_I_static'])     # both contra motors, full throttle (static)
edf_full = 28.0                            # XFly 40 mm 12-blade on 3S, full (A, vendor 15 A @ 12.5 V quoted for partial; Rev A note 24-28 A)
modes = {
  'takeoff, fan 50 % (baseline)': dict(tail=tail_full, edf=float(SS['PAR50_Ipk']) - tail_full - I_av, dur_s=float(SS['PAR50_t'])),
  'takeoff, fans full': dict(tail=tail_full, edf=edf_full, dur_s=float(SS['FULL_t'])),
  'takeoff, tail only': dict(tail=tail_full, edf=0.0, dur_s=float(SS['TAIL_t'])),
  'cruise 17 m/s (mass-scaled ^1.5)': dict(tail=float(SS['I_cruise']) * k ** 1.5, edf=0.0, dur_s=None),
}
for v in modes.values():
    v['bus_total'] = v['tail'] + v['edf'] + I_av + (I_srv_typ * 5 / VB / 0.9) + I_cam
# ---------------- ratings / wire (V = verified earlier in Rev A electrical pass; A = estimate) ----------------
OHM = {12: 5.21e-3, 14: 8.28e-3, 16: 13.2e-3, 18: 20.9e-3, 20: 33.3e-3, 22: 52.9e-3}      # ohm/m copper
MM2 = {12: 3.31, 14: 2.08, 16: 1.31, 18: 0.82, 20: 0.52, 22: 0.33}
br = []
def branch(name, I_peak, I_base, awg, L_m, conn, conn_A, part, part_A, n_cond=2, note=''):
    drop = I_peak * OHM[awg] * L_m * (2 if n_cond == 2 else math.sqrt(3) * 1)   # loop (DC) or line-line (3-phase, approx.)
    br.append(dict(branch=name, I_peak_A=I_peak, I_baseline_A=I_base, AWG=awg, mm2=MM2[awg], length_m=L_m, drop_V=drop, drop_pct=drop / VB * 100,
                   connector=conn, conn_rating_A=conn_A, conn_margin=conn_A / I_peak, part=part, part_rating_A=part_A, part_margin=part_A / I_peak,
                   flag=('MARGINAL' if conn_A / I_peak < 1.0 or part_A / I_peak < 1.2 or drop / VB > 0.03 else 'ok'), note=note))
M = modes
branch('battery (M3 quick-swap) -> PAB -> 4IN1 (M2) main bus', M['takeoff, fans full']['bus_total'], M['takeoff, fan 50 % (baseline)']['bus_total'], 12, 0.18,
       'XT90 (Amass) blind-mate', 45.0, 'ARK PAB current sense', 60.0, note='XT90: 45 A continuous (10 AWG, dT<85 C) / 90 A short-term, 0.30 mOhm per mated pair (Amass; verify). Full-fan burst ~1.3 s. Insertion/extraction 3.5-6.5 kgf (34-64 N, Amass XT90E datasheet class; verify)')
branch('4IN1 ch1 (M2) -> bow EDF (3-phase)', edf_full, M['takeoff, fan 50 % (baseline)']['edf'], 16, 0.15, '3.5 mm gold bullets x3', 50.0, 'ARK 4IN1 channel (50 A)', 50.0, n_cond=3,
       note='ESC now in M2 right behind the fan: 0.15 m leads; 3.5 mm bullets ~50-70 A class (verify)')
branch('4IN1 ch2/ch3 -> contra motor (each, 3-phase)', tail_full / 2, tail_full / 2, 20, 0.52, 'MR30 (Amass) x2', 20.0, 'ARK 4IN1 channel (50 A)', 50.0, n_cond=3)
branch('UBEC 5 V -> 5 servos + camera', I_srv_stall + 0.7, I_srv_typ + 0.7, 20, 0.40, 'JST-GH / servo plug', 2.0 * 3, '5 V 5 A UBEC', 5.0, note='all 5 servos stalled + camera < 5 A')
branch('FC 5 V rail -> GPS, RX, CAN', 0.4, 0.3, 26 if False else 22, 0.30, 'JST-GH', 2.0, 'ARK FPV 5 V out (0.5 A)', 0.5)
branch('WALK: bus -> DJI O4 Air Unit Pro (direct 3S)', 1.2, 0.8, 22, 0.35, 'JST-GH 3-in-1', 2.0, 'O4 input 7.4-26.4 V (V)', 3.0, note='~10 W est. (A)')
branch('WALK: 5 V -> Meshtastic RAK19003', 0.15, 0.1, 22, 0.25, 'JST 2.54 header', 1.0, 'UBEC spare', 1.0)
# ---------------- physical fit (CAD hull, inner width at the item height) ----------------
def inner_w(x, z):
    b, zk, zd, hc, r = G.hull_params(x); return 2 * (b - G.T - G.RAIL['h'])     # between rail tips (worst case)
fit = []
def fitrow(item, dims, x, zc, note=''):
    w_av = inner_w(x, zc); fit.append(dict(item=item, dims_mm=dims, x=x, z=zc, clear_width_mm=w_av, side_clearance_mm=(w_av - dims[1]) / 2, ok=w_av - dims[1] >= 2.0, note=note))
fitrow('quick-swap shoe + CNHL 3S 1000 (62x36x28)', (62, 36, 28), 412, G.Z_RAIL[0] + 18, 'cradle on the M3 lower rails under the battery hatch H3; clear opening 43.6 mm vs 36 mm shoe')
fitrow('ARK 4IN1 + ARK FPV stack (43x41x16)', (43, 41, 16), 226, G.Z_RAIL[0] + 12, 'M2 under H2: lid vent notches + drip baffle; EDF intake air passes nearby')
fitrow('ARK PAB (est. 36x25x10)', (36, 25, 10), 270, G.Z_RAIL[0] + 6)
fitrow('5 V 5 A UBEC (est. 45x25x10)', (45, 25, 10), 284, G.Z_RAIL[0] + 6)
fitrow('DJI O4 TX module (33.5x33.5x13) WALK', (33.5, 33.5, 13), 526, G.Z_RAIL[1] + 8, 'M4 aft-sled pocket; heat: needs airflow - add M4 vent or fly with lid-vent ducting (open item for walk)')
fitrow('RAK19003+RAK4631 (35x30x9) WALK', (35, 30, 9), 561, G.Z_RAIL[1] + 6)
IR_PACK = 0.030; CAP_AH = 1.0; I_base = M['takeoff, fan 50 % (baseline)']['bus_total']; I_full = M['takeoff, fans full']['bus_total']
pack = dict(name='CNHL MiniStar 3S 1000 mAh 100C (listing; verify)', mass_g=98.0, dims_mm=(62, 29, 28), C_listed_cont=100, C_listed_burst=200,
            I_cont_listed_A=100.0, I_burst_listed_A=200.0, IR_assumed_mohm=IR_PACK * 1000,
            baseline=dict(I_A=I_base, C=I_base / CAP_AH, margin_vs_listed_cont=100.0 / I_base, sag_V=I_base * IR_PACK, V_loaded=12.2 - I_base * IR_PACK),
            full=dict(I_A=I_full, C=I_full / CAP_AH, margin_vs_listed_cont=100.0 / I_full, margin_vs_listed_burst=200.0 / I_full, sag_V=I_full * IR_PACK, V_loaded=12.2 - I_full * IR_PACK, duration_s=float(SS['FULL_t'])),
            derated_realistic_cont_C=40, derated_margin_baseline=40.0 / (I_base / CAP_AH), derated_margin_full=40.0 / (I_full / CAP_AH),
            connector=dict(name='Amass XT90 (blind-mate, vertical)', cont_A=45.0, short_A=90.0, mohm_pair=0.30, margin_cont_vs_full=45.0 / I_full, margin_cont_vs_baseline=45.0 / I_base,
                           insertion_N=(34, 64), cycles=100, alt_XT60_A=35.0, alt_XT60_margin_full=35.0 / I_full),
            endurance_note='see stability_revA_hybrid_h2.json')
for k_ in ('baseline', 'full'): print('pack', k_, {a: round(b, 2) for a, b in pack[k_].items()})
out = dict(mass_g=m, bus_V_loaded=VB, pack=pack, modes=modes, branches=br, fit=fit,
           notes=['Currents from the 1:60 scale study, re-scaled to the CAD mass where mass-dependent (cruise).',
                  'Takeoff currents are thrust-limited, not mass-limited (static thrust); the heavier model takes longer to unstick.'])
json.dump(out, open(os.path.join(ROOT, 'results', 'electrical_revA_hybrid_h2.json'), 'w'), indent=1, default=float)
for k_, v in modes.items(): print(f'{k_:36s} tail {v["tail"]:5.1f} A  edf {v["edf"]:5.1f} A  bus {v["bus_total"]:5.1f} A  ({v["bus_total"] * VB:5.0f} W)')
for b in br: print(f"{b['branch']:46s} Ipk {b['I_peak_A']:5.1f} A  {b['AWG']} AWG {b['length_m']} m drop {b['drop_V']:.2f} V ({b['drop_pct']:.1f} %)  {b['connector']} x{b['conn_margin']:.2f}  part x{b['part_margin']:.2f}  {b['flag']}")
for f_ in fit: print(f"{f_['item']:42s} clear {f_['clear_width_mm']:.1f} mm side {f_['side_clearance_mm']:.1f} mm ok={f_['ok']}")
# ---------------- one-line diagram ----------------
fig, ax = plt.subplots(figsize=(15, 8.5)); ax.set_xlim(0, 15); ax.set_ylim(0, 9); ax.axis('off')
def bxx(x, y, t, c='#dde8f6', w=2.4, h=0.9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.05', fc=c, ec='k')); ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=8)
def ln(x0, y0, x1, y1, t='', c='k', lw=2.0, ls='-'):
    ax.plot([x0, x1], [y0, y1], color=c, lw=lw, ls=ls); ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, t, fontsize=7, ha='center', color=c)
bxx(0.3, 4.0, 'CNHL MiniStar 3S 1000 100C\n(M3 quick-swap shoe)\nXT90 blind-mate', '#f6e0c8')
bxx(3.4, 4.0, 'ARK PAB power module\nV/I sense, 5 V aux\n(M2 rear sled)')
bxx(6.6, 4.0, 'ARK 4IN1 ESC 4x50 A\n(M2 front sled)', '#f8d6d6')
bxx(10.2, 6.6, 'XFly 40 mm EDF\n(M1, single bow fan)', '#e9f2d8'); bxx(10.2, 5.2, 'Himax CR2805 contra - front\n(T0 nacelle)', '#e9f2d8'); bxx(10.2, 3.8, 'Himax CR2805 contra - rear', '#e9f2d8')
bxx(6.6, 1.6, 'ARK FPV FC (ArduPilot)\nSD log, GPS time', '#efe3f7'); bxx(3.4, 1.6, '5 V 5 A UBEC (M2)', '#fff6c8')
bxx(0.3, 1.6, '5 V: 2x ES08MA II wing servos (M3 shelf)\n+ outlet ES9051 + RunCam', '#fff6c8', w=2.8); bxx(10.2, 1.6, 'ARK CANnode (M4)\nrudder + elevator servos', '#efe3f7')
bxx(10.2, 0.2, 'ARK SAM GPS MINI | ELRS RP1\n(JST-GH)', '#efe3f7', w=3.0)
bxx(3.4, 7.3, 'WALK: DJI O4 Air Unit Pro\n(3S direct, ~1 A)', '#eeeeee'); bxx(6.6, 7.3, 'WALK: Meshtastic RAK4631\n(5 V, FC UART)', '#eeeeee')
ln(2.7, 4.45, 3.4, 4.45, 'XT90  12 AWG', 'r', 3); ln(5.8, 4.45, 6.6, 4.45, '14 AWG pads', 'r', 3)
ln(9.0, 4.7, 10.2, 7.05, '3.5 mm bullets  16 AWG x3'); ln(9.0, 4.5, 10.2, 5.65, 'MR30  20 AWG x3'); ln(9.0, 4.3, 10.2, 4.25, 'MR30  20 AWG x3')
ln(4.6, 4.0, 4.6, 2.5, 'bus', 'r', 1.5); ln(3.4, 2.05, 2.7, 2.05, '22 AWG servo leads'); ln(5.8, 2.05, 6.6, 2.05, 'JST-GH (power/sense)')
ln(7.8, 4.0, 7.8, 2.5, 'DShot x3'); ln(9.0, 2.05, 10.2, 2.05, 'DroneCAN JST-GH'); ln(9.0, 1.8, 10.2, 0.65, 'UART/I2C JST-GH')
ln(4.6, 4.9, 4.6, 7.3, '22 AWG (walk)', '#777', 1.2, '--'); ln(7.8, 2.5, 7.8, 7.3, '', '#777', 1.0, ':'); ax.text(7.9, 6.2, 'UART (walk)', fontsize=7, color='#777')
tb = '\n'.join(f"{k_}: bus {v['bus_total']:.1f} A ({v['bus_total'] * VB:.0f} W)" for k_, v in modes.items())
ax.text(0.3, 8.6, 'Project Snoopy Rev A hybrid (1:60) - electrical one-line (3S bus)', fontsize=13, weight='bold'); ax.text(10.0, 8.7, tb, fontsize=8, va='top', family='monospace')
fig.savefig(os.path.join(ROOT, 'plots', 'snoopy_1to60_revA_hybrid_h2_one_line.png'), dpi=120, bbox_inches='tight'); print('one-line written')
