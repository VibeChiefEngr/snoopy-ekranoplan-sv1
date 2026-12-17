"""Side view of the rev 2.1 CAD with CG, neutral point (centre of pitch X_theta), centre of height X_h and the allowable CG band."""
import os, json, glob, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
HERE = os.path.dirname(os.path.abspath(__file__)); ST = f'{HERE}/../../cad/cad_out_rev2/stl'
R = json.load(open(f'{HERE}/results_rev2/stability_rev2.json')); MAC, XLE = 327.2, 673.4
xm = lambda f: XLE + f * MAC
def silhouette(names, color, alpha=1.0, z=1):
    polys = []
    for n in names:
        p = f'{ST}/{n}.stl'
        if os.path.exists(p):
            m = trimesh.load(p); polys += list(m.vertices[m.faces][:, :, [0, 2]])
    ax.add_collection(PolyCollection(polys, facecolor=color, edgecolor=color, linewidths=0.2, alpha=alpha, zorder=z))
fig, ax = plt.subplots(figsize=(18, 6.5))
silhouette([f'hull_seg{i}' for i in range(1, 9)] + ['hatch1', 'hatch2', 'belly_pan1', 'belly_pan2', 'glazing_L', 'glazing_R'], '#c9ced6', 1, 1)
silhouette(['fin_structure', 'fin_film', 'tailplane_structure', 'tailplane_film', 'tail_nacelle', 'nacelle_pylon', 'cots_prop_front', 'cots_prop_rear', 'cots_spinner'], '#aab4c8', 1, 2)
silhouette(['wing_center_structure', 'wing_panel_L_structure', 'wing_center_film'], '#e0c060', .9, 3)
silhouette(['float_L_front', 'float_L_rear', 'wand_pod', 'wand_rod', 'wand_skid'], '#80a8d0', 1, 3)
silhouette(['batt_cradle'], '#2a9d6f', 1, 4); silhouette(['cots_lipo_bag'], '#d98a1c', 1, 5); silhouette(['cots_battery'], '#222', 1, 6)
silhouette(['bay_elec', 'lid_elec', 'cots_fc_esc_stack', 'cots_esc_on_plate'], '#4a7fd0', 1, 4); silhouette(['cots_edf_L', 'cots_edf_R', 'cots_contra_motor'], '#555', 1, 4)
# allowable band + centres
ax.axvspan(R['allow_fwd_mm'], R['allow_aft_mm'], color='#2ca02c', alpha=.13, zorder=0)
ax.text((R['allow_fwd_mm'] + R['allow_aft_mm']) / 2, 395, f"allowable CG {R['allow_fwd_mac']:.2f}-{R['allow_aft_mac']:.2f} MAC", ha='center', color='#2ca02c', fontsize=9)
xcg = R['cg']['x_mm']; ax.axvline(xcg, color='m', lw=2, zorder=7); ax.plot([xcg], [114], 'o', color='m', ms=10, mec='k', zorder=8)
ax.text(xcg - 8, 440, f"CG {xcg:.0f} mm = {R['cg']['mac']:.2f} MAC\n(all-up {R['mass_g']:.0f} g)", color='m', ha='right', fontsize=9, weight='bold')
xnp = xm(R['X_theta_min']); ax.axvline(xnp, color='r', lw=2, ls='--', zorder=7)
ax.text(xnp + 6, 440, f"neutral point (centre of pitch X_θ, worst case)\n{xnp:.0f} mm = {R['X_theta_min']:.2f} MAC (hull reserve limit {R['allow_aft_mac']:.2f})", color='r', fontsize=9)
lo, hi = R['X_h_op_range']; ax.axvspan(xm(lo), xm(hi), color='b', alpha=.10, zorder=0); ax.text(xm(lo) - 150, -80, f'centre of height X_h\n{lo:.2f}-{hi:.2f} MAC (h 0.1-0.2)', color='b', fontsize=8)
ax.plot([XLE, XLE + MAC], [-40, -40], 'k-', lw=4); ax.text(XLE - 90, -56, 'wing MAC', fontsize=8)
ax.axvline(R['cg_neutral_elev_mac'] * MAC + XLE, color='gray', ls=':', lw=1.2); ax.text(R['cg_neutral_elev_mac'] * MAC + XLE + 4, 300, 'CG for neutral elevator\n(tail at -2 deg, with thrust-line moment)', fontsize=7, color='gray')
ax.set_xlim(-20, 1960); ax.set_ylim(-95, 470); ax.set_aspect('equal'); ax.set_xlabel('X aft from bow (mm)'); ax.set_ylabel('Z (mm)'); ax.grid(alpha=.2)
ax.set_title('Orlyonok 1:30 rev 2.1: side view, CG vs neutral point (VLM, ground effect). Battery bag (orange) in the cradle forward of the wing')
plt.tight_layout(); plt.savefig(f'{HERE}/plots_rev2/side_view_cg_np.png', dpi=140); print('ok')
