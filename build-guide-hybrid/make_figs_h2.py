"""Figure for the h2 build guide: battery quick-swap procedure (6 steps), schematic from the CAD parameters (mm)."""
import os, json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Polygon, Circle
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig')
HY = json.load(open('<repo>/cad/snoopy_1to60/exports_hybrid_h2/hybrid_params.json')); B = HY['bat']; x0 = HY['cradle_x0']
def arrow(ax, a, b, c='crimson', lw=2.2): ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=16, color=c, lw=lw))
def side(ax, lid_dz=0, shoe_dz=0, knobs='locked', title='', key=None):
    ax.add_patch(Rectangle((330, 8), 190, 8, fc='#f6e7a8', ec='k', lw=.6))                                   # wing stub top (schematic)
    for xs, xe in ((330, 344), (452, 520)):                                                                  # deck beside the hatch
        ax.add_patch(Rectangle((xs, 74), xe - xs, 8, fc='#f3d9bd', ec='k', lw=.8))
    ax.add_patch(Rectangle((344, 72), 108, 2, fc='#c8a47a', ec='k', lw=.5))                                  # ledge
    ax.add_patch(Rectangle((x0, 34.4), 100, 1.2, fc='#ee8a3c', ec='k', lw=.6))                               # cradle plate
    ax.add_patch(Rectangle((x0 + B['xc'] - x0 - 7.5, B['cage_floor']), 15, 17.4, fc='#ee8a3c', ec='k', lw=.6, alpha=.9))
    ax.add_patch(Rectangle((B['xc'] - 5.3, B['zs']), 10.6, 16, fc='#d33', ec='k', lw=.6))                    # socket
    d = shoe_dz
    ax.add_patch(Rectangle((B['pack_x'][0], B['zp'] + 1.2 + d), 62, 28, fc='#4a8fe0', ec='k', lw=.8))        # pack
    ax.add_patch(Rectangle((x0 + 26.5, B['zp'] + d), 67.9, 1.2, fc='#2fb36d', ec='k', lw=.6))                # shoe plate
    ax.add_patch(Rectangle((x0 + 28.2, B['zp'] + d), 2, B['ztd'] + 1.2 - B['zp'], fc='#2fb36d', ec='k', lw=.6))   # riser
    ax.add_patch(Rectangle((x0 + 4, B['ztd'] + d), 26.2, 1.2, fc='#2fb36d', ec='k', lw=.6))                  # tongue
    ax.add_patch(Rectangle((B['xc'] - 5.3, B['zplug0'] + d), 10.6, 16, fc='#111', ec='k', lw=.6))            # plug
    bx_ = x0 + HY['bail_dx']
    ax.add_patch(Rectangle((bx_ - 1.5, B['zpk'] + 3.2 + d), 3, 10, fc='#2fb36d', ec='k', lw=.6))              # pinch tab
    ax.add_patch(Rectangle((bx_ - 2, B['zpk'] + .6 + d), 4, 2.6, fc='#2fb36d', ec='k', lw=.6))
    ax.add_patch(Rectangle((344.25, 74 + lid_dz), 107.5, 8, fc='#9aa3ad', ec='k', lw=.8, alpha=.85))        # lid
    for xc in HY['cam_x']:
        ax.add_patch(Circle((xc, 85.7 + lid_dz), 7.5, fc='#1aa56b', ec='k', lw=.6, alpha=.9) if False else Rectangle((xc - 7.5, 82.2 + lid_dz), 15, 3.2, fc='#1aa56b', ec='k', lw=.6))
        if knobs == 'locked': ax.add_patch(Rectangle((xc - 23.2 * 0.0 - 1, 70.3 + lid_dz), 2, 1.6, fc='#1aa56b'))
    ax.set_xlim(330, 470); ax.set_ylim(5, 125 if lid_dz or shoe_dz else 100); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title, fontsize=10, loc='left')
fig, axs = plt.subplots(2, 3, figsize=(17, 9.5))
a = axs.ravel()
# 1 knobs (top view)
ax = a[0]; ax.set_xlim(335, 465); ax.set_ylim(-34, 34); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('1  Turn both knobs a quarter turn\n(pointer ALONG the boat = unlocked)', fontsize=10, loc='left')
ax.add_patch(Rectangle((344, -23.8), 108, 47.6, fc='#cfd4da', ec='k'))
for xc in HY['cam_x']:
    ax.add_patch(Circle((xc, 0), 7.5, fc='#1aa56b', ec='k')); ax.plot([xc, xc], [-7.5, 7.5], 'k', lw=3)
    ax.add_patch(FancyArrowPatch((xc + 9, -4), (xc + 9, 6), connectionstyle='arc3,rad=.9', arrowstyle='-|>', mutation_scale=14, color='crimson', lw=2))
    ax.text(xc, -13, 'locked', ha='center', fontsize=8)
ax.text(400, -30, 'cam bars (46 mm) turn under the ledge; unlocked they line up with the opening', fontsize=8, ha='center')
side(a[1], lid_dz=40, title='2  Lift the lid straight up\n(it is only held by the cams; no screws, no tools)'); arrow(a[1], (400, 92), (400, 112))
side(a[2], lid_dz=60, shoe_dz=34, title='3  Pinch the tab, pull the shoe straight up\n(firm: the XT90 holds 3.5-6.5 kgf = 34-64 N)'); arrow(a[2], (412, 100), (412, 118))
# 4 keyed drop-in (top view)
ax = a[3]; ax.set_xlim(335, 465); ax.set_ylim(-34, 34); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('4  Drop the charged shoe in: tongue + plug forward,\nsquare corner rear-left, CHAMFERED corner rear-right', fontsize=10, loc='left')
ax.add_patch(Rectangle((344, -23.8), 108, 47.6, fc='#e9ecef', ec='k'))
ax.add_patch(Polygon([[x0 + 26.5, -18], [x0 + 90, -18], [x0 + 94.4, -13.6], [x0 + 94.4, 18], [x0 + 26.5, 18]], fc='#2fb36d', ec='k', alpha=.85))
ax.add_patch(Rectangle((x0 + 4, -12.5), 26.2, 25, fc='#2fb36d', ec='k', alpha=.85)); ax.add_patch(Rectangle((B['xc'] - 5.3, -10.6), 10.6, 21.2, fc='#111'))
ax.add_patch(Rectangle((B['pack_x'][0], -14.5), 62, 29, fc='#4a8fe0', ec='k', alpha=.8)); ax.text(412, 0, '3S 1000', ha='center', color='w')
ax.add_patch(Polygon([[x0 + 90, -18.5], [x0 + 95.2, -18.5], [x0 + 95.2, -13.3]], fc='crimson')); ax.text(x0 + 82, -29, 'key block: shoe only fits one way round', fontsize=8, color='crimson')
ax.text(x0 + 16, 20, 'XT90', fontsize=8, ha='center')
side(a[4], lid_dz=60, title='5  Press down on the tab until it clicks\n(plate sits on the cradle = plug fully seated)'); arrow(a[4], (412, 100), (412, 82))
ax = a[5]; side(ax, lid_dz=0, title='6  Lid on, both knobs a quarter turn back\n(pointer ACROSS the boat = locked). Done: ~15-20 s')
fig.suptitle('Battery quick-swap (powered off, between flights): 6 steps, no tools, one connector. Target < 30 s.', fontsize=13, weight='bold')
fig.tight_layout(); fig.savefig(os.path.join(D, 'g7_battery_swap.png'), dpi=130); print('g7')
