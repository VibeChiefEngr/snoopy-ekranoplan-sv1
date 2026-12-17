"""v6.2 PRIMARY height sensor: expendable, waterproof, contactless Moth-style wand on the PORT FLOAT REAR ("butt sensor", build_plan G6 / BOM 1.11 1.12 1.20 1.25 2.20 2.21 2.23, parts wand_pod/wand_hub/wand_skid),
scaled 1:30 -> 1:40 (rod 190 -> 150 mm, 1/8 in -> 3/32 in CF).  New files only -> v6_parts/*.step + v6_parts.json (keys WAND_*).
 PETG_wand_pod_v6   : sealed pod on the outer face of FLb (float tail, y 520..533.6): dry cavity for the AS5600 board (potted), 1.2 mm front wall, C-arm + plate holding the 3 mm SS pin
 PETG_wand_hub_v6   : hub on the pin, diametric magnet pocket facing the pod wall, rod boss with a magnetic break-away socket (the fuse)
 PETG_wand_cap_v6   : expendable rod cap (6 mm plug, rod glued in); PETG_wand_skid_v6 : expendable skid (UHMW tape)
 STDIN_wand_rod, STDIN_wand_pin, STDIN_as5600_wall : stand-ins.  Drawn at PHI=25 deg.  usage: make_wand_v6.py [phi=25]"""
import os, sys, json, math
SRC = '<repo>/cad/snoopy_1to40_printed/src'
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(HI, 'v6_parts'); sys.path.insert(0, SRC); os.chdir(SRC)
import cadquery as cq
from cadquery import Vector as V
from cadlib import bx, largest_solid
args = dict(a.split('=') for a in sys.argv[1:] if '=' in a); PHI = float(args.get('phi', 25.0))
JP = os.path.join(OUT, 'v6_parts.json'); META = json.load(open(JP))
RHO = dict(PETG=1.27)
EX = os.path.join(HI, '..', 'exports_semi', 'step', 'snoopy_1to40_printed_semi_')
flt = cq.importers.importStep(EX + 'FLb_float_tail.step').val()
PX, PZ = 745.0, 18.0          # pivot axis (along y), 18 mm above the wing datum; float bottom -21.8, top ~26
POD_LO, POD_HI = PZ - 12.5, PZ + 12.5
YF = 539.5                    # pod front (hub side) face
HUB_Y0, HUB_Y1 = 539.8, 548.2; YM = 0.5 * (HUB_Y0 + HUB_Y1)
Y_PL0 = HUB_Y1 + 0.3; Y_PL1 = Y_PL0 + 2.5
L_ROD = 220.0                 # pivot -> ski centre: h_w = L sin(phi+pitch) - 18 mm  (phi 3 deg at h=-6, 50 deg at h=150, 59 deg at h=170)
def save(nm, sh, material, note, **kw):
    sh = sh.clean(); cq.exporters.export(cq.Workplane().add(sh), os.path.join(OUT, nm + '.step')); sh.exportBrep(os.path.join(OUT, nm + '.brep'))
    c = sh.Center(); bb = sh.BoundingBox()
    META[nm] = dict(material=material, vol_cm3=round(sh.Volume() / 1000, 3), mass_g=round(sh.Volume() / 1000 * RHO.get(material, 1.24), 2) if material else None,
                    centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)], n_solids=len(sh.Solids()), valid=sh.isValid(),
                    bbox=[round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], note=note, **kw)
    print(nm, META[nm]['mass_g'], META[nm]['centroid'], META[nm]['valid'], META[nm]['n_solids'], flush=True); json.dump(META, open(JP, 'w'), indent=1)
def cyl_y(y0, y1, r, x=PX, z=PZ): return cq.Solid.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def rot(s, phi):   # rotate a moving part about the pivot axis (y) by phi: rod drawn at +phi below horizontal, trailing aft (+x)
    return s.rotate(V(PX, 0, PZ), V(PX, 1, PZ), phi)       # +angle about +y takes +x toward -z (down)  [verified by bbox below]
# ---------------- pod (static) ----------------
pod = bx(PX - 12.0, PX + 12.0, 528.0, YF, POD_LO, POD_HI)
pod = pod.cut(flt.translate(V(0, 0.1, 0)))
cav = bx(PX - 9.9, PX + 9.9, 533.0, YF - 1.2, PZ - 9.9, POD_HI + 5)                       # AS5600 board 17.8 sq + 2 mm; open at the top (insert, then pot with 832C)
pod = pod.cut(cav)
arm = bx(PX - 6.0, PX + 6.0, YF - 2.0, Y_PL1, PZ + 8.0, POD_HI)                       # C-arm over the hub (1 mm above hub r 7)
plate = bx(PX - 3.5, PX + 3.5, Y_PL0, Y_PL1, PZ - 3.5, POD_HI)                          # plate carrying the 3 mm pin
pod = pod.fuse(arm).fuse(plate).cut(cyl_y(HUB_Y0 + 3.6, Y_PL1 + 0.5, 1.5))                       # pin bore (pin pressed in; plate end)
pod = pod.cut(bx(PX - 2.0, PX + 2.0, 533.6, 537.5, POD_HI - 0.1, POD_HI + 7))                         # cable exit notch at the top, filled with epoxy; (45 deg shed roof not modelled)
pod = largest_solid(pod)
save('PETG_wand_pod_v6', pod, 'PETG', 'PETG 4 perimeters 100% (watertight), bonded to FLb outer face with epoxy; dry cavity y 533.0-538.3 for the AS5600, open at top, potted (MG 832C) and sealed; 1.2 mm wall to the hub magnet; C-arm and plate hold the 3 mm SS pin')
# ---------------- hub (moving) ----------------
hub = cyl_y(HUB_Y0, HUB_Y1, 7.0)
hub = hub.cut(cyl_y(HUB_Y0 - 0.1, HUB_Y0 + 2.6, 3.1))                              # diametric magnet pocket 6.1 x 2.6 (magnet 6 x 2.5), faces the pod wall (0.3 mm)
hub = hub.cut(bx(PX - 0.5, PX + 0.5, HUB_Y0 - 0.1, HUB_Y0 + 2.6, PZ - 8.0, PZ - 3.0))   # 1 mm drain notch from the pocket to the rim (no trapped water)
hub = hub.cut(cyl_y(HUB_Y0 + 3.4, HUB_Y1 + 0.1, 1.6))                             # pin bore 3.2 from the outer face
boss = cq.Solid.makeCylinder(4.2, 10.0, V(PX + 5.0, YM, PZ), V(1, 0, 0))             # rod boss (drawn along +x = phi 0, aft)
boss = boss.cut(cq.Solid.makeCylinder(3.1, 3.6, V(PX + 11.4, YM, PZ), V(1, 0, 0)))  # 6.2 x 3.6 magnetic socket (6 x 3 magnet + shim)
boss = boss.cut(cq.Solid.makeCylinder(0.8, 6.0, V(PX + 10.0, YM, PZ - 2.0), V(0, 0, 1)).translate(V(0, 0, -4.0)))   # 1.6 drain hole through the socket floor, bottom side
hubm = hub.fuse(boss)
hub_d = rot(hubm, PHI)
save('PETG_wand_hub_v6', hub_d, 'PETG', f'hub 14 x 6 on the 3 mm SS pin; diametric magnet pocket faces the pod wall; rod boss with a magnetic break-away socket (shim sets the fuse force); drawn at phi {PHI} deg')
# ---------------- cap, rod, skid (expendable) ----------------
cap = cq.Solid.makeCylinder(3.0, 3.4, V(PX + 11.5, YM, PZ), V(1, 0, 0)).fuse(cq.Solid.makeCylinder(4.0, 4.0, V(PX + 14.9, YM, PZ), V(1, 0, 0)))
cap = cap.cut(cq.Solid.makeCylinder(1.25, 4.0, V(PX + 14.9 + 0.01, YM, PZ), V(1, 0, 0)))   # rod bore 2.5 (rod 2.38 glued/pressed)
save('PETG_wand_cap_v6', rot(cap, PHI), 'PETG', 'expendable rod cap: 6 mm plug (holds a 6 x 1 steel disc at the plug face, fuse partner of the hub magnet), rod glued into the 2.5 mm bore')
rod = cq.Solid.makeCylinder(1.19, L_ROD - 18.9, V(PX + 18.9, YM, PZ), V(1, 0, 0))     # 3/32 in (2.38) CF rod
skid = bx(PX + L_ROD - 7.0, PX + L_ROD + 7.0, YM - 6.0, YM + 6.0, PZ - 3.0, PZ - 1.2)
skid = skid.fuse(cq.Solid.makeBox(8.0, 2.4, 3.2, V(PX + L_ROD - 4.0, YM - 1.2, PZ - 1.2)))     # post to the rod
skid_d = rot(skid, PHI)
# keep the skid plate level: undo the tilt about the skid centre
tip = V(PX + L_ROD * math.cos(math.radians(PHI)), YM, PZ - L_ROD * math.sin(math.radians(PHI)))
skid_lvl = skid.rotate(V(PX + L_ROD, YM, PZ), V(PX + L_ROD, YM + 1, PZ), 0).translate(V(0, 0, 0))
skid_lvl = skid_lvl.translate(V(tip.x - (PX + L_ROD), 0, tip.z - PZ))
save('PETG_wand_skid_v6', skid_lvl, 'PETG', 'expendable skid 14 x 12 x 1.8 + post (UHMW tape 0.25 mm on the underside), level to the water at every angle in the model (real skid hangs on a 2 mm pin hinge or is bent 25 deg, tune on the bench)')
save('STDIN_wand_rod', rot(rod, PHI), None, f'3/32 in carbon rod, 131 mm, glued into the cap; drawn at phi {PHI}')
pin = cyl_y(HUB_Y0 + 3.6, Y_PL1, 1.5)
save('STDIN_wand_pin', pin, None, '3 mm stainless dowel (BOM 1.12), 8.9 mm of it used; pressed into the pod plate, hub rotates on it')
asw = bx(PX - 8.9, PX + 8.9, 536.2, 538.2, PZ - 8.9, PZ + 8.9)
save('STDIN_as5600_wall', asw, None, 'Adafruit AS5600 STEMMA QT 6357 stand-in (17.8 sq, UNCONFIRMED dims), chip centre on the pivot axis, 1.6 mm behind the hub magnet face (0.1 + 1.2 wall + 0.3 clearance), die ~0.5 mm below the package top: ~2.1 mm magnet-to-die')
mag = cyl_y(HUB_Y0, HUB_Y0 + 2.5, 3.0)
save('STDIN_wand_magnet', mag, None, 'diametric NdFeB 6 x 2.5 mm (K&J D42DIA class / BOM 2.20) in the hub pocket')
META['_wand'] = dict(pivot=[PX, PZ], y_hub=YM, L=L_ROD, phi_drawn=PHI, wall=1.2, gap_chip_mm=2.1)
json.dump(META, open(JP, 'w'), indent=1)
