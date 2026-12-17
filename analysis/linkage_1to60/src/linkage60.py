"""Project Snoopy Rev A hybrid (1:60) - in-hull servo linkage check: throws, differential, slop, friction, servo torque margins.
Chain (wings, each side): hull servo horn r_s -> lateral 1.2 mm steel rod through a grease-packed brass stuffing tube (z 44)
-> 90 deg bellcrank (6/6 mm) in the root tower -> vertical 1.2 mm rod -> torque-rod horn r_h (inside the wing root)
-> flap: 3/2 carbon tube on the hinge line;  aileron: 1.5 mm steel rod running inside the flap tube.
ONE aileron servo drives both ailerons equal-and-opposite (both rods on the same horn arm);
ONE flap servo drives both flaps together (rods on opposite arms of a double horn).  Grades: A = estimate."""
import os, json, math
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RHO_A, RHO_W = 1.225, 1000.0
KGCM = 0.0980665                      # N m per kg cm
SERVO = {'ES08MA II': dict(T=1.6 * KGCM, backlash_deg=0.5, grade='catalog 1.6 kg cm @4.8 V (verify); backlash A'),
         'ES9051': dict(T=0.8 * KGCM, backlash_deg=0.8, grade='catalog 0.8 kg cm @4.8 V (verify); backlash A')}
# surfaces (from the CAD; 1:60): span, mean chord of the moving part (mm)
SURF = {'aileron': dict(span=117.2, cf=23.0, n=2, servo='ES08MA II', r_s=6.0, r_h=6.0, ri=8.0, ro=4.0, defl=20.0, V=17.0, water_frac=0.6),
        'flap':    dict(span=70.3, cf=23.0, n=2, servo='ES08MA II', r_s=6.0, r_h=5.0, ri=6.0, ro=6.0, defl=35.0, V=12.0, water_frac=1.0),
        'elevator': dict(span=206.8, cf=0.3 * (115.6 + 33.25) / 2, n=2, servo='ES9051', r_s=6.0, r_h=8.0, defl=15.0, V=17.0, water_frac=0.0),
        'rudder':  dict(span=99.0, cf=0.3 * (130 + 160) / 2, n=1, servo='ES9051', r_s=6.0, r_h=8.0, defl=25.0, V=17.0, water_frac=0.0)}
CH_D, CH_A, ALPHA = 0.60, 0.30, 6.0   # hinge-moment slopes per rad (plain, unbalanced, thin; A) and wing alpha (deg)
V_WATER = 2.5                          # m/s: worst case surface still in the water during the run (pre-hump); A
F_SEAL = 0.30                          # N per rod through a grease-packed 3/2 brass stuffing tube (A: 0.1-0.5; an O-ring is 1-2 N)
T_BUSH = 0.0015                        # N m per root bushing, grease-packed printed bore (A)
MU = 0.2                               # rod-in-foam / steel-in-carbon friction coefficient (A)
CLEAR = 0.05                           # radial clearance per pin joint (Z-bend / clevis in a drilled 1.3 mm hole on 1.2 wire), mm (A)

def hinge_moment(S, cf, q, defl_deg, alpha_deg=ALPHA):
    return (CH_D * math.radians(defl_deg) + CH_A * math.radians(alpha_deg)) * q * S * cf / 1000.0   # N m (S mm2 -> m2 via 1e-6, cf mm -> m 1e-3)

out = dict(assumptions=dict(Ch_delta=CH_D, Ch_alpha=CH_A, alpha_deg=ALPHA, V_water=V_WATER, F_seal_N=F_SEAL, T_bushing_Nm=T_BUSH,
                            mu=MU, joint_radial_clearance_mm=CLEAR), surfaces={})
for nm, s in SURF.items():
    S = s['span'] * s['cf']                                   # mm2 per surface
    q_air = 0.5 * RHO_A * s['V'] ** 2; q_w = 0.5 * RHO_W * V_WATER ** 2
    H_air = hinge_moment(S * 1e-6 * 1e6, s['cf'], q_air, s['defl']) * 1e-6       # N m
    H_w = hinge_moment(S * 1e-6 * 1e6 * s['water_frac'], s['cf'], q_w, min(s['defl'], 15.0), 0.0) * 1e-6
    ratio = s['r_s'] / s.get('ri', 1.0) * s.get('ro', 1.0) / s['r_h']   # surface deg per servo deg, small angles (servo horn -> bellcrank in/out -> surface horn)
    # friction torques referred to the surface hinge
    if nm in ('aileron', 'flap'):
        f_seal_T = F_SEAL * s['r_h'] / 1000.0                 # rod-seal force acts through the horn radius
        f_bush = T_BUSH
        f_rod = MU * (q_air * S * 1e-6 * 1.0) * 0.00075 if nm == 'aileron' else MU * (q_air * S * 1e-6) * 0.0015
        f_bell = 0.0005                                       # bellcrank pivot (Ø1.5 pin) referred (A)
    else:
        f_seal_T = 0.0; f_bush = 0.0005; f_rod = 0.0; f_bell = 0.0
        f_ptfe = 0.15 * s['r_h'] / 1000.0                     # pushrod in PTFE guide tube up the fin, 0.15 N (A)
        f_seal_T = f_ptfe
    Hf = f_seal_T + f_bush + f_rod + f_bell
    def servo_T(H):                                            # torque at the servo for n surfaces on one servo
        return s['n'] * (H + Hf) * ratio if nm != 'rudder' else (H + Hf) * ratio
    T_air, T_w = servo_T(H_air), servo_T(H_w)
    Ts = SERVO[s['servo']]['T']
    # slop at the surface: joints (servo horn, bellcrank in, bellcrank out, bellcrank pivot x2 effect, torque horn)
    if nm in ('aileron', 'flap'):
        joints_rad = CLEAR * ratio / s['r_s'] + CLEAR * (s['ro'] / s['r_h']) / s['ri'] + 2 * CLEAR / s['r_h'] + CLEAR / s['r_h']
    else:
        joints_rad = CLEAR / s['r_s'] * ratio + CLEAR / s['r_h'] + 0.5 * CLEAR / s['r_h']
    gear = SERVO[s['servo']]['backlash_deg'] * ratio
    # torsional wind-up under the air hinge moment
    if nm == 'aileron':
        J = math.pi * 1.5 ** 4 / 32 * 1e-12; L = 0.20; G_ = 79e9
    elif nm == 'flap':
        J = math.pi * (3 ** 4 - 2 ** 4) / 32 * 1e-12; L = 0.07; G_ = 4e9
    else:
        J = None
    twist = math.degrees(H_air * L / (G_ * J)) if J else 0.0
    slop = math.degrees(joints_rad) + gear
    throw = dict(servo_deg_for_full=s['defl'] / ratio)
    out['surfaces'][nm] = dict(servo=s['servo'], n_on_servo=s['n'], area_mm2_each=S, r_servo_horn_mm=s['r_s'], r_surface_horn_mm=s['r_h'], ratio=ratio,
                               full_deflection_deg=s['defl'], servo_travel_deg=s['defl'] / ratio, V_air=s['V'], H_air_Nm_each=H_air, H_water_Nm_each=H_w,
                               friction_Nm_each=Hf, T_servo_air_Nm=T_air, T_servo_water_Nm=T_w, T_servo_avail_Nm=Ts,
                               margin_air=Ts / T_air, margin_water=Ts / T_w if T_w > 0 else None,
                               slop_pm_deg=slop, slop_with_ball_links_pm_deg=0.3 * math.degrees(joints_rad) + gear, slop_joints_pm_deg=math.degrees(joints_rad), slop_gear_pm_deg=gear, windup_deg_at_full_air_load=twist)
# differential: 25 deg skewed bellcrank (input 8 mm, output 4 mm) + 15 deg offset torque-rod horn (6 mm); servo horn 6 mm.
# Port/stbd bellcranks are mirror images: on each side rod OUTBOARD = aileron UP = long stroke. The shared servo arm pushes one rod
# outboard while the other goes inboard, so one aileron gets its long (up) stroke while the other gets its short (down) stroke.
def chain(theta, rs=6.0, ri=8.0, ro=4.0, b1=25.0, rh=6.0, b2=15.0):
    b1, b2 = math.radians(b1), math.radians(b2); u = rs * math.sin(math.radians(theta))
    phi = math.asin(max(-1, min(1, u / ri + math.sin(b1)))) - b1
    v = ro * (math.sin(phi - b1) + math.sin(b1))
    return math.degrees(math.asin(max(-1, min(1, v / rh + math.sin(b2)))) - b2)
diff = []
for (b1, b2) in ((0, 0), (15, 0), (15, 15), (25, 0), (25, 15), (30, 15)):
    up, dn = chain(30, b1=b1, b2=b2), -chain(-30, b1=b1, b2=b2)
    diff.append(dict(beta_bellcrank_deg=b1, beta_horn_deg=b2, beta_deg=b1 + b2, up_deg=up, down_deg=dn, ratio_up_down=up / dn))
sweep = [dict(servo_deg=t, surface_deg=chain(t)) for t in range(-35, 36, 5)]
out['aileron_differential'] = dict(servo_travel_deg=30, table=diff, curve_25_15=sweep,
    recommend='bellcrank skew 25 deg + horn offset 15 deg -> about +20 / -12 deg (1.66:1) at +/-30 deg servo; trim end-points on the TX')
flap_curve = [dict(servo_deg=t, surface_deg=chain(t, rs=6, ri=6, ro=6, b1=0, rh=5, b2=0)) for t in range(0, 31, 5)]
out['flap_curve'] = flap_curve
# rod buckling (Euler, pinned) for the longest wing rods (vertical 40 mm) and the elevator rod (unsupported 20 mm between PTFE guides)
EI = 200e3 * math.pi * 1.2 ** 4 / 64          # N mm2
out['rod_buckling_N'] = dict(vertical_40mm=math.pi ** 2 * EI / 40 ** 2, lateral_36mm=math.pi ** 2 * EI / 36 ** 2, elevator_free_20mm=math.pi ** 2 * EI / 20 ** 2)
json.dump(out, open(os.path.join(ROOT, 'results', 'linkage_revA_hybrid.json'), 'w'), indent=1)
P = lambda x: round(float(x), 4)
print(json.dumps(out, indent=1, default=P))
# plot
fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
names = list(SURF)
ax[0].bar(np.arange(4) - 0.2, [out['surfaces'][n]['T_servo_air_Nm'] / KGCM for n in names], 0.4, label='needed: air (full defl.)')
ax[0].bar(np.arange(4) + 0.2, [out['surfaces'][n]['T_servo_water_Nm'] / KGCM for n in names], 0.4, label=f'needed: in water at {V_WATER} m/s')
ax[0].plot(np.arange(4), [out['surfaces'][n]['T_servo_avail_Nm'] / KGCM for n in names], 'k_', ms=30, mew=3, label='servo rated torque')
ax[0].set_xticks(range(4)); ax[0].set_xticklabels([f'{n}\n({SURF[n]["servo"]}, x{SURF[n]["n"]})' for n in names], fontsize=8)
ax[0].set_ylabel('torque at the servo [kg cm]  (1 kg cm = 0.098 N m)'); ax[0].legend(fontsize=8); ax[0].set_title('Servo torque: need vs rated'); ax[0].grid(alpha=.3, axis='y')
ax[1].bar(names, [out['surfaces'][n]['slop_joints_pm_deg'] for n in names], label='pin joints')
ax[1].bar(names, [out['surfaces'][n]['slop_gear_pm_deg'] for n in names], bottom=[out['surfaces'][n]['slop_joints_pm_deg'] for n in names], label='servo gear backlash')
ax[1].bar(names, [out['surfaces'][n]['windup_deg_at_full_air_load'] for n in names], bottom=[out['surfaces'][n]['slop_pm_deg'] for n in names], label='rod wind-up at full load')
ax[1].set_ylabel('± deg at the surface'); ax[1].set_title('Free play estimate (0.05 mm radial per joint)'); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3, axis='y')
ax[2].plot([d['servo_deg'] for d in sweep], [d['surface_deg'] for d in sweep], 'o-', label='aileron (25° bellcrank skew + 15° horn offset)')
ax[2].plot([t for t in range(-35, 36, 5)], [chain(t, b1=0, b2=0) for t in range(-35, 36, 5)], '--', color='grey', label='no offset (1:1)')
ax[2].plot([d['servo_deg'] for d in flap_curve], [d['surface_deg'] for d in flap_curve], 's-', label='flap (6/6/5 mm)')
ax[2].axhline(0, color='k', lw=.5); ax[2].set_xlabel('servo rotation [deg]'); ax[2].set_ylabel('deflection [deg]'); ax[2].set_title('Mechanical differential from offset horns'); ax[2].legend(); ax[2].grid(alpha=.3)
fig.suptitle('Project Snoopy Rev A hybrid - in-hull servo linkages'); fig.tight_layout()
fig.savefig(os.path.join(ROOT, 'plots', 'snoopy_1to60_revA_hybrid_linkage.png'), dpi=130)
