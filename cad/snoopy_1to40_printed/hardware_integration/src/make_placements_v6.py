"""placements_v6.csv for assemble.py (parts-dir = hardware_integration/).
usage: make_placements_v6.py [t=0|-30|30] [prop=6x4|7x5] [out]"""
import csv, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linkage_v6 as LK
args = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
T = int(args.get('t', 0)); PROP = args.get('prop', '7x5')     # baseline 7x5E (CR2805 combo stock props); 6x4 = fallback
OUTF = args.get('out', 'placements_v6.csv')
SUB = args.get('sub', '')          # 'servo' -> servo-bay subset only (for the travel sweep)
SEMI = '../exports_semi/step/snoopy_1to40_printed_semi_'
HV6 = '../shop_next/hull_v6_parts/'
V6 = 'v6_parts/'
M6 = json.load(open('v6_parts/v6_parts.json'))
rows = []
def P(inst, part, x=0, y=0, z=0, rx=0, ry=0, rz=0, anchor='origin', group='', color='', mass_g='', density=''):
    rows.append(dict(instance=inst, part=part, x=round(x, 4), y=round(y, 4), z=round(z, 4), rx=rx, ry=ry, rz=rz, anchor=anchor, group=group or inst,
                     color=color, mass_g=mass_g, density=density, explode_x=0, explode_y=0, explode_z=0))
AF, LW, PETG, PLA = 'airframe', 0.62, 1.27, 1.24
if SUB != 'servo':
    P('H1a_bow', 'hull_v4_asm/H1a_bow.step', group=AF, color='#d8d8d8', density=PLA)          # already printed (v4)
    P('H5b_tailcone', 'hull_v4_asm/H5b_tailcone.step', group=AF, color='#d8d8d8', density=PLA)
    for n in ['H1b_edf_camera', 'H2_battery_avionics_bay', 'H3a_wing_stub', 'H3b_wing_stub', 'H4b_aft', 'H5a_fin_socket', 'LID_battery_hatch', 'LID_servo_hatch']:
        P(n, (V6 + 'H3b_wing_stub_tof_v6.step') if n == 'H3b_wing_stub' else HV6 + n + '.step', group=AF, color='#d8d8d8', density=PLA)
P('H4a_servo_bay', HV6 + 'H4a_servo_bay.step', group=AF, color='#d8d8d8', density=PLA)
if SUB != 'servo':
    for n in ['W1L_wing_inboard', 'W1R_wing_inboard', 'W2L_wing_outboard', 'W2R_wing_outboard']:
        P(n, f'regen_v6/{n}.step', group=AF, color='#e8e8e0', density=LW)
    for n in ['CAL_aileron', 'CAR_aileron', 'CFL_flap', 'CFR_flap', 'FLa_float_nose', 'FLb_float_tail', 'FRa_float_nose', 'FRb_float_tail']:
        P(n, SEMI + n + '.step', group=AF, color='#e8e8e0', density=LW)
    for n in ['CR_rudder', 'T1L_tailplane_inboard', 'T1R_tailplane_inboard', 'T2L_tailplane_middle', 'T2R_tailplane_middle',
              'T3L_tailplane_outboard', 'T3R_tailplane_outboard', 'E1L_elevator_inboard', 'E1R_elevator_inboard', 'E2L_elevator_outboard', 'E2R_elevator_outboard']:
        P(n, f'../hardware_integration/regen_v6/{n}.step', group=AF, color='#e0e0f0', density=LW)
    for n in ['T0_fin_lower_v6', 'T0_fin_upper_v6', 'T0b_stub_pylon_v6']:
        P(n, V6 + n + '.step', group=AF, color='#e0e0f0', density=LW)
    for n in ['FAIRING_rudder_servo_v6', 'FAIRING_elevator_servo_v6']:
        P(n, V6 + n + '.step', group='fair_' + n[8:12], color='#e0e0f0', density=LW)
    P('T0c_nacelle_cr2805_v6', V6 + 'T0c_nacelle_cr2805_v6.step', group='nacelle', color='#c0c0e0', density=LW)
    P('PETG_tray_xt60_v6', V6 + 'PETG_tray_xt60_v6.step', group='tray', color='#ff9a3c', density=PETG)
    P('PETG_battery_shoe_v6', V6 + 'PETG_battery_shoe_v6.step', group='shoe', color='#ff9a3c', density=PETG)
    P('PETG_gps_shelf_v6', V6 + 'PETG_gps_shelf_v6.step', group='gpsshelf', color='#ff9a3c', density=PETG)
    P('PETG_camera_cradle_thumb_v6', V6 + 'PETG_camera_cradle_thumb_v6.step', group='camcradle', color='#ff9a3c', density=PETG)
    for n in ['PETG_wing_key_L', 'PETG_wing_key_R']:
        P(n, SEMI + n + '.step', group=AF, color='#ff9a3c', density=PETG)
    P('BALLAST_POD_nose', 'new_parts/BALLAST_POD_nose.step', group='ballast', color='#ff9a3c', density=PETG)
    P('BALLAST_POD_cap', 'new_parts/BALLAST_POD_cap.step', group='ballast', color='#ff9a3c', density=PETG)
    tk = M6['_tailkit_v6']
    for k in range(4):     # washers: new_parts washer sits on z 262..262.5 at the screw -> stack 260..262
        P(f'TAILKIT_shim_{k+1}', 'new_parts/TAILKIT_shim_washer_0p5.step', z=-2.0 + 0.5 * k, group='shims', color='#ff9a3c', density=PETG)
if SUB != 'servo':
    # ---- v6.2 PRIMARY height sensor: expendable waterproof contactless wand on the port float rear (bow saddle/Pi shelf/keel wand of v6.1 are superseded, files kept) ----
    for n in ('PETG_wand_pod_v6', 'PETG_wand_hub_v6', 'PETG_wand_cap_v6', 'PETG_wand_skid_v6'):
        P(n, V6 + n + '.step', group=n, color='#ff9a3c', density=PETG)
    P('WAND_rod', V6 + 'STDIN_wand_rod.step', group='wand_rod', color='#303030', mass_g=1.4)
    P('WAND_pin', V6 + 'STDIN_wand_pin.step', group='wand_pin', color='#c0c0c0', mass_g=0.5)
    P('WAND_as5600', V6 + 'STDIN_as5600_wall.step', group='wand_enc', color='#a02020', mass_g=1.5)
    P('WAND_magnet', V6 + 'STDIN_wand_magnet.step', group='wand_mag', color='#802020', mass_g=0.5)
if SUB != 'servo':       # v6.3 secondary height sensor: VL53L1X/L4CD behind a flush PMMA window in the wing-stub bottom (starboard, x 640 y -40)
    P('PETG_tof_frame_v6', V6 + 'PETG_tof_frame_v6.step', group='tof_frame', color='#ff9a3c', density=PETG)
    P('PETG_tof_hood_v6', V6 + 'PETG_tof_hood_v6.step', group='tof_hood', color='#ff9a3c', density=PETG)
    P('TOF_window', V6 + 'STDIN_tof_window.step', group='tof_win', color='#a0d0ff', mass_g=0.2)
    P('TOF_gasket', V6 + 'STDIN_tof_gasket.step', group='tof_gk', color='#101010', mass_g=0.05)
    P('TOF_module', V6 + 'STDIN_tof_module.step', group='tof_mod', color='#a02020', mass_g=0.5)
for n in ['PETG_horn_aileron_L', 'PETG_horn_aileron_R']:
    P(n, SEMI + n + '.step', group=n, color='#ff9a3c', density=PETG)
for n in ['PETG_horn_flap_L_v6', 'PETG_horn_flap_R_v6']:       # 5 mm thick, 5.1 mm further inboard on the sleeve
    P(n, V6 + n + '.step', group=n, color='#ff9a3c', density=PETG)
M = 'vendor_step/modeled/'
if SUB != 'servo':
    for s, y in (('L', 19), ('R', -19)):
        P(f'EDF_{s}', M + 'aeo_powerx_30mm_edf.step', 141, y, 75, group=f'edf{s}', color='#3070ff', mass_g=25.8)
    P('BATT_3S1300', M + 'cnhl_black_3s1300_v2_130c.step', 324, 0, 25.6, group='batt', color='#30a030', mass_g=113)   # v6.4: CNHL Ver.2.0 130C 78x39x19, 113 g
    P('BEC_5V_D24V50F5', 'box:20.3x8.8x17.8', 365.0, 34.0, 50.0, group='bec', color='#c0c000', mass_g=3.0)           # v6.4: Pololu D24V50F5 servo BEC on a PETG pad against the +y wall (5 mm gap)
    XS = 267.0        # ARK stack centre x (43 x 40.5 ESC, 36.5 x 36 FC on the 30.5 mm pattern, vendor dampers); real vendor STEPs are in vendor_step/raw (885-1593 solids), clash uses exact-bbox envelopes
    P('ARK_ESC_4IN1', 'box:43.0x40.5x7.6', XS, 0, 24.5 + 3.8, group='stack', color='#202020', mass_g=14.5)
    P('ARK_FPV_FC', 'box:36.5x36.0x8.3', XS, 0, 24.5 + 7.6 + 5.0 + 4.15, group='stack_fc', color='#103010', mass_g=7.5)
    P('ARK_PAB_12S', 'box:38.1x22.0x11.3', XS, 0, 24.5 + 7.6 + 5.0 + 8.3 + 4.0 + 5.65, group='pab', color='#2050a0', mass_g=11.5)
    P('RESERVE_pitot_tube', 'box:45.0x3.0x3.0', -22.5, 0, 71.0, group='pitot', color='#c0c0c0', mass_g=0.001)   # reserved nose port (3 mm OD tube, projecting 45 mm ahead of the bow, tubing to the FC/MS4525); optional
    P('RX_RP1', M + 'radiomaster_rp1_v2_rx.step', 300, -36.0, 42.0, ry=-90, group='rx', color='#802020', mass_g=2.2)   # antenna vertical up the -y wall
    P('ARK_SAM_GPS_MINI', 'box:16.0x32.25x8.4', 424, 0, 105.0 + 0.3 + 4.2, group='gps', color='#a06000', mass_g=8.0)
    cam = M6['_camera']
    P('CAM_runcam_thumb', V6 + 'STDIN_runcam_thumb.step', 0.5 * (cam['x0'] + cam['x1']), 0, cam['seat_z'], group='cam', color='#202020', mass_g=9.8)
# side-mounted wing servos + horns at servo angle T, rods solved by linkage_v6
for k, horn in (('aileron', 'horn_2arm_r10'), ('flap', 'horn_1arm_r13')):
    d = LK.SERVOS[k]; p = LK.servo_pos(k)
    P(f'SERVO_{k}', M + 'emax_es08ma2_servo.step', *p, rx=d['rx'], rz=d['rz'], group=f'SERVO_{k}', color='#1a1a1a', mass_g=12.9)
    spx = d['spline_x']
    P(f'SERVO_{k}_horn', V6 + f'link/{horn}.step', spx, p[1], p[2], rx=d['rx'], ry=T, rz=d['rz'], anchor='-5.75:0:0',
      group=f'SERVO_{k}', color='#f0f0f0', mass_g=0.6)
for nm in LK.RODS:
    P(nm, V6 + f'link/{nm}_t{T:+d}.step', group='rod_' + nm[8:], color='#b0b0b0', mass_g=0.6)
if SUB != 'servo':
    FS = M6['_fin_servos']
    for tag in ('rudder', 'elevator'):
        f = FS[tag]; rx = -90 if f['side'] > 0 else 90
        P(f'SERVO_{tag}', M + 'emax_es08ma2_servo.step', f['xc'], f['y_case_bottom'], f['zz'], rx=rx, group='s' + tag[:3], color='#1a1a1a', mass_g=12.9)
        P(f'SERVO_{tag}_horn', M + 'emax_servo_horn_1arm15.step', f['xc'], f['y_case_bottom'], f['zz'], rx=rx, group='s' + tag[:3], color='#f0f0f0', mass_g=0.5)
    P('CONTRA_CR2805', M + 'himax_cr2805_contra.step', 973.7, 0, 311.25, rx=45, group='contra', color='#3070ff', mass_g=62.8)
    if PROP == '7x5':
        P('PROP_rear_7x5E', V6 + 'STDIN_apc_7x5E_disc.step', 973.7 - 19.4, 0, 311.25, group='contra', color='#ffe060', mass_g=7.94)
        P('PROP_front_7x5E', V6 + 'STDIN_apc_7x5E_disc.step', 973.7 - 31.4, 0, 311.25, group='contra', color='#ffe060', mass_g=7.94)
    else:
        P('PROP_rear_6x4EP', M + 'apc_6x4E_disc.step', 973.7 - 19.4, 0, 311.25, group='contra', color='#ffe060', mass_g=5.1)
        P('PROP_front_6x4E', M + 'apc_6x4E_disc.step', 973.7 - 31.4, 0, 311.25, group='contra', color='#ffe060', mass_g=5.1)
with open(OUTF, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows ->', OUTF)
