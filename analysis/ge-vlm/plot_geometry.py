"""plot_geometry.py - 3-D and side view of the modelled 1:30 lattice."""
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from geometry import build, a90_dims

h, th, gap = 0.10, 4.0, 0.025
surfs, ref = build('a90', h, th, nx=12, ny=20, nz=4, nxt=6, nyt=12, ep_gap=gap, tail=True)
col = dict(wing='tab:blue', endplate='tab:orange', tail='tab:green')
fig = plt.figure(figsize=(15, 6))
ax = fig.add_subplot(1, 2, 1, projection='3d')
for s in surfs:
    C = s.C * 1000
    for i in range(C.shape[0]):
        ax.plot(C[i, :, 0], C[i, :, 1], C[i, :, 2], color=col[s.name], lw=0.5)
    for j in range(C.shape[1]):
        ax.plot(C[:, j, 0], C[:, j, 1], C[:, j, 2], color=col[s.name], lw=0.5)
xx, yy = np.meshgrid(np.linspace(-100, 1400, 2), np.linspace(-650, 650, 2))
ax.plot_surface(xx, yy, 0 * xx, color='0.6', alpha=0.25)
ax.set_xlabel('x aft [mm]'); ax.set_ylabel('y [mm]'); ax.set_zlabel('z [mm]')
ax.set_box_aspect((1500, 1300, 450)); ax.view_init(22, -130)
ax.set_title('VLM lattice: wing (blue), float endplates (orange), T-tail (green)', fontsize=10)
fig.suptitle(f'1:30 A-90 Orlyonok VLM model at h_TE = {h:.2f} MAC ({h*a90_dims()["mac"]*1000:.0f} mm), '
             f'pitch {th:.0f} deg, endplate gap {gap} MAC; ground plane z = 0 (mirror images not drawn)', fontsize=11)
ax2 = fig.add_subplot(1, 2, 2)
for s in surfs:
    C = s.C * 1000
    j = C.shape[1] - 1 if s.name != 'endplate' else 0
    if s.name == 'endplate':
        for jj in range(C.shape[1]):
            ax2.plot(C[:, jj, 0], C[:, jj, 2], color=col[s.name], lw=0.6)
    else:
        ax2.plot(C[:, C.shape[1] // 2, 0], C[:, C.shape[1] // 2, 2], color=col[s.name], lw=2, label=s.name + ' root')
        ax2.plot(C[:, -1, 0], C[:, -1, 2] + (3 if s.name == 'wing' else 0), color=col[s.name], lw=1, ls='--', label=s.name + ' tip')
ax2.axhline(0, color='k', lw=2); ax2.fill_between([-100, 1400], -20, 0, color='0.7')
d = a90_dims()
ax2.set_aspect(1.5); ax2.set_xlim(-100, 1400); ax2.set_ylim(-20, 450)
ax2.set_xlabel('x aft [mm]'); ax2.set_ylabel('z above ground [mm]')
ax2.set_title(f'Side view. MAC={d["mac"]*1000:.0f} mm, span={d["b"]*1000:.0f} mm, S={d["S"]:.3f} m2, AR={d["AR"]:.2f}\n'
              f'tail S={d["St"]:.3f} m2, arm {d["lt"]*1000:.0f} mm, height {d["zt"]*1000:.0f} mm above wing TE, V_H={d["Vh"]:.2f}', fontsize=10)
ax2.legend(fontsize=8, loc='upper left'); ax2.grid(alpha=0.3)
plt.tight_layout(); plt.savefig('plots/5_geometry_3d.png', dpi=130)
print('ok')
