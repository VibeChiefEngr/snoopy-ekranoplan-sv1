#!/usr/bin/env python3
"""Hull v6 (AEB-40 hardware merge) = v5 slice fixes + real-hardware fit fixes.  Writes *_v6.stl + hull_v6_parts/*.brep
(assembly frame).  Never scales.  Changes vs v5:
  H1b : v5 camera saddle REMOVED (camera now on a separate PETG cradle bonded across the H1b/H2 joint, x 192-248);
        EDF straight (fan) section bore 32.4 -> 32.8 (0.4 mm radial on the 32.0 OD fan, lip left off);
        6 x 4 mm motor-lead exit notch in the inboard wall of each channel behind the fan (x 186-192);
        H1b/H2 joint moved 240 -> 252 so the outlet exits (x <= ~241) close inside H1b (v5: 38 mm land roof + open shell).
  H4a : v5 shelf (z 60, slotted) + webs (y +-22..24) REPLACED by side-mount servo webs:
        aileron servo on the -y web (plate y -15.5..-13.5), flap servo on the +y web (13.5..15.5), shafts inboard, tabs on the
        inboard web face, bodies outboard; servo cases x-disjoint (flap 698.8-721.8, aileron 723.4-746.4) so each can be
        lowered shaft-down through the hatch, turned 90 deg in the 27 mm gap and pushed out through its window;
        case through a 23.6 x 12.1 rectangular window (12.1 mm print bridge), 2 x M2 pilots (1.6) at +-13.9 mm,
        servo floors z 47-48.9 from each web out to the hull wall; everything grows from the x=690 bed.
Other pieces (H2, H3a, H3b, H4b, H5a, lids) are v5 geometry unchanged, re-exported as v6 for one consistent set.
usage: rebuild_hull_v6.py [piece ...]"""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebuild_hull_v5 as V5
from rebuild_hull_v5 import V4, cq, V, G, B, cyl, sphere, fuse_all, bx, fix_solid, fuse_solids, prism_xy, log, T_SKIN
V4.VARIANT = 'v6'
SHOP = V4.SHOP; PRINT_DIR = V4.PRINT_DIR
V5.ONLY = set(sys.argv[1:])
V5.EXIT_WINDOW = False
X_J12 = 252.0          # H1b/H2 joint moved 240 -> 252: the side outlet exits (end x~241) now close inside H1b, clear of the land
for i, p in enumerate(V5.PIECES):
    if p[0] == 'H1b_edf_camera': V5.PIECES[i] = (p[0], p[1], X_J12, p[3], p[4])
    if p[0] == 'H2_battery_avionics_bay': V5.PIECES[i] = (p[0], X_J12, p[2], p[3], p[4])

# ------------------------------------------------------------------ servo geometry (shared with the assembly placement)
SERVO = dict(zs=55.0,      # tabs bear on the web's INBOARD face, body passes outboard through the window
             ail=dict(side=-1, web=(13.5, 15.5), spline_x=729.1, case_dir=1),    # 2-arm horn r=10 along +-x, case aft of spline
             flap=dict(side=1, web=(13.5, 15.5), spline_x=716.0, case_dir=-1))   # 1-arm horn r=13 aft, case fwd of spline (x-disjoint)
CASE_L, CASE_W, TAB_Z, SPL_OFF = 23.0, 11.5, 15.5, 5.75


def case_center_x(spline_x, case_dir=1): return spline_x + case_dir * SPL_OFF


def add_servo_mounts_v6(sh, outer, x0, x1):
    zs = SERVO['zs']
    X0, X1 = x0, 756.0
    bits, cuts = [], []
    for key in ('ail', 'flap'):
        d = SERVO[key]; s = d['side']; wi, wo = d['web']
        ya, yb = sorted((s * wi, s * wo))
        web = bx(X0, X1, ya, yb, zs - 9.0, zs + 11.0)
        fy0, fy1 = sorted((s * wi, s * 60.0))
        floor = bx(X0, X1, fy0, fy1, zs - 8.0, zs - 6.1)          # servo floor (case bottom at zs-5.75)
        bits += [web, floor]
        xc = case_center_x(d['spline_x'], d['case_dir'])
        hx = CASE_L / 2 + 0.3; hz = CASE_W / 2 + 0.3
        win = [(xc - hx, zs - hz), (xc + hx, zs - hz), (xc + hx, zs + hz), (xc - hx, zs + hz)]   # 12.1 mm roof bridge (pilot at +13.9 needs the web)
        f = cq.Face.makeFromWires(V4.wire3([(x, s * (wi - 1), z) for x, z in win]))
        cuts.append(cq.Solid.extrudeLinear(f, V(0, s * (wo - wi + 2), 0)))
        for dx in (-13.9, 13.9):
            cuts.append(cyl((xc + dx, s * (wi - 1), zs), (xc + dx, s * (wo + 1), zs), 0.8))
    mount = fuse_all(bits).intersect(outer)
    for c in cuts:
        mount = mount.cut(c)
    return fix_solid(sh.fuse(mount))


# ------------------------------------------------------------------ H1b
def edf_ducts_v6():
    edf_o, edf_i, k = V5.edf_ducts_v5()
    for s in (1, -1):        # widen the straight fan section 32.4 -> 32.8 (and its outer skin by the same)
        y = s * 19.0 * k; zf = 75.0 * k
        edf_o = edf_o.fuse(cyl((141.0, y, zf), (181.0, y, zf), 17.6))
        edf_i = edf_i.fuse(cyl((140.5, y, zf), (181.5, y, zf), 16.4))
    return edf_o, edf_i, k


def add_edf_v6(sh, outer, void):
    edf_o, edf_i, k = edf_ducts_v6()
    sh = fix_solid(sh.fuse(edf_o.intersect(outer)).cut(edf_i))
    x0, x1 = 190.0, X_J12
    zlo = min(G.deck_z(x) for x in np.linspace(x0, x1, 11)) - 8.0
    try:
        crust = outer.intersect(bx(x0, x1, -80, 80, zlo, 400)).cut(outer.translate((0, 0, -T_SKIN)))
        sh = fix_solid(fuse_solids(sh.fuse(crust)))
    except Exception as e:
        log(f'    deck crust skipped ({e})')
    sh = fix_solid(sh.fuse(V5.blisters_v5(void)))          # (no camera saddle in v6)
    for s in (1, -1):        # report the outlet exit extent vs the joint land
        bb = edf_i.intersect(bx(150, 400, *sorted((s * 36, s * 90)), -50, 300)).BoundingBox()
        log(f'    outlet exit side {s}: x {bb.xmin:.1f}-{bb.xmax:.1f} z {bb.zmin:.1f}-{bb.zmax:.1f} (land starts x {X_J12-7:.0f})')
    sh = fix_solid(sh.cut(edf_i))
    for s in (1, -1):        # motor-lead exit notches, inboard channel wall just aft of the fan
        sh = sh.cut(bx(186.0, 192.0, *sorted((s * 1.0, s * 9.0)), 72.0, 76.0))
    return fix_solid(sh)


V5.add_edf_v5 = add_edf_v6
V5.add_servo_shelf_v5 = add_servo_mounts_v6


def stl_name(nm):
    if nm.startswith('LID'):
        return os.path.join(PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_outer-down_centered_v6.stl')
    return os.path.join(PRINT_DIR, f'snoopy_1to40_{nm}_PRINT_fwd-joint-down_centered_v6.stl')


def main():
    parts = V5.build_parts()
    od = os.path.join(SHOP, 'hull_v6_parts')
    for nm, (sh, up, x0, x1, info) in parts.items():
        path = stl_name(nm)
        lin, ang = (0.01, 0.05) if nm.startswith('LID') else (0.02, 0.08)
        _, vol, valid, nsol = V4.export_oriented(sh, up, path, lin, ang)
        mesh = V4.clean_mesh(path)
        mvol = float(mesh.volume) if mesh.is_volume else vol
        sh.exportBrep(os.path.join(od, nm + '.brep'))
        cq.exporters.export(cq.Workplane().add(sh), os.path.join(od, nm + '.step'))
        c0 = sh.Center(); b = mesh.bounds
        rep = dict(stl=path, up=list(map(float, up)), step_valid=valid, n_solids=nsol, watertight=bool(mesh.is_watertight),
                   extents=mesh.extents.tolist(), zmin=float(b[0][2]),
                   center_xy=[float((b[0][0] + b[1][0]) / 2), float((b[0][1] + b[1][1]) / 2)],
                   volume_cm3=round(mvol / 1000, 2), hyper_g=round(mvol / 1000 * 1.24, 1), lw_g=round(mvol / 1000 * 0.62, 1),
                   centroid_assy=[c0.x, c0.y, c0.z], info=info)
        json.dump(rep, open(os.path.join(od, nm + '.json'), 'w'), indent=2)
        log(f'  wrote {os.path.basename(path)} V={mvol/1000:.2f} cm3 wt={mesh.is_watertight} ext={np.round(mesh.extents,1).tolist()}')
    print('BUILD DONE')


if __name__ == '__main__':
    main()
