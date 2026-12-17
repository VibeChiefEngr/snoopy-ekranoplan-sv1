"""Diagrams for the Project Snoopy Rev A hybrid beginner build guide (matplotlib, schematic, dimensions in mm)."""
import os, json, math
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon, FancyBboxPatch, Arc
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig')
HY = json.load(open('<repo>/cad/snoopy_1to60/exports_hybrid/hybrid_params.json'))
def arrow(ax, a, b, c='k', lw=1.2, st='-|>'):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=st, mutation_scale=12, color=c, lw=lw))
def save(fig, n): fig.tight_layout(); fig.savefig(os.path.join(D, n), dpi=140); plt.close(fig); print(n)

# 1 ---- top-view linkage schematic (one aileron servo equal/opposite, one flap servo symmetric)
fig, ax = plt.subplots(figsize=(14, 7.5)); ax.axis('off')
ax.add_patch(Rectangle((440, -29.8), 70, 59.6, fc='#f3e3cf', ec='k')); ax.text(442, 31, 'hull M3 (servo bay, top view)', fontsize=8)
for s in (1, -1):
    ax.add_patch(Polygon([[440, s * 29.8], [510, s * 29.8], [520, s * 270], [470, s * 270]], fc='#d9eed5', ec='#5a8a50', alpha=0.6))
    ax.plot([477, 478.3], [s * 35, s * 262], color='#444', lw=1, ls='--')
    ax.add_patch(Rectangle((452, s * 29.8 if s > 0 else -41), 34, 11.2, fc='#f7b26a', ec='k')); ax.text(452.5, s * 36 - 1.5, 'tower', fontsize=7)
    ax.add_patch(Rectangle((477.4, s * 75 if s > 0 else -145), 22, 70, fc='#9fd09a', ec='k', alpha=0.9)); ax.text(482, s * 108, 'FLAP', fontsize=7, rotation=90)
    ax.add_patch(Rectangle((477.8, s * 145.3 if s > 0 else -262.5), 22, 117, fc='#7cbf76', ec='k', alpha=0.9)); ax.text(482, s * 205, 'AILERON', fontsize=7, rotation=90)
    ax.plot([477, 477.4], [s * 36.5, s * 144], color='#1b6', lw=3.5, solid_capstyle='butt'); ax.plot([477, 478.3], [s * 34, s * 259], color='k', lw=1.2)
for xs, nm, col in ((HY['servo_x_ail'], 'AIL servo', '#2a52be'), (HY['servo_x_flap'], 'FLAP servo', '#1f7a3a')):
    ax.add_patch(Rectangle((xs - 5.75, -11.5), 11.5, 23, fc=col, alpha=0.75, ec='k')); ax.text(xs - 5, -16, nm, fontsize=7)
# aileron: both rods on the FRONT arm tip -> one rod goes out, the other goes in
ax.plot([HY['servo_x_ail'], HY['servo_x_ail'] - 6], [0, 0], 'k', lw=3)
for s in (1, -1): ax.plot([HY['servo_x_ail'] - 6, HY['x_exit_ail']], [0, s * 29.8], color=col if False else '#2a52be', lw=1.6)
# flap: double arm, port rod on the front tip, stbd rod on the rear tip -> both go outboard together
ax.plot([HY['servo_x_flap'] - 6, HY['servo_x_flap'] + 6], [0, 0], 'k', lw=3)
ax.plot([HY['servo_x_flap'] - 6, HY['x_exit_flap']], [0, 29.8], color='#1f7a3a', lw=1.6); ax.plot([HY['servo_x_flap'] + 6, HY['x_exit_flap']], [0, -29.8], color='#1f7a3a', lw=1.6)
for s in (1, -1):
    for xe in (HY['x_exit_ail'], HY['x_exit_flap']): ax.add_patch(Rectangle((xe - 1.5, s * 21 if s > 0 else -29.8), 3, 8.8, fc='gold', ec='k'))
ax.text(530, 60, 'AILERONS: both rods hang on the SAME horn arm.\nServo turns -> port rod moves outboard while the stbd rod moves inboard\n(mirror geometry) -> ailerons equal and OPPOSITE.', fontsize=8.5, va='bottom')
ax.text(530, -95, 'FLAPS: rods on OPPOSITE arms of a double horn.\nServo turns -> both rods move outboard together\n-> flaps go down together (symmetric).', fontsize=8.5)
ax.text(530, -10, 'gold = grease-packed brass stuffing tubes in the hull side (z 44 mm)\norange = PETG root towers: 90 deg bellcrank + vertical rod (wet, free-flooding)\ngreen tube = 3/2 mm carbon flap torque tube on the hinge line\nblack line = 1.5 mm steel aileron rod, runs INSIDE the flap tube', fontsize=8)
ax.set_xlim(430, 640); ax.set_ylim(-275, 275); ax.set_title('Wing linkages from the two hull servos (top view, schematic; y stretched)', fontsize=11)
save(fig, 'g1_linkage_topview.png')

# 2 ---- stuffing tube + boot detail
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
a = ax[0]; a.set_aspect('equal'); a.axis('off')
a.add_patch(Rectangle((0, -8), 1.0, 16, fc='#e9d6b8', ec='k')); a.text(-0.5, 9, 'hull wall 1 mm', fontsize=8, ha='right')
a.add_patch(Rectangle((-9, -3), 9, 6, fc='#e9d6b8', ec='k')); a.text(-9, 3.6, 'printed boss (inside)', fontsize=8)
a.add_patch(Rectangle((-10, -1.5), 12, 3, fc='gold', ec='k')); a.add_patch(Rectangle((-10, -1.0), 12, 2.0, fc='#c9c9c9', ec='none'))
a.plot([-20, 12], [0, 0], 'k', lw=2); a.text(5, 0.6, '1.2 mm steel rod', fontsize=8)
for xx in np.linspace(-9.5, 1.5, 7): a.plot(xx, 0.62, 'o', color='#6b8e23', ms=3); a.plot(xx, -0.62, 'o', color='#6b8e23', ms=3)
a.text(-10, -4.8, 'brass tube 3.0 OD / 2.0 ID x 12 mm, epoxied into the boss;\npacked with waterproof marine grease (green) - re-grease every ~5 sessions', fontsize=8)
a.text(-19, 1, 'DRY (servo)', fontsize=8); a.text(7, -2.8, 'WET (tower)', fontsize=8); a.set_xlim(-21, 14); a.set_ylim(-7, 10)
a.set_title('Grease-packed stuffing tube (RC-boat style)', fontsize=10)
b = ax[1]; b.set_aspect('equal'); b.axis('off')
b.add_patch(Rectangle((0, -8), 1.0, 16, fc='#e9d6b8', ec='k')); b.plot([-12, 14], [0, 0], 'k', lw=2)
b.add_patch(Polygon([[1, 3], [9, 1.2], [9, -1.2], [1, -3]], fc='#9ecae1', ec='k', alpha=0.8)); b.text(2, 3.6, 'silicone boot (bellows) zip-tied to a spigot\nand to the rod: zero leak, slight drag', fontsize=8)
b.set_xlim(-13, 15); b.set_ylim(-7, 10); b.set_title('Alternative: silicone boot over the exit', fontsize=10)
save(fig, 'g2_stuffing_tube.png')

# 3 ---- bellcrank differential diagram
fig, ax = plt.subplots(figsize=(10, 5)); ax.set_aspect('equal'); ax.axis('off')
pv = np.array([0, 0]); ax.add_patch(Circle(pv, 0.8, fc='k'))
b1 = math.radians(25); ri, ro = 8, 4
pin = pv + ri * np.array([math.cos(b1), math.sin(b1)]); pout = pv + ro * np.array([math.sin(b1), -math.cos(b1)]) * np.array([1, 1])
pout = pv + ro * np.array([-math.sin(-b1), -math.cos(-b1)])
ax.plot([pv[0], pin[0]], [pv[1], pin[1]], color='#d35400', lw=6, solid_capstyle='round'); ax.plot([pv[0], pout[0]], [pv[1], pout[1]], color='#d35400', lw=6, solid_capstyle='round')
ax.plot([pin[0], pin[0] + 14], [pin[1], pin[1]], 'k', lw=1.5); ax.text(pin[0] + 4, pin[1] + 0.8, 'lateral rod from the hull servo', fontsize=8)
ax.plot([pout[0], pout[0]], [pout[1], pout[1] - 12], 'k', lw=1.5); ax.text(pout[0] + 0.8, pout[1] - 8, 'vertical rod down\nto the torque-rod horn', fontsize=8)
ax.add_patch(Arc(pv, 6, 6, theta1=0, theta2=25, color='b')); ax.text(3.4, 0.4, '25° skew', color='b', fontsize=8)
ax.plot([0, 9], [0, 0], 'b:', lw=0.8)
ax.text(-14, 5, 'Bellcrank in each root tower:\n input arm 8 mm, output arm 4 mm,\n arms NOT at 90°: skewed 25°\n+ torque-rod horn offset 15°\n= about +20° up / -12° down\n   at ±30° servo (1.66 : 1)', fontsize=9, va='top')
ax.text(-14, -10, 'Port and stbd bellcranks are MIRROR images: on each side,\nrod moving OUTBOARD = aileron UP = the long stroke.\nBench check: stick right -> right aileron goes UP more than the left goes down.', fontsize=8.5, color='#a00')
ax.set_xlim(-15, 22); ax.set_ylim(-16, 8); ax.set_title('Mechanical aileron differential with offset (skewed) arms', fontsize=11)
save(fig, 'g3_differential.png')

# 4 ---- hot-wire setup
fig, ax = plt.subplots(figsize=(12, 5)); ax.axis('off'); ax.set_xlim(0, 120); ax.set_ylim(0, 50)
ax.add_patch(Polygon([[20, 8], [95, 8], [102, 24], [27, 24]], fc='#e8f4e4', ec='k')); ax.text(45, 13, 'EPP block (30 mm thick, 30 g/L)', fontsize=9)
ax.add_patch(Polygon([[16, 12], [22, 12], [22, 26], [16, 23]], fc='#d7b98e', ec='k')); ax.text(6, 28, 'ROOT template\n(nailed through the\n2 alignment holes)', fontsize=8)
ax.add_patch(Polygon([[98, 15], [103, 15], [103, 24], [98, 22]], fc='#d7b98e', ec='k')); ax.text(98, 28, 'TIP template\n(placed 61 mm aft\nfor sweep)', fontsize=8)
ax.plot([10, 112], [30, 30], color='r', lw=1.5); ax.plot([10, 10], [30, 45], 'k', lw=3); ax.plot([112, 112], [30, 45], 'k', lw=3); ax.plot([10, 112], [45, 45], 'k', lw=3)
ax.text(40, 31.5, 'nichrome 0.4 mm, ~500 mm span between bow arms (tensioned)', color='r', fontsize=8)
ax.text(2, 46, 'bench PSU (constant current)\n~1.5-2.0 A, ~7-9 V', fontsize=8)
ax.text(40, 3, 'Two people: each guides one wire end along a template, calling out the engraved 10 % ticks\n("TE ... 90 ... 80 ...") so both ends arrive together.  Slow & steady: ~2-4 mm/s at the root.', fontsize=8.5)
save(fig, 'g4_hotwire_setup.png')

# 5 ---- root joint exploded
fig, ax = plt.subplots(figsize=(12, 4.8)); ax.set_aspect('equal'); ax.axis('off')
ax.add_patch(Rectangle((0, 0), 30, 8, fc='#f6eab2', ec='k')); ax.text(1, 9, 'W0h printed stub (in the hull)', fontsize=8)
ax.add_patch(Rectangle((14, 1), 16, 5.4, fc='white', ec='k', ls='--')); ax.text(15, 2.8, 'tongue socket', fontsize=7)
ax.add_patch(Circle((8, 4), 3.1, fc='white', ec='k')); ax.text(4, -3, 'Ø6 spar sleeve', fontsize=7)
ax.add_patch(Rectangle((40, 0), 2, 9, fc='#f7b26a', ec='k')); ax.text(36, 10.5, 'PETG root rib (RF)\n+ linkage tower above', fontsize=8)
ax.add_patch(Rectangle((26, 1.2), 16, 5, fc='#f7b26a', ec='k')); ax.text(27, -3, 'RF tongue', fontsize=7)
ax.add_patch(Rectangle((42, -0.5), 60, 10, fc='#d9eed5', ec='k')); ax.text(60, 4, 'EPP wing panel', fontsize=9)
ax.plot([-5, 82], [4.5, 4.5], color='k', lw=5, alpha=0.7); ax.text(64, -3, '6/4 carbon tube glued in the panel (y 35-200),\nplugs 27 mm into the stub sleeve', fontsize=7)
ax.plot([22, 22], [-6, 12], 'b--'); ax.text(22.5, -7.5, 'M2 nylon screw from below\nlocks the tongue', color='b', fontsize=7)
arrow(ax, (50, 14), (33, 14)); ax.text(36, 15, 'slide in', fontsize=8)
ax.set_xlim(-8, 105); ax.set_ylim(-10, 20); ax.set_title('Detachable wing root: foam panel + PETG root fitting plug into the printed stub', fontsize=11)
save(fig, 'g5_root_joint.png')

# 6 ---- film steps
fig, axs = plt.subplots(1, 4, figsize=(14, 3.6))
af = lambda c: (np.r_[np.linspace(0, c, 30), np.linspace(c, 0, 30)], np.r_[0.14 * c * np.sin(np.pi * np.linspace(0, 1, 30)) ** 0.7, np.zeros(30)])
for i, (a, t) in enumerate(zip(axs, ['1  Light mist of 3M 77/90 on the foam,\nwait until tacky (test on scrap!)', '2  BOTTOM: 3 mil film, wrap 10 mm\nup round the LE, iron from the middle out',
                                      '3  TOP: 1.7 mil film, overlap the bottom\nfilm 10 mm at the LE (film seams face aft)', '4  Cut surfaces free; hinge = top film\n+ Blenderm strip under; iron edges'])):
    x, y = af(100); a.fill(x, y, color='#d9eed5', ec='k'); a.set_aspect('equal'); a.axis('off'); a.set_title(t, fontsize=8.5)
    if i >= 1: a.plot(np.r_[np.linspace(100, 0, 30), -2, -2, np.linspace(0, 8, 5)], np.r_[np.zeros(30) - 0.8, -0.8, 6, 10 + np.zeros(5)], color='#1f77b4', lw=2)
    if i >= 2: a.plot(x[:30] - 0.0, y[:30] + 0.9, color='#ff7f0e', lw=2)
    if i == 3: a.plot([88, 88], [-2, 6], 'k--'); a.text(70, -6, 'hinge line (88 % chord)', fontsize=7)
fig.suptitle('Laminating-film covering (iron 230-260 °F / 110-125 °C - start low, EPP softens if overheated)', fontsize=10)
save(fig, 'g6_film_steps.png')
