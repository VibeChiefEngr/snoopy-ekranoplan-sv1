"""Rev 2 layout: A-90 likeness traced from the Wikimedia Commons 3-view (File:A-90 Orlyonok.svg, Kaboldy, CC BY-SA 3.0).
Frame: X aft from bow tip, Y port(+), Z up; wing flat bottom Z=0.  All mm.
Trace scale: fuselage 2.50 mm/drawing-unit (length 58.1 m / 30), spans 2.547 mm/unit (31.5 m / 30)."""
import os, sys, math, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from common import *          # noqa  (planform: CR, CT, SEMI, chord_at, xle_at, make_rib ...)

U = 2.50                      # mm per drawing unit (fuselage x / z)
X_NOSE_U, Z_WB_U = 1013.6, 222.0
def ux(u): return (X_NOSE_U - u) * U          # drawing x-unit -> model X
def uz(v): return (Z_WB_U - v) * U            # drawing y-unit (side view) -> model Z

# ---------------- wing ----------------
X_WLE = 608.0                                 # wing root LE (drawing 243.6 u aft of the bow)
TE_CHORD = 46.0                               # constant-chord TE surfaces (drawing 17.9 u)
PANEL_Y = list(np.linspace(150.0, SEMI, 9))
FLAP_Y = (150.0, PANEL_Y[3]); AIL_Y = (PANEL_Y[3], SEMI)
SLEEVE_END_Y = 300.0

# ---------------- hull stations: X, half-width b, keel z, deck z, chine height above keel, top corner r -------------
HULL_ST = [
    (0,     10, 80,  108, 10, 8),
    (9,     20, 76,  112, 14, 12),
    (34,    29, 71,  116, 18, 16),
    (71,    38, 62,  121, 26, 22),
    (109,   48, 45,  132, 40, 28),
    (159,   57, 24,  150, 56, 33),
    (209,   59.5, 9,  163, 62, 35),
    (284,   59.5, -5, 168, 60, 35),
    (409,   59.5, -11, 170, 52, 35),
    (534,   59.5, -14, 166, 46, 35),
    (700,   59.5, -20, 164, 42, 35),
    (784,   59.5, -21.5, 164, 40, 35),
    (1159,  59.5, -21.5, 164, 40, 35),
]
X_STEP = 1159.0                               # planing step (keel jump 20 mm), drawing x 550 u
HULL_ST_AFT = [
    (1159,  59.0, -1.5, 164, 34, 35),
    (1284,  56.0, 10,  164, 30, 34),
    (1359,  49.0, 18,  164, 26, 32),
    (1434,  42.0, 35,  164, 20, 29),
    (1484,  36.0, 55,  163, 16, 25),
    (1534,  29.0, 90,  160, 10, 20),
]
HULL_LEN = 1534.0
SEG_X = [0.0, 160.0, 380.0, 600.0, 814.0, 1000.0, X_STEP, 1350.0, HULL_LEN]
N_SEG = len(SEG_X) - 1
WALL = 1.2
BED = (220, 220, 250)

def hull_params(x, aft=None):
    """b, zk, zd, hc, r at station x. aft=True forces the post-step table at x==X_STEP."""
    if aft is None:
        aft = x > X_STEP
    T = HULL_ST_AFT if aft else HULL_ST
    xs = [s[0] for s in T]
    return tuple(float(np.interp(x, xs, [s[i] for s in T])) for i in range(1, 6))

def sec_yz(x, inset=0.0, aft=None, n=(7, 9, 10, 6)):
    """closed (y,z) polygon of the chined hull section, CCW from the keel; fixed point count."""
    b, zk, zd, hc, r = hull_params(x, aft)
    th = math.atan2(hc, b)                    # deadrise angle
    t = inset
    zk_i = zk + t / math.cos(th)
    bi = b - t
    zc_i = zk_i + bi * math.tan(th)           # inner chine z
    zd_i = zd - t
    ri = max(min(r - t, bi * 0.9, (zd_i - zc_i) * 0.9), 1.0)
    n1, n2, n3, n4 = n
    half = []
    for k in range(n1):                       # keel -> chine
        f = k / n1; half.append((f * bi, zk_i + f * (zc_i - zk_i)))
    for k in range(n2):                       # chine -> corner start
        f = k / n2; half.append((bi, zc_i + f * (zd_i - ri - zc_i)))
    for k in range(n3):                       # corner arc
        a = (math.pi / 2) * k / n3
        half.append((bi - ri + ri * math.cos(a), zd_i - ri + ri * math.sin(a)))
    for k in range(n4):                       # deck -> centre
        f = k / n4; half.append(((bi - ri) * (1 - f), zd_i))
    # port half CCW: starts at keel going +y ... ends near centre top; then mirror back
    port = half
    stbd = [(-y, z) for (y, z) in half[1:]][::-1]
    return port + [(0.0, zd_i)] + stbd

# ---------------- fin / tail (traced) ----------------
# likeness pass 2 (overlay check): the drawn tailplane sits edge-on at z ~357-395 mm (v 64-79 u), so the fin top /
# tailplane root moves up from 319 to 362 mm; the fin LE keeps its traced slope (root ux(541) @164 -> ux(474) @319).
_Z_TOP = 362.0
_X_LE_TOP = ux(541.0) + (ux(474.0) - ux(541.0)) * (_Z_TOP - 164.0) / (319.0 - 164.0)
FIN = dict(x_le_root=ux(541.0), z_root=164.0, c_root=260.0,
           x_le_top=_X_LE_TOP, z_top=_Z_TOP, c_top=320.0, kind='naca0010', x_hinge=0.70)
FIN['h'] = FIN['z_top'] - FIN['z_root']
TAIL = dict(b=876.0, cr=241.0, ct=66.5, sweep=45.0, x_le=ux(434.5), z=_Z_TOP, kind='naca0010', x_hinge=0.70,
            dihedral_deg=0.0)     # drawing front view + Filippone/Selig: ~0 deg; parameter kept for the twin
CONDUIT = dict(od=12.0, id=10.0, fin_root_xc=0.45, fin_top_x=1490.0)

# ---------------- contra-rotating cruise nacelle (fin top) ----------------
NAC = dict(axis_z=uz(56.0), r=27.5, x0=1300.0, x1=1517.0, cone=28.0,
           motor_len=65.0, motor_d=27.8, bolt_circle=43.0, bolt_d=3.5,
           prop_d=8 * IN, prop_x=(1266.0, 1291.0))
PYLON = dict(z0=FIN['z_top'], le0=FIN['x_le_top'], c0=190.0, z1=NAC['axis_z'] - 10, le1=1410.0, c1=100.0, t=0.16)

# ---------------- bow EDF-assist engines (internal) ----------------
EDF = dict(od=54.0, len=75.0, x_fan=175.0, y=29.0, z=95.0, fan_r=25.6,
           intake_x=(45.0, 140.0), intake_y=22.0, intake_w=30.0,
           noz_x=352.0, noz_y=59.0, noz_z=92.0, noz_r=23.0, noz_len=40.0, noz_defl_deg=20.0,
           bulkhead_x=205.0)

# ---------------- sealed electronics bay: two O-ring tubs ----------------
SEAL = dict(cord=2.0, groove_depth=1.5, groove_w=2.7, land=10.5, groove_off=3.0, screw_off=7.0, pitch_max=28.0,
            wall=1.6, floor=1.6, lid_t=2.0, flange_t=3.5, boss_t=6.0, z_floor=56.0, z_top=120.0, half_w_open=35.0,
            insert_hole=4.0, insert_len=4.6, relief_len=6.1, corner_r=6.0)   # rev 2.1 hw: relief_len = insert hole carried through the 6 mm boss so an M3x8 lid screw (2 mm lid + 6 mm) clears the boss
TUBS = {'bay_elec': dict(x0=822.0, x1=982.0)}        # rev 2.1: the battery tub is gone (sealed LiPo bag in a cradle instead)
# rev 2.1 battery: 4S 3300 mAh pack heat-sealed in a PE heat-seal bag (McMaster 4895T2, 6x8 in PE, double-bagged), in a printed cradle forward of the wing
TAIL_INC_DEG = -4.0   # rev 2.1: tailplane set at -4 deg (LE down) to the wing chord about its root quarter chord -> elevator neutral at the design CG (VLM trim, h/MAC 0.15)
BATT = dict(x=520.0, L=138.0, W=43.0, H=33.0, z_floor=12.0, bag_t=1.5, rib_t=3.0, mass_g=369.0)
EAR_Z = 100.0                                 # tub hold-down ears (outside the sealed volume)
HATCH_Z = 140.0

def write_shared(path):
    """A-90-faithful control-surface spans + geometry used by CAD and the twin."""
    def mean_chord(y0, y1): return 0.5 * (chord_at(y0) + chord_at(y1))
    fl_c = mean_chord(*FLAP_Y); ai_c = mean_chord(AIL_Y[0], AIL_Y[1])
    tail_semi = TAIL['b'] / 2; el_span = tail_semi - 8.0
    el_c = TAIL['cr'] + (TAIL['ct'] - TAIL['cr']) * (8.0 + el_span / 2) / tail_semi
    fin_c = 0.5 * (FIN['c_root'] + FIN['c_top'])
    hx0 = FIN['x_le_root'] + FIN['x_hinge'] * FIN['c_root']; hx1 = FIN['x_le_top'] + FIN['x_hinge'] * FIN['c_top']
    hinge_len = math.hypot(hx1 - hx0, FIN['h'])
    lam = TAIL['ct'] / TAIL['cr']
    mac_t = 2 / 3 * TAIL['cr'] * (1 + lam + lam ** 2) / (1 + lam); ymac_t = TAIL['b'] / 6 * (1 + 2 * lam) / (1 + lam)
    xq_t = TAIL['x_le'] + math.tan(math.radians(TAIL['sweep'])) * ymac_t + 0.25 * mac_t
    xq_w = X_WLE + D['xle_mac'] + 0.25 * D['mac']
    S_t = TAIL['b'] * (TAIL['cr'] + TAIL['ct']) / 2
    cs = dict(
        elevator=dict(qty=2, span_m=el_span / 1000, host_chord_m=el_c / 1000, cf_m=round((1 - TAIL['x_hinge']) * el_c / 1000, 4),
                      E=round(1 - TAIL['x_hinge'], 3), note='T-tail elevator halves, 30 % chord (drawing), split by the fin; 45 deg LE sweep'),
        rudder=dict(qty=1, span_m=FIN['h'] / 1000, hinge_length_m=round(hinge_len / 1000, 4), host_chord_m=fin_c / 1000,
                    cf_m=round((1 - FIN['x_hinge']) * fin_c / 1000, 4), E=round(1 - FIN['x_hinge'], 3),
                    note='span_m = vertical height deck->tailplane (198 mm after the likeness-pass fin-top raise to z 362; was 155); hinge swept ~54 deg so hinge length is longer; fin chord grows upward (260 -> 320 mm)'),
        flap=dict(qty=2, span_m=round((FLAP_Y[1] - FLAP_Y[0]) / 1000, 4), y_from_m=FLAP_Y[0] / 1000, y_to_m=round(FLAP_Y[1] / 1000, 4),
                  host_chord_m=round(fl_c / 1000, 4), cf_m=TE_CHORD / 1000, E=round(TE_CHORD / fl_c, 3),
                  note='inner 2 of the 5 drawn TE sections per side (drawing: constant 46 mm chord, y 135-510 mm); starts at the 150 mm panel joint'),
        aileron=dict(qty=2, span_m=round((AIL_Y[1] - AIL_Y[0]) / 1000, 4), y_from_m=round(AIL_Y[0] / 1000, 4), y_to_m=AIL_Y[1] / 1000,
                     host_chord_m=round(ai_c / 1000, 4), cf_m=TE_CHORD / 1000, E=round(TE_CHORD / ai_c, 3),
                     note='outer 3 drawn TE sections per side, to the tip float'),
        outlet=dict(qty=2, note='swivelling bow-EDF exhaust outlets, pivot about the lateral (Y) axis at X=%.0f mm; 0 deg = aft, + = jet down under the wing; 0..40 deg' % EDF['noz_x'],
                    pivot_x_m=EDF['noz_x'] / 1000, pivot_y_m=EDF['noz_y'] / 1000, pivot_z_m=EDF['noz_z'] / 1000, dmax_deg=40))
    for k, v in cs.items():
        if 'span_m' in v and 'cf_m' in v:
            v['Sf_m2'] = round(v['span_m'] * v['cf_m'], 5)
    out = dict(
        rev=2, generated_by='cad/src/rev2/params2.py', units='m (unless *_mm or *_deg)',
        source=dict(three_view='https://commons.wikimedia.org/wiki/File:A-90_Orlyonok.svg (Kaboldy, CC BY-SA 3.0)',
                    photos='https://commons.wikimedia.org/wiki/Category:A-90_Orlyonok', scale=30),
        frame='X aft from bow tip, Y port, Z up; Z=0 = flat wing bottom',
        control_surfaces=cs,
        rev1_values=dict(rudder_span_cad=0.21, rudder_span_twin=0.30, flap_span_cad=0.19, flap_span_twin=0.235,
                         aileron_span_cad=0.235, aileron_span_twin=0.20, elevator_span_twin=0.27, te_hinge_xc=0.75),
        wing=dict(span_m=SPAN / 1000, root_chord_m=round(CR / 1000, 4), tip_chord_m=round(CT / 1000, 4), le_sweep_deg=LE_SWEEP,
                  area_m2=round(D['S'], 4), mac_m=round(D['mac'] / 1000, 4), x_le_root_m=X_WLE / 1000, z_bottom_m=0.0,
                  airfoil='Clark Y flat-bottom 14 %', te_surface_chord_m=TE_CHORD / 1000, x_mac_quarter_m=round(xq_w / 1000, 4)),
        tailplane=dict(span_m=TAIL['b'] / 1000, root_chord_m=TAIL['cr'] / 1000, tip_chord_m=TAIL['ct'] / 1000, le_sweep_deg=TAIL['sweep'],
                       area_m2=round(S_t / 1e6, 4), AR=round(TAIL['b'] ** 2 / S_t, 2), mac_m=round(mac_t / 1000, 4),
                       x_le_root_m=round(TAIL['x_le'] / 1000, 4), z_m=TAIL['z'] / 1000, dihedral_deg=TAIL['dihedral_deg'],
                       x_mac_quarter_m=round(xq_t / 1000, 4), tail_arm_m=round((xq_t - xq_w) / 1000, 4),
                       Vh=round(S_t * (xq_t - xq_w) / (D['S_mm2'] * D['mac']), 3), airfoil='NACA 0010', incidence_deg=TAIL_INC_DEG,
                       note='rev 1 / ge-vlm geometry.py used AR 2.5, 30 deg sweep, span 0.58 m, arm 0.867 m, z 0.367 m -> rerun'),
        fin=dict(x_le_root_m=round(FIN['x_le_root'] / 1000, 4), z_root_m=FIN['z_root'] / 1000, c_root_m=FIN['c_root'] / 1000,
                 x_le_top_m=round(FIN['x_le_top'] / 1000, 4), z_top_m=FIN['z_top'] / 1000, c_top_m=FIN['c_top'] / 1000,
                 height_m=FIN['h'] / 1000, area_m2=round(fin_c * FIN['h'] / 1e6, 4), airfoil='NACA 0010'),
        hull=dict(length_m=HULL_LEN / 1000, beam_m=0.119, depth_m=0.1855, keel_z_m=-0.0215, deck_z_m=0.164,
                  chine_height_above_keel_m=0.040, step_x_m=X_STEP / 1000, step_height_m=0.020),
        battery=dict(type='4S 3300 mAh LiPo, heat-sealed in PE bag (McMaster 4895T2, 6x8 in PE, double-bagged) in printed cradle', x_mm=BATT['x'], z_center_mm=BATT['z_floor'] + 3 + BATT['H'] / 2,
                     size_mm=[BATT['L'], BATT['W'], BATT['H']], mass_g=BATT['mass_g'], tub=False),
        floats=dict(length_m=0.385, width_m=0.018, bottom_z_m=-0.029, top_z_m=0.032, x_from_m=0.639, x_to_m=1.024),
        propulsion=dict(
            bow=dict(n=2, type='50 mm EDF inside the forward hull, top intakes, swivelling side outlets',
                     fan_x_m=EDF['x_fan'] / 1000, y_m=EDF['y'] / 1000, z_m=EDF['z'] / 1000,
                     outlet_x_m=EDF['noz_x'] / 1000, outlet_y_m=EDF['noz_y'] / 1000, outlet_z_m=EDF['noz_z'] / 1000),
            cruise=dict(type='coaxial contra-rotating tractor pair on the fin-top nacelle',
                        motor='Himax CR2816-1100 (164 g incl. adapters)', props='APC 8x6E + 8x6EP (pusher-rotation) on 4S, or 9x4.7 + 8x6P - wattmeter-test',
                        axis_z_m=round(NAC['axis_z'] / 1000, 4), prop_x_m=[x / 1000 for x in NAC['prop_x']], prop_d_m=round(NAC['prop_d'] / 1000, 4),
                        esc_channels='ARK 4in1 ch3 (front rotor) + ch4 (rear rotor)')),
    )
    json.dump(out, open(path, 'w'), indent=1)
    return out

if __name__ == '__main__':
    o = write_shared(os.path.join(os.path.dirname(__file__), '../../../shared_params.json'))
    print(json.dumps(o['control_surfaces'], indent=1)); print(o['tailplane']); print(o['wing'])

# ---------------- mechanical ride-height wand (Moth-style) on the port float ----------------
WAND = dict(x=1000.0, y=552.3, z=12.0, L=190.0, rod_d=3.0, r_skid=3.0, pitch_deg=5.5,
            hub_r=8.0, pod=(984.0, 1016.0, -3.0, 27.0),   # rev 2.1 hw: pod 28x30 (was 28x28 -> AS5600 Adafruit 6357 board is 25.4x17.8, needs 24x24 cavity + margin)
            sensor='AS5600 (12 bit) or AS5048A (14 bit)')
def wand_angle(h_te, pitch_deg=0.0, L=None):
    """body-frame wand angle (deg below the body X axis) for a TE clearance h_te (mm)."""
    L = WAND['L'] if L is None else L
    th = math.radians(pitch_deg)
    hp = h_te + WAND['z'] * math.cos(th) + (WAND['x'] - 1003.0) * math.sin(th)   # pivot height above water
    return math.degrees(math.asin((hp - WAND['r_skid']) / L)) - pitch_deg
def wand_height(phi_deg, pitch_deg=0.0, L=None):
    L = WAND['L'] if L is None else L
    th = math.radians(pitch_deg)
    return L * math.sin(math.radians(phi_deg + pitch_deg)) + WAND['r_skid'] - WAND['z'] * math.cos(th) - (WAND['x'] - 1003.0) * math.sin(th)

# ---------------- removable pavement test gear ----------------
GEAR = dict(pitch_deg=5.5, h_te=50.0, x_te=1003.0, main_x=1192.0, main_y=61.0, main_d=50.8, main_w=18.0,
            nose_x=300.0, nose_d=38.1, nose_w=14.0, nose_trail=14.0, skid_x=(960.0, 1000.0), skid_clear=8.0)
def ground_z(x):
    """body-frame Z of the pavement under station x for the test stance."""
    th = math.radians(GEAR['pitch_deg'])
    return -GEAR['h_te'] / math.cos(th) + (x - GEAR['x_te']) * math.tan(th)

# rev 2.1 hw: pitot tube through the nose tip (Matek ASPD-4525 pitot, d4)
PITOT = dict(x_tip=-55.0, z=94.0, d=4.0, hole_d=4.4, hole_len=30.0)
