"""Writes placements.csv (assembly frame) for assemble.py.  --parts-dir is hardware_integration/."""
import csv, sys
SEMI = '../exports_semi/step/snoopy_1to40_printed_semi_'
battery = sys.argv[1] if len(sys.argv) > 1 else '1300'
rows = []
def P(inst, part, x=0, y=0, z=0, rx=0, ry=0, rz=0, anchor='origin', group='', color='', mass_g='', density=''):
    rows.append(dict(instance=inst, part=part, x=x, y=y, z=z, rx=rx, ry=ry, rz=rz, anchor=anchor, group=group or inst,
                     color=color, mass_g=mass_g, density=density, explode_x=0, explode_y=0, explode_z=0))
AF, LW, PETG = 'airframe', 0.62, 1.27
# --- printed airframe (v4 hull, regenerated tail at -2.5 deg, wing B 0.8 mm skins, original 0.5 mm control surfaces)
for n in ['H1a_bow', 'H1b_edf_camera', 'H2_battery_avionics_bay', 'H3a_wing_stub', 'H3b_wing_stub', 'H4a_servo_bay', 'H4b_aft',
          'H5a_fin_socket', 'H5b_tailcone', 'LID_battery_hatch', 'LID_servo_hatch']:
    P(n, f'hull_v4_asm/{n}.step', group=AF, color='#d8d8d8', density=LW)
for n in ['W1L_wing_inboard', 'W1R_wing_inboard', 'W2L_wing_outboard', 'W2R_wing_outboard']:
    P(n, f'regen/{n}.step', group=AF, color='#e8e8e0', density=LW)
for n in ['CAL_aileron', 'CAR_aileron', 'CFL_flap', 'CFR_flap', 'FLa_float_nose', 'FLb_float_tail', 'FRa_float_nose', 'FRb_float_tail']:
    P(n, SEMI + n + '.step', group=AF, color='#e8e8e0', density=LW)
for n in ['T0_fin_lower', 'T0_fin_upper', 'CR_rudder', 'T0b_stub_pylon', 'T1L_tailplane_inboard', 'T1R_tailplane_inboard',
          'T2L_tailplane_middle', 'T2R_tailplane_middle', 'T3L_tailplane_outboard', 'T3R_tailplane_outboard',
          'E1L_elevator_inboard', 'E1R_elevator_inboard', 'E2L_elevator_outboard', 'E2R_elevator_outboard']:
    P(n, f'regen/{n}.step', group=AF, color='#e0e0f0', density=LW)
P('T0c_nacelle_cr2805', 'new_parts/T0c_nacelle_cr2805.step', group='nacelle', color='#c0c0e0', density=LW)
for n in ['PETG_battery_cradle_avionics_deck', 'PETG_battery_shoe', 'PETG_horn_aileron_L', 'PETG_horn_aileron_R',
          'PETG_horn_flap_L', 'PETG_horn_flap_R', 'PETG_wing_key_L', 'PETG_wing_key_R']:
    P(n, SEMI + n + '.step', group=AF, color='#ff9a3c', density=PETG)
P('BALLAST_POD_nose', 'new_parts/BALLAST_POD_nose.step', group='ballast', color='#ff9a3c', density=PETG)
P('BALLAST_POD_cap', 'new_parts/BALLAST_POD_cap.step', group='ballast', color='#ff9a3c', density=PETG)
for k in range(4):
    P(f'TAILKIT_shim_{k+1}', 'new_parts/TAILKIT_shim_washer_0p5.step', z=0.5 * k, group=AF, color='#ff9a3c', density=PETG)
# --- hardware
M = 'vendor_step/modeled/'
for s, y in (('L', 19), ('R', -19)):
    P(f'EDF_{s}', M + 'aeo_powerx_30mm_edf.step', 141, y, 75, group=f'edf{s}', color='#3070ff', mass_g=25.8)
if battery == '1300':
    P('BATT_3S1300', M + 'cnhl_black_3s1300_100c.step', 324, 0, 25.6, group='batt', color='#30a030', mass_g=125)
else:
    P('BATT_3S1000_ministar', M + 'cnhl_ministar_3s1000_100c.step', 324, 0, 25.6, group='batt', color='#30a030', mass_g=98)
P('ESC_4in1', M + 'speedybee_bls35a_mini_v2_esc.step', 283, 0, 25.0, group='stack', color='#202020', mass_g=7.2)
P('ESC_cap', M + 'esc_470uF_35V_cap.step', 283, 0, 25.0, group='stack', color='#404080', mass_g=2.0)
P('FC_F405_wing_mini', M + 'speedybee_f405_wing_mini.step', 283, 0, 34.5, group='stack', color='#103010', mass_g=19)
P('RX_RP1', M + 'radiomaster_rp1_v2_rx.step', 290, -24.5, 24.0, rz=180, anchor='6.5:0:0', group='rx', color='#802020', mass_g=2.2)
P('GPS_M10Q', 'vendor_step/raw/M10Q-5883.step', 420, 0, 118.0 - 4.35, group='gps', color='#a06000', mass_g=9)
P('CAM_thumb_pro', M + 'runcam_thumb_pro_4k.step', 205, 0, 126.2, group='cam', color='#202020', mass_g=16.5)
P('UBEC_5A', M + 'hobbywing_ubec_5a.step', 370, 42.5, 45, rx=90, group='ubec', color='#2050a0', mass_g=21)
for nm, xs in (('SERVO_aileron', 718), ('SERVO_flap', 746)):
    P(nm, M + 'emax_es08ma2_servo.step', xs, 0, 46.5, rz=90, group=nm, color='#1a1a1a', mass_g=12.9)
    P(nm + '_horn', M + 'emax_servo_horn_2arm12.step', xs, 0, 46.5, rz=90, group=nm, color='#f0f0f0', mass_g=0.6)
P('SERVO_rudder', M + 'emax_es08ma2_servo.step', 994.6, -5.8, 145, rx=-90, group='srud', color='#1a1a1a', mass_g=12.9)
P('SERVO_rudder_horn', M + 'emax_servo_horn_1arm15.step', 994.6, -5.8, 145, rx=-90, group='srud', color='#f0f0f0', mass_g=0.5)
P('SERVO_elevator', M + 'emax_es08ma2_servo.step', 1109.35, 5.8, 240, rx=90, group='sele', color='#1a1a1a', mass_g=12.9)
P('SERVO_elevator_horn', M + 'emax_servo_horn_1arm15.step', 1109.35, 5.8, 240, rx=90, group='sele', color='#f0f0f0', mass_g=0.5)
# pushrods: 1.2 mm wire, straight up from the torque-horn Z-bend holes (x = a0x+13 = 729.1, z ~5.5) to servo-arm height (z 70)
for nm, y in (('PUSHROD_aileron_L', 10.1), ('PUSHROD_aileron_R', -10.1), ('PUSHROD_flap_L', 24.1), ('PUSHROD_flap_R', -24.1)):
    P(nm, 'box:1.2x1.2x64.5', 729.1, y, 5.5 + 32.25, group='rod_' + nm[-1] + nm[9:12], color='#b0b0b0', mass_g=0.6)
# contra drive: flange aft face on the firewall front face (x 975), ears rotated 45 deg
P('CONTRA_CR2805', M + 'himax_cr2805_contra.step', 973.7, 0, 311.25, rx=45, group='contra', color='#3070ff', mass_g=62.8)
P('PROP_rear_6x4EP', M + 'apc_6x4E_disc.step', 973.7 - 19.4, 0, 311.25, group='contra', color='#ffe060', mass_g=5.1)
P('PROP_front_6x4E', M + 'apc_6x4E_disc.step', 973.7 - 31.4, 0, 311.25, group='contra', color='#ffe060', mass_g=5.1)
out = sys.argv[2] if len(sys.argv) > 2 else 'placements.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows ->', out)
