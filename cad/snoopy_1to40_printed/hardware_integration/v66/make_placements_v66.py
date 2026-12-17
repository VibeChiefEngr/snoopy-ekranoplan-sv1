"""placements_v66[_6x4].csv from the v6.5 ones: swap the changed parts, drop the kinked sleeve, add the straight tubes, sleeves, joiner, C3 and D1."""
import csv, sys
W1 = sys.argv[1] if len(sys.argv) > 1 else ''
REP = {'H3a_wing_stub': 'H3a_wing_stub_v66', 'H3b_wing_stub': 'H3b_wing_stub_v66', 'H5a_fin_socket': 'H5a_fin_socket_v66', 'H4a_servo_bay_v65': 'H4a_servo_bay_v66',
       'W1L_wing_inboard_v65': 'W1L_wing_inboard_v66' + W1, 'W1R_wing_inboard_v65': 'W1R_wing_inboard_v66', 'W2L_wing_outboard': 'W2L_wing_outboard_v66',
       'T0_fin_lower_v6': 'T0_fin_lower_v66', 'T0b_stub_pylon_v65': 'T0b_stub_pylon_v66', 'T0c_nacelle_cr2805_v65': 'T0c_nacelle_cr2805_v66'}
for src, dst in (('placements_v65.csv', 'placements_v66.csv'), ('placements_v65_6x4.csv', 'placements_v66_6x4.csv')):
    R = list(csv.DictReader(open(src))); F = list(R[0].keys()); out = []
    for r in R:
        if r['instance'] == 'CF_sleeve_6x4_v65': continue
        if r['instance'] in REP:
            n = REP[r['instance']]; r = dict(r, instance=n.replace(W1, '') if W1 else n, part=f'v66/{n}.step')
        out.append(r)
    base = dict((k, '') for k in F); base.update(x='0', y='0', z='0', rx='0', ry='0', rz='0', anchor='origin', explode_x='0', explode_y='0', explode_z='0')
    for n, g, col, rho in (('PRINT_spar_joiner_12deg_v66', 'structure', '#e67e22', '1.24'), ('CF_spar_8x6_L_v66', 'structure', '#222222', '1.55'), ('CF_spar_8x6_R_v66', 'structure', '#222222', '1.55'),
                           ('CF_sleeve_6x4_L_v66', 'structure', '#555555', '1.55'), ('CF_sleeve_6x4_R_v66', 'structure', '#555555', '1.55')):
        out.append(dict(base, instance=n, part=f'v66/{n}.step', group=g, color=col, density=rho))
    out.append(dict(base, instance='C3_cap_330uF_v66', part='box:10.0x10.0x13.0', x='238', y='22', z='44', group='avionics', color='#6c3483', mass_g='4.0'))
    out.append(dict(base, instance='D1_schottky_v66', part='box:6.0x4.0x3.0', x='312', y='14', z='70', group='avionics', color='#117a65', mass_g='0.1'))
    w = csv.DictWriter(open(dst, 'w', newline=''), fieldnames=F); w.writeheader(); w.writerows(out); print(dst, len(out))
