"""v6.1 vision height sensing parts (vision-first; no active ranging).  New files only -> v6_parts/<name>.step/.brep + v6_parts.json
  PETG_vision_bow_saddle_v6 : bonded over the H1a bow (H1a NOT modified), holds the OV9281 mini board tilted 35 deg fwd-down (lens at x~12)
  PETG_vision_pi_shelf_v6   : cross shelf in H2 (x 252-322, z 62-64) for the Pi Zero 2 W (65x30x5)
  PETG_wand_bracket_v6      : keel bracket (x 118-152) with the wand pivot (y axis, x 135) + AS5600 pocket
  STDIN_ov9281_mini, STDIN_pizero2w, STDIN_as5600, STDIN_wand_rod_ski : dimensioned stand-ins (listing dims; mass flagged where unconfirmed)
usage: make_vision_v6.py"""
import os, sys, math, json
SRC = '<repo>/cad/snoopy_1to40_printed/src'
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(HI, 'v6_parts'); sys.path.insert(0, SRC); os.chdir(SRC)
import numpy as np
import cadquery as cq
from cadquery import Vector as V
import geom40 as G, build40 as B
from cadlib import cyl, bx, largest_solid
JP = os.path.join(OUT, 'v6_parts.json'); META = json.load(open(JP))
RHO = dict(PETG=1.27)
HV6 = '<repo>/cad/snoopy_1to40_printed/shop_next/hull_v6_parts/'
H2_ = cq.Shape.importBrep(HV6 + 'H2_battery_avionics_bay.brep'); H1B = cq.Shape.importBrep(HV6 + 'H1b_edf_camera.brep')
def save(nm, sh, material, note, **extra):
    sh = sh.clean(); cq.exporters.export(cq.Workplane().add(sh), os.path.join(OUT, nm + '.step')); sh.exportBrep(os.path.join(OUT, nm + '.brep'))
    c = sh.Center(); bb = sh.BoundingBox()
    META[nm] = dict(material=material, vol_cm3=round(sh.Volume() / 1000, 3), mass_g=round(sh.Volume() / 1000 * RHO.get(material, 1.24), 2) if material else None,
                    centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)], n_solids=len(sh.Solids()), valid=sh.isValid(),
                    bbox=[round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], note=note, **extra)
    print(nm, META[nm], flush=True); json.dump(META, open(JP, 'w'), indent=1)
def rotY(s, deg): return s.rotate(V(0, 0, 0), V(0, 1, 0), deg)

# ---- camera: OV9281 mini board 25 x 24 (Arducam B0411 listing), + ~9 mm lens/holder depth. local: lens axis -x, lens centre (0,0,0)
TILT = 35.0                                   # deg below horizontal, looking forward (-x)
cam_l = bx(-1.5, 7.5, -12.5, 12.5, -12.0, 12.0).fuse(cylx := cq.Solid.makeCylinder(5.5, 6.5, V(-8.0, 0, 0), V(1, 0, 0)))
LENS_X, LENS_Z = 14.0, 108.0                  # lens centre in assembly frame (bow deck z 86 at x 14)
def place(s): return rotY(s, -TILT).translate(V(LENS_X, 0, LENS_Z))
cam = place(cam_l)
save('STDIN_ov9281_mini', cam, None, 'Arducam OV9281 mini board 25x24 mm, lens 150 deg D; placed tilted 35 deg fwd-down, lens centre (14,0,108); mass 3 g UNCONFIRMED')
# direction check
d = rotY(cq.Solid.makeBox(1, 1, 1), -TILT)
# ---- bow saddle: pocket cradle (tilted) + riser to the hull deck
zdk = lambda x: G.deck_z(x)
hold_l = bx(-6.0, 8.8, -14.1, 14.1, -13.6, 13.6).cut(bx(-7.0, 7.8, -12.9, 12.9, -12.4, 12.4)).cut(bx(-7.0, -1.0, -9.0, 9.0, -9.0, 9.0))  # 1.2 mm walls, 0.4 clr pocket + lens window
hold = place(hold_l)
outer = B.hloft_any(0.0, 70.0, 0.0)
zlo = min(zdk(x) for x in np.linspace(10, 44, 20)) - 3.0
pad = bx(12.0, 44.0, -14.0, 14.0, zlo, max(zdk(x) for x in np.linspace(10, 44, 20)) + 2.0)
ribs = None
for sg in (1, -1):                          # side ribs 1.6 mm, from the pad up to the camera holder (aft of the lens)
    r_ = bx(14.0, 40.0, *sorted((sg * 12.5, sg * 14.1)), zlo, LENS_Z + 14.0)
    ribs = r_ if ribs is None else ribs.fuse(r_)
sad = hold.fuse(pad).fuse(ribs).cut(outer.translate(V(0, 0, 0.1))).cut(place(bx(-30, 8.0, -12.9, 12.9, -12.4, 12.4)))   # keep pocket open
sad = largest_solid(sad)
save('PETG_vision_bow_saddle_v6', sad, 'PETG', 'bonded (CA) over the H1a bow x 10-44 (H1a unmodified); holds the OV9281 mini tilted 35 deg fwd-down; velcro/zip through riser')
# ---- Pi Zero 2 W std-in 65 x 30 x 5 (Adafruit 5291 dims), mass 10 g (Adafruit listing)
ZSH = 62.0
pi = bx(252.0 + 4.0, 252.0 + 4.0 + 65.0, -15.0, 15.0, ZSH + 2.0, ZSH + 2.0 + 1.4)    # PCB 1.4 mm on 2 mm standoffs
pi = pi.fuse(bx(252.0 + 4.0 + 8, 252.0 + 4.0 + 32, -6.5, 6.5, ZSH + 3.4, ZSH + 5.0)).fuse(bx(252.0 + 4.0 + 31, 252.0 + 4.0 + 44, -6, 6, ZSH + 3.4, ZSH + 5.0))  # SoC + RAM
save('STDIN_pizero2w', pi, None, 'Raspberry Pi Zero 2 W 65x30x5.3 mm, 10.0 g (Adafruit 5291 listing); CSI connector at the fwd short edge')
sh = bx(252.0, 322.0, -30.0, 30.0, ZSH, ZSH + 2.0).intersect(B.hloft_any(248.0, 326.0, 1.3))
sh = relieve = sh
for h in (H2_,):
    for dv in [(0, 0, 0), (0, .35, 0), (0, -.35, 0), (.35, 0, 0), (-.35, 0, 0)]: sh = sh.cut(h.translate(V(*dv)))
sh = sh.cut(bx(256, 320, -13, 13, ZSH - 1, ZSH + 3).cut(bx(258, 262, -13, 13, ZSH - 1, ZSH + 3).fuse(bx(314, 318, -13, 13, ZSH - 1, ZSH + 3))))  # window between 2 standoff rails
sh = largest_solid(sh)
save('PETG_vision_pi_shelf_v6', sh, 'PETG', 'cross shelf glued to the H2 inner walls (CA), x 252-322 z 62-64, 4 x M2.5 standoff posts not modelled (rails at x 258-262 & 314-318); relieved 0.35 mm to H2')
# ---- wand: pivot axis along y at (WX, 0, WZ); rod trails aft; ski at the end
WX, WZ = 250.0, -13.0       # keel is at z -5.5 here (rocker: +13 mm at x 135), pivot 7.5 mm below it
as5600 = bx(WX - 8.9, WX + 8.9, 8.2, 10.0, WZ - 8.9, WZ + 8.9)
save('STDIN_as5600', as5600, None, 'Adafruit AS5600 STEMMA QT 17.8x17.8 mm approx (listing 6357; dims ~ from product photo/UNCONFIRMED), mass ~1.5 g UNCONFIRMED; conformal coat + potting required')
PHI = 25.0   # drawn angle below horizontal (h_w = 13 + 155 sin(phi) mm: 10 deg = 40 mm, 43.6 deg = 120 mm)
L_ROD = 155.0
rod = cq.Solid.makeCylinder(1.0, L_ROD, V(0, 0, 0), V(1, 0, 0))                         # 2 mm CF rod, pivot at origin, trails +x
ski = bx(L_ROD - 15.0, L_ROD + 15.0, -7.0, 7.0, -1.5, 0.0)                                # 30 x 14 x 1.5 ski plate
hub = cq.Solid.makeCylinder(3.5, 7.0, V(0, -3.0, 0), V(0, 1, 0))
rs = rotY(rod.fuse(ski).fuse(hub), -PHI).translate(V(WX, 0, WZ)) if False else rod.fuse(ski).fuse(hub).rotate(V(0, 0, 0), V(0, 1, 0), PHI).translate(V(WX, 0, WZ))
save('STDIN_wand_rod_ski', rs, None, 'wand: 2 mm CF rod 155 mm + 30x14x1.5 ski + hub with 6x2.5 diametric magnet; shown at 25 deg below horizontal (aft end DOWN); mass 1.9 g est.')
# bracket under the keel (thin: pad conforming to the V-hull + a 12 mm bearing block + a cheek for the AS5600)
ob = B.hloft_any(215.0, 290.0, 0.0)
br = bx(WX - 13.0, WX + 13.0, -8.0, 8.0, WZ - 5.0, -2.0).fuse(bx(WX - 7.0, WX + 7.0, -5.0, 5.0, WZ - 5.0, -4.0)).fuse(bx(WX - 9.4, WX + 9.4, 4.0, 8.0, WZ - 9.4, WZ + 9.4))
br = br.cut(ob.translate(V(0, 0, 0.1)))
br = br.cut(cq.Solid.makeCylinder(3.8, 30, V(WX, -15, WZ), V(0, 1, 0)))                 # shaft bore (hub through)
br = br.cut(bx(WX, WX + 20.0, -1.6, 1.6, WZ - 16.0, WZ + 8.0))                          # 3.2 mm swing notch for the rod (aft of the bore)
br = largest_solid(br)
save('PETG_wand_bracket_v6', br, 'PETG', 'bonded (CA) under the H2 keel x 237-263 across the H1b/H2 joint, pivot 7.5 mm below the keel; 7.6 mm hub bore on y axis at (250,0,-13); AS5600 board on the +y cheek (y 8.2-10); fairing the leading edge recommended')
META['_vision'] = dict(cam_lens=[LENS_X, 0, LENS_Z], tilt_deg=TILT, pi_shelf_z=ZSH, wand_pivot=[WX, 0, WZ], wand_len=L_ROD)
json.dump(META, open(JP, 'w'), indent=1)
