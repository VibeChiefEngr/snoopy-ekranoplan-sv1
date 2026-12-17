"""Section view through the sealed electronics bay (X = 900 mm) + groove detail."""
import os, sys, json
import numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'cad_out_rev2')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
import params2 as P
S = P.SEAL
X0 = 900.0
fig, (a, b) = plt.subplots(1, 2, figsize=(20, 10), gridspec_kw=dict(width_ratios=[1.6, 1]))
for m in M['parts']:
    if m['name'].startswith(('wing_panel', 'float', 'cots_prop', 'gear', 'cots_wheel', 'wand')): continue
    t = trimesh.load(os.path.join(OUT, m['stl']))
    if t.bounds[0][0] > X0 or t.bounds[1][0] < X0: continue
    sec = t.section(plane_origin=[X0, 0, 0], plane_normal=[1, 0, 0])
    if sec is None: continue
    for ent in sec.entities:
        pts = sec.vertices[ent.points]
        for ax_ in (a, b):
            ax_.plot(pts[:, 1], pts[:, 2], '-', color=m['color'], lw=1.6 if not m['skin'] else 0.8)
    if not m['skin'] and not m['name'].startswith('cots'):
        c = sec.vertices.mean(axis=0); a.annotate(m['name'], (c[1], c[2]), fontsize=8, alpha=0.7)
# O-ring cord in its groove (compressed), and screws
yo = S['half_w_open'] + S['groove_off']
for sy in (1, -1):
    for ax_ in (a, b):
        ax_.add_patch(plt.Circle((sy * yo, S['z_top'] - S['groove_depth'] + S['cord'] / 2 * 0.75), S['cord'] / 2, color='k'))
        ys = sy * (S['half_w_open'] + S['screw_off'])
        ax_.plot([ys, ys], [S['z_top'] - S['insert_len'], S['z_top'] + S['lid_t'] + 1.8], color='0.3', lw=3)
a.set_aspect('equal'); a.set_title(f'Section X = {X0:.0f} mm through bay_elec (wing CS, hull seg5, tub, lid, ESC plate)'); a.grid(alpha=0.3)
b.set_xlim(yo - 9, yo + 9); b.set_ylim(S['z_top'] - 10, S['z_top'] + 7); b.set_aspect('equal'); b.grid(alpha=0.3)
b.set_title('Groove detail: 2.0 mm Buna-N cord, groove %.1f deep x %.1f wide\n-> %.0f %% compression, %.0f %% fill; M3 x 4 insert at %.1f mm, pitch <= %.0f mm'
            % (S['groove_depth'], S['groove_w'], 100 * (S['cord'] - S['groove_depth']) / S['cord'],
               100 * np.pi * (S['cord'] / 2) ** 2 / (S['groove_depth'] * S['groove_w']), S['screw_off'], S['pitch_max']))
for ax_ in (a, b): ax_.set_xlabel('Y (mm, port +)'); ax_.set_ylabel('Z (mm)')
plt.tight_layout(); fn = os.path.join(ROOT, 'renders/rev2_bay_section.png'); plt.savefig(fn, dpi=100); print('wrote', fn)
