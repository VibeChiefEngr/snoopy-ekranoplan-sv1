"""Project Snoopy scale study - plots (run after study.py and options.py). Uses cad/venv (shapely) for silhouettes."""
import os, csv, json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MPoly, FancyArrowPatch
from shapely import wkt
from shapely.geometry import box
from shapely.affinity import scale as sscale, translate
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); P = os.path.join(ROOT, 'plots'); os.makedirs(P, exist_ok=True)
R = [dict((k, (float(v) if k not in ('tail', 'edf', 'batt', 'servo', 'av', 'feasible', 'perception') else v)) for k, v in r.items())
     for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'scale_sweep.csv')))]
A = list(csv.DictReader(open(os.path.join(ROOT, 'results', 'access_rails.csv'))))
s = np.array([r['scale'] for r in R]); REC, RUN = 60, 55
T = 'Project Snoopy: Orlyonok A-90 scale study'
def mark(ax):
    for sc, lab, c in ((REC, 'rec. 1:60', 'tab:green'), (RUN, 'runner-up 1:55', 'tab:orange')):
        ax.axvline(sc, color=c, ls='--', lw=1); ax.text(sc + 0.4, ax.get_ylim()[1] * 0.97, lab, color=c, fontsize=7, va='top', rotation=90)
def top_axis(ax):
    t = ax.secondary_xaxis('top', functions=(lambda x: 58100 / np.maximum(x, 1), lambda L: 58100 / np.maximum(L, 1)))
    t.set_xlabel('overall length [mm]', fontsize=8)
# 1. mass, wing loading, stall
fig, ax = plt.subplots(1, 3, figsize=(13, 4))
ax[0].plot(s, [r['mass_g'] for r in R], 'o-'); ax[0].set_ylabel('flying mass [g]  (1 lb = 454 g)'); ax[0].set_yscale('log')
ax[0].plot(s, [r['m_froude_g'] for r in R], 's--', color='grey', label='Froude-scale mass of the real 140 t'); ax[0].legend(fontsize=7)
ax[1].plot(s, [r['wl_gdm2'] for r in R], 'o-', color='tab:red'); ax[1].set_ylabel('wing loading [g/dm²]  (1 oz/ft² = 3.05 g/dm²)')
for k, lab in (('Vs_free', 'free air'), ('Vs_ge', 'in ground effect'), ('Vs_flap', 'GE + 20° flaps')): ax[2].plot(s, [r[k] for r in R], 'o-', label=lab)
ax[2].plot(s, [r['V_cruise'] for r in R], 'k:', label='cruise (1.27 Vs_GE)'); ax[2].set_ylabel('speed [m/s]  (1 m/s = 2.24 mph)'); ax[2].legend(fontsize=7)
for a in ax: a.set_xlabel('scale 1:N'); a.grid(alpha=.3); mark(a); top_axis(a)
fig.suptitle(T + ' - mass, wing loading and stall vs scale (est.)'); fig.tight_layout(); fig.savefig(f'{P}/1_mass_wingloading_stall.png', dpi=130); plt.close()
# 2. T/W and hump margin
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(s, [r['TW'] for r in R], 'o-', label='all motors full'); ax[0].plot(s, [r['TW_base'] for r in R], 'o-', label='baseline: EDFs 50 % (EDF-assist)')
ax[0].plot(s, [r['TW_tail'] for r in R], 'o-', label='tail only'); ax[0].axhline(0.7, color='r', ls=':', label='design floor 0.7'); ax[0].set_ylabel('static thrust / weight')
ax[1].plot(s, [r['hump_full'] for r in R], 'o-', label='full'); ax[1].plot(s, [r['hump_margin'] for r in R], 'o-', label='baseline PAR50')
ax[1].plot(s, [r['hump_tail_only'] for r in R], 'o-', label='tail only'); ax[1].axhline(2, color='r', ls=':', label='floor 2.0 (baseline)')
ax[1].axhline(1.1, color='m', ls=':', label='floor 1.1 (tail only)'); ax[1].set_ylabel('thrust at hump speed / hump drag (0.2 W, est.)')
for a in ax: a.set_xlabel('scale 1:N'); a.grid(alpha=.3); a.legend(fontsize=7); mark(a); top_axis(a)
fig.suptitle(T + ' - thrust-to-weight and water-hump margin (best COTS set per scale)'); fig.tight_layout(); fig.savefig(f'{P}/2_TW_hump_margin.png', dpi=130); plt.close()
# 3. Reynolds
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.plot(s, [r['Re_cruise'] / 1e3 for r in R], 'o-', label='cruise'); ax.plot(s, [r['Re_stall'] / 1e3 for r in R], 'o-', label='stall (GE)')
ax.axhline(80, color='r', ls=':', label='~80k: laminar-bubble / efficiency drop'); ax.set_ylabel('Reynolds number on MAC [thousand]'); ax.set_xlabel('scale 1:N')
ax.set_ylim(0, 360); ax.grid(alpha=.3); ax.legend(fontsize=7); mark(ax); top_axis(ax)
ax.set_title(T + '\nReynolds number vs scale', fontsize=9); fig.tight_layout(); fig.savefig(f'{P}/3_reynolds.png', dpi=130); plt.close()
# 4. currents by takeoff mode
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for k, lab in (('FULL', 'full throttle'), ('PAR50', 'baseline: EDFs 50 % as EDF-assist blowers'), ('TAIL', 'tail only')):
    ax[0].plot(s, [r[f'{k}_Ipk'] for r in R], 'o-', label=lab + ' (peak)')
ax[0].plot(s, [r['I_cruise'] for r in R], 'k:', label='cruise'); ax[0].axhline(60, color='r', ls=':', label='60 A target'); ax[0].set_yscale('log')
ax[0].set_ylabel('battery current [A]'); ax[0].legend(fontsize=7)
for k, lab in (('FULL', 'full'), ('PAR50', 'baseline PAR50'), ('TAIL', 'tail only')): ax[1].plot(s, [r[f'{k}_t'] for r in R], 'o-', label=lab)
ax[1].set_ylabel('water takeoff time [s] (no EDF-assist lift credited)'); ax[1].legend(fontsize=7)
for a in ax: a.set_xlabel('scale 1:N'); a.grid(alpha=.3); mark(a); top_axis(a)
fig.suptitle(T + ' - takeoff current and time by power mode'); fig.tight_layout(); fig.savefig(f'{P}/4_current_by_mode.png', dpi=130); plt.close()

# 5. silhouettes (side + top) with 1 m bar and Jeep cargo (ASSUMPTION)
sil = json.load(open(os.path.join(ROOT, '..', '..', 'cad', 'drawings', '_silhouettes.json')))
side = wkt.loads(sil['side']); top = wkt.loads(sil['top'])
def draw(ax, geom, f, ytop, color, lab):
    g = sscale(geom, f, f, origin=(0, 0)); b = g.bounds
    g = translate(g, -b[0], ytop - b[3]); b = g.bounds
    for p in getattr(g, 'geoms', [g]):
        x, y = p.exterior.xy; ax.fill(x, y, color=color, alpha=.6, lw=.6, ec='k')
    ax.text(b[2] + 30, (b[1] + b[3]) / 2, lab, fontsize=8, va='center')
    return b
fig, ax = plt.subplots(figsize=(12, 7.5))
y = 0
for sc, c in ((30, 'tab:blue'), (RUN, 'tab:orange'), (REC, 'tab:green')):
    f = 30 / sc; L = 58100 / sc
    bs = draw(ax, side, f, y, c, f'1:{sc} side\n{L:.0f} mm ({L/25.4:.1f} in) long\nspan {31500/sc:.0f} mm ({31500/sc/25.4:.1f} in)')
    y = bs[1] - 60
bt = draw(ax, top, 0.5, y - 20, 'tab:green', '1:60 top view\nspan 525 mm (20.7 in)')
yb = bt[1] - 80
ax.add_patch(Rectangle((0, yb), 1000, 15, color='k')); ax.text(1020, yb, '1 m reference (39.4 in)', fontsize=8, va='bottom')
ax.annotate('', xy=(1950, yb - 90), xytext=(0, yb - 90), arrowprops=dict(arrowstyle='<->', color='tab:red', lw=1.5))
ax.text(0, yb - 150, 'Jeep (2015 Grand Cherokee) cargo floor, rear seats folded: ~1.95 m (76.8 in) ASSUMED from "6.5 ft barely fits"; '
        'not published by Jeep - please tape-measure', color='tab:red', fontsize=8)
ax.set_xlim(-50, 2500); ax.set_ylim(yb - 200, 60)
ax.set_aspect('equal'); ax.axis('off'); ax.set_title(T + ' - size comparison (A-90 3-view outline, Kaboldy CC BY-SA 3.0)', fontsize=10)
fig.tight_layout(); fig.savefig(f'{P}/5_silhouette_comparison.png', dpi=130); plt.close()

# 6. module breakdown + rail/sled concept at 1:60
f = 0.5; J = [0, 380, 600, 1000, 1350, 1534]; cols = ['#e07b39', '#f2c14e', '#7fb069', '#5ca4a9', '#9b72cf']
names = ['M1 swing nose\n+ bow EDFs', 'M2 fwd hull\nbattery sled', 'M3 center hull\nwing saddle, FC/ESC sled', 'M4 aft hull\n+ step', 'M5 tail cone\n+ fin socket']
fig = plt.figure(figsize=(13, 7.6)); ax = fig.add_axes([0.03, 0.42, 0.94, 0.52])
sg = sscale(side, f, f, origin=(0, 0))
for i in range(5):
    part = sg.intersection(box(J[i] * f, -1e3, J[i + 1] * f, 1e3))
    for p in getattr(part, 'geoms', [part]):
        if p.geom_type == 'Polygon' and not p.is_empty:
            x, yy = p.exterior.xy; ax.fill(x, yy, color=cols[i], ec='k', lw=.6)
    ax.text((J[i] + J[i + 1]) / 2 * f, -45, names[i] + f'\n{(J[i+1]-J[i])*f:.0f} mm', ha='center', va='top', fontsize=7.5)
rest = sg.intersection(box(J[-1] * f, -1e3, 2e3, 1e3))
for p in getattr(rest, 'geoms', [rest]):
    if p.geom_type == 'Polygon' and not p.is_empty:
        x, yy = p.exterior.xy; ax.fill(x, yy, color='#cccccc', ec='k', lw=.6)
ax.text(1700 * f, 300 * f, 'T0 fin + nacelle +\ncontra motor (plugs\ninto M5), T1/T2 stab', fontsize=7.5, ha='center')
# rails + sleds (side view): two waterlines, x 380..1000 (1:30) -> scaled
for zr, lab in ((35 + 25, 'lower WL rail (battery sled)'), (35 + 70, 'upper WL rail (avionics shelf)')):
    ax.plot([390 * f, 1340 * f], [zr * f, zr * f], color='k', lw=2.2); ax.text(1345 * f, zr * f, lab, fontsize=7, va='center')
ax.add_patch(Rectangle((430 * f, (35 + 26) * f), 74, 14, color='tab:red', alpha=.8)); ax.text(430 * f, (35 + 26) * f + 16, '3S 1500 on sled', fontsize=7)
ax.add_patch(Rectangle((640 * f, (35 + 71) * f), 45, 9, color='tab:blue', alpha=.8)); ax.text(640 * f, (35 + 71) * f + 11, 'ARK FPV + 4IN1 sled', fontsize=7)
for xj in J[1:-1]: ax.annotate('', xy=(xj * f, 95), xytext=(xj * f, 240), arrowprops=dict(arrowstyle='->', lw=.8))
ax.text(0, 270, 'joints: keyed spigot + 2 alignment pegs + 2-4 radial M2 screws into heat-set inserts (underside, flush);\n'
        'MR30/XT30 + JST-GH plugs mounted in the joint bulkhead so modules mate their wiring when they bolt together', fontsize=7.5)
ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-10, 1000); ax.set_ylim(-110, 300)
ax.set_title(T + ' - 1:60 module breakdown ("production line") and slide-in rail concept (sketch, not CAD)', fontsize=10)
# cross-section inset
ax2 = fig.add_axes([0.05, 0.03, 0.40, 0.36]); a = [x for x in A if int(float(x['scale'])) == 60][0]
B = float(a['B_mm']); H = 50.0; t = 1.0; rh = 2.5; rw = 3.0
ax2.add_patch(Rectangle((-B / 2, 0), B, H, fill=False, lw=1.5))
ax2.plot([-B / 2, -B / 4, B / 4, B / 2], [0, -17, -17, 0], 'k', lw=1.5)
for zr in (H * 0.25, H * 0.70):
    for sgn in (-1, 1):
        x0 = sgn * (B / 2 - t)
        ax2.add_patch(MPoly([[x0, zr - rw / 2], [x0 - sgn * rh, zr - rw / 2 - 0.8], [x0 - sgn * rh, zr + rw / 2 + 0.8], [x0, zr + rw / 2]], color='k'))
    tw = float(a['tray_w_mm']); ax2.add_patch(Rectangle((-tw / 2, zr - 1.2), tw, 1.2, color='grey'))
ax2.add_patch(Rectangle((-17, H * 0.25), 34, 28.5, color='tab:red', alpha=.7)); ax2.text(0, H * 0.25 + 14, '3S 1500\n34 x 28.5', ha='center', fontsize=6.5, color='w')
ax2.add_patch(Rectangle((-20.5, H * 0.70), 41, 7.6, color='tab:blue', alpha=.7))
ax2.add_patch(Rectangle((-24, H + 0.5), 47.6, 2, color='tab:orange')); ax2.text(0, H + 4, f'deck hatch {float(a["hatch_w_mm"]):.0f} mm clear (2 fingers = 40 mm)', ha='center', fontsize=6.5)
ax2.set_aspect('equal'); ax2.set_xlim(-45, 45); ax2.set_ylim(-20, 62); ax2.axis('off')
ax2.set_title(f'1:60 section at M2/M3 (mm): beam {B:.1f}, sled {float(a["tray_w_mm"]):.1f} wide,\ndovetail rails {rw:.0f} x {rh:.1f} at 2 waterlines x 2 buttlines', fontsize=7.5)
ax3 = fig.add_axes([0.50, 0.03, 0.47, 0.36]); ax3.axis('off')
ax3.text(0, 1, 'How a sled goes in (1:60):\n'
         '1. Unbolt M1 (swing nose) or lift the deck hatch over M2/M3.\n'
         '2. Slide the sled aft along the dovetail rails until the printed\n'
         '   snap-latch clicks into a detent (detents every 5 mm = CG trim).\n'
         '3. One M2 screw through the sled tab into a heat-set insert locks it.\n'
         '4. Battery XT60 + balance lead stay at the hatch edge for 2-finger\n'
         '   unplugging; motor leads use MR30 plugs at module bulkheads.\n'
         '5. Servo swap: wing servos sit in bottom hatches (4 x M1.6 screws);\n'
         '   tail servos ride a sled in M5 reachable once T0 is unplugged.\n'
         'Hands never need to enter the hull: hardware comes out on its sled.\n'
         'Rails double as stringers (longitudinal stiffness for the 1.0 mm skin).',
         va='top', fontsize=8, family='monospace')
fig.savefig(f'{P}/6_modules_rails_1to60.png', dpi=130); plt.close()
print('plots ok')
