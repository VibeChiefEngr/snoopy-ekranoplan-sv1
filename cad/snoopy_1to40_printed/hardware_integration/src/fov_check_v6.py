"""Line-of-sight check for the tilted bow camera: fan of rays from the lens centre (14,0,108), axis 35 deg below horizontal fwd (-x).
Rays blocked by the hull / EDFs / saddle / wand before reaching the water plane (z = -h) are counted per h."""
import numpy as np, trimesh, cadquery as cq, os, sys
H = os.path.abspath(os.path.dirname(__file__) + '/..')
def mesh(step, tol=0.3):
    s = cq.importers.importStep(step).val(); vs, ts = s.tessellate(tol, 0.3)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in vs], ts)
HV6 = H + '/../shop_next/hull_v6_parts/'
files = [H + '/hull_v4_asm/H1a_bow.step', HV6 + 'H1b_edf_camera.step', H + '/vendor_step/modeled/aeo_powerx_30mm_edf.step', H + '/v6_parts/PETG_vision_bow_saddle_v6.step', H + '/v6_parts/STDIN_ov9281_mini.step']
ms = []
for i, f in enumerate(files):
    m = mesh(f)
    if 'edf.step' in f:
        for y in (19, -19):
            mm = m.copy(); mm.apply_translation([141, y, 75]); ms.append(mm)
    elif 'ov9281' in f: ms.append(None)
    else: ms.append(m)
scene = trimesh.util.concatenate([m for m in ms if m is not None])
cam = np.array([14.0, 0, 108.0]); tilt = np.radians(35)
fwd = np.array([-np.cos(tilt), 0, -np.sin(tilt)]); up = np.array([-np.sin(tilt), 0, np.cos(tilt)]); right = np.array([0, 1.0, 0])
rc = trimesh.ray.ray_triangle.RayMeshIntersector(scene)
out = []
for half in (15, 25, 35):          # half-angle (deg) of the square-ish fan about the optical axis
    angs = np.linspace(-half, half, 21)
    dirs = []
    for a in angs:
        for b in angs:
            d = fwd + np.tan(np.radians(a)) * up + np.tan(np.radians(b)) * right; dirs.append(d / np.linalg.norm(d))
    dirs = np.array(dirs); org = np.tile(cam + fwd * 3.0, (len(dirs), 1))     # start 3 mm in front of the lens centre (inside lens barrel)
    hit = rc.intersects_any(org, dirs)
    # water hit: only count blocked if the structure is hit above water plane z=-h: for h in 40/80/120 the plane is at z = -h
    for h in (40, 80, 120):
        # distance to water along each ray (rays going up never reach water -> sky/horizon, not counted)
        t = (-h - org[:, 2]) / dirs[:, 2]; ok_dir = dirs[:, 2] < 0
        loc, idx, _ = rc.intersects_location(org, dirs, multiple_hits=False)
        blocked = np.zeros(len(dirs), bool)
        if len(idx):
            dist = np.linalg.norm(loc - org[idx], axis=1); blocked[idx] = dist < np.where(ok_dir[idx], t[idx], 1e9)
        out.append((half, h, int(ok_dir.sum()), int((blocked & ok_dir).sum())))
        print(f'fan +-{half} deg, wing h {h} mm: {int(ok_dir.sum())} rays reach water plane, {int((blocked & ok_dir).sum())} blocked by hull/EDF/saddle ({100*(blocked & ok_dir).sum()/max(ok_dir.sum(),1):.1f} %)')
# water footprint of the optical axis
for h in (40, 80, 120):
    t = (-h - cam[2]) / fwd[2]; p = cam + fwd * t; print(f'axis hits water at x = {p[0]:.0f} mm (bow tip x=0), slant {t:.0f} mm')
