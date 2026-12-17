"""Dimensioned CadQuery stand-ins for onboard hardware with no downloadable vendor STEP.
Every dimension comes from the datasheet/listing cited in vendor_parts.csv; ASSUMED values are marked.
Local frames are documented per part (all mm). Output: ../vendor_step/modeled/*.step"""
import os, math, json
import cadquery as cq
from cadquery import Vector as V
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vendor_step', 'modeled')
os.makedirs(OUT, exist_ok=True)
META = {}

def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def cylx(x0, x1, r, y=0, z=0):
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
def cylz(z0, z1, r, x=0, y=0):
    return cq.Solid.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))
def cyly(y0, y1, r, x=0, z=0):
    return cq.Solid.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def rbox(lx, ly, lz, r):
    """box centered in x,y, bottom at z=0, vertical edges filleted"""
    return cq.Workplane().box(lx, ly, lz, centered=(True, True, False)).edges('|Z').fillet(r).val()
def save(name, shp, **meta):
    p = os.path.join(OUT, name + '.step')
    cq.exporters.export(cq.Workplane().add(shp), p)
    bb = shp.BoundingBox()
    META[name] = dict(meta, bbox=[round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)], volume_mm3=round(shp.Volume(), 1))
    print(name, META[name], flush=True)

# 1. AEO RC Power-X 30 mm EDF, M1306-8000Kv, 11 blades. Frame: axis = +x (intake face x=0 -> exhaust x=L), axis on y=z=0.
#    ID 30 / OD 32 (turbines-rc listing); intake lip OD 40 NOT fitted (the printed channel is the intake). Length 40 ASSUMED (no drawing).
L = 40.0
edf = cylx(0, L, 16.0).cut(cylx(-1, L + 1, 15.0))                       # 1.0 mm shroud
edf = edf.fuse(cylx(4, 10, 6.0)).fuse(cylx(10, 36, 8.0))                # spinner/rotor hub + M1306 can (dia 16 ASSUMED)
for k in range(3):                                                       # 3 stator struts
    a = math.radians(90 + 120 * k)
    edf = edf.fuse(box(26, 32, -0.75, 0.75, 7.5, 15.2).rotate(V(0, 0, 0), V(1, 0, 0), math.degrees(a) - 90))
edf = edf.fuse(cylx(36, L + 18, 1.6, y=0, z=0))                          # lead bundle stub (3 x 18 AWG) leaving the tail cone
save('aeo_powerx_30mm_edf', edf.clean(), mass_g=25.8)
save('aeo_powerx_30mm_edf_envelope', cylx(0, L, 16.0), mass_g=25.8)

# 2. Himax CR2805-1430 contra (Himax dimension drawing). Frame: shaft points -x (forward), mounting flange FRONT face at x=0,
#    flange 1.3 thick (x 0..1.3), front rotor x -15.2..0 (dia 27.8), rear rotor x 1.3..16.7, rear boss dia 7 to 18.2,
#    outer prop tube M8x0.5 x 12 ahead of the front can, inner shaft 3.175 to 10.6 beyond the tube. Ears: 4 on a dia-37 bolt circle, tip dia 41.7.
c = cylx(-15.2, 0, 13.9).fuse(cylx(1.3, 16.7, 13.9)).fuse(cylx(16.7, 18.2, 3.5))
fl = cylx(0, 1.3, 15.5)
for k in range(4):
    a = math.radians(90 * k)
    yy, zz = 18.5 * math.cos(a), 18.5 * math.sin(a)
    ear = cylx(0, 1.3, 2.35, y=yy, z=zz).fuse(box(0, 1.3, -2.35, 2.35, 0, 18.5).rotate(V(0, 0, 0), V(1, 0, 0), math.degrees(a) - 90))
    fl = fl.fuse(ear).cut(cylx(-1, 3, 1.1, y=yy, z=zz))
c = c.fuse(fl).fuse(cylx(-27.2, -15.2, 4.0)).fuse(cylx(-37.8, -27.2, 1.5875))
save('himax_cr2805_contra', c.clean(), mass_g=62.8)
# props: swept discs (APC 6x4E/6x4EP: D 152.4, hub dia 12.7 x 6.35 thick, 5.1 g each; apcprop.com). Disc 6 mm thick = blade swept envelope.
for nm, D, m in (('apc_6x4E_disc', 152.4, 5.1), ('apc_7x5E_disc', 177.8, 7.4)):
    save(nm, cylx(-3.0, 3.0, D / 2).fuse(cylx(-3.175, 3.175, 6.35)), mass_g=m)

# 3. LiPo packs (CNHL listings, +/-1-5 mm). Frame: x along the pack (leads exit at x=0 face -> -x), centered y, bottom z=0.
for nm, Lp, W, H, m in (('cnhl_black_3s1300_100c', 78, 35, 28, 125.0), ('cnhl_ministar_3s1000_100c', 62, 29, 28, 98.0)):
    b = rbox(Lp, W, H, 3.0).translate(V(Lp / 2, 0, 0))
    b = b.fuse(cylx(-14, 0, 2.6, y=-6, z=H / 2)).fuse(cylx(-14, 0, 2.6, y=6, z=H / 2))      # 12/14 AWG leads (stub)
    b = b.fuse(box(-30, -14, -8.1, 8.1, H / 2 - 4.1, H / 2 + 4.1))                          # XT60 plug body 16 x 8.2 x 16 (on the lead)
    save(nm, b.clean(), mass_g=m)

# 4. SpeedyBee BLS 35A Mini Ver.2 4-in-1 ESC: 35 x 35 x 5.5, 20x20 holes dia 3.5, 7.2 g (+470 uF 35 V cap ~2 g on leads).
#    Frame: centered x,y, PCB bottom z=0.
e = box(-17.5, 17.5, -17.5, 17.5, 0, 1.6).fuse(box(-15, 15, -15, 15, 1.6, 5.5))
for sx in (-10, 10):
    for sy in (-10, 10):
        e = e.cut(cylz(-1, 7, 1.75, x=sx, y=sy))
cap = cylx(0, 16, 5.0, y=0, z=5.0).translate(V(-17.5 - 16 - 4, 8, 0))  # cap on 4 mm leads off the -x (battery) edge
save('speedybee_bls35a_mini_v2_esc', e.clean(), mass_g=7.2)
save('esc_470uF_35V_cap', cap, mass_g=2.0)

# 5. SpeedyBee F405 WING MINI (FC + PDB stack + wireless USB board): 37 x 26 x 14, 19 g (ardupilot.org / manual). 20x20 M2.
f = box(-18.5, 18.5, -13, 13, 0, 1.6).fuse(box(-18.5, 18.5, -13, 13, 1.6, 12.4)).fuse(box(-18.5, 18.5, -13, 13, 12.4, 14))
f = f.fuse(box(18.5, 21.5, -4.5, 4.5, 4, 7.2))                          # USB-C / JST-GH connectors overhang (ASSUMED 3 mm)
save('speedybee_f405_wing_mini', f.clean(), mass_g=19.0)

# 6. Hobbywing UBEC-5A (2-8S, 5/6/7.4 V): 50 x 17 x 10, 21 g (hobbywing.com). Frame: centered x,y, bottom z=0.
save('hobbywing_ubec_5a', rbox(50, 17, 10, 1.5).fuse(cylx(25, 37, 1.5, z=5)).fuse(cylx(-37, -25, 1.5, z=5)), mass_g=21.0)

# 7. RadioMaster RP1 Ver.2: 13 x 11 x 3, 2.2 g incl. 65 mm T antenna (radiomasterrc.com). Frame: centered, bottom z=0.
r = box(-6.5, 6.5, -5.5, 5.5, 0, 3.0).fuse(cylx(6.5, 6.5 + 65, 0.6, z=1.5)).fuse(box(6.5 + 45, 6.5 + 65, -0.5, 0.5, 0.5, 2.5))
save('radiomaster_rp1_v2_rx', r.clean(), mass_g=2.2)

# 8. RunCam Thumb Pro (4K): 54 x 25.5 x 21, 16 g (RunCam manual) + microSD 0.5 g. Frame: lens forward at -x, centered y, bottom z=0.
cam = rbox(54, 25.5, 21, 2.5).fuse(cylx(-27 - 6, -27, 7.0, z=10.5))      # lens barrel dia 14 x 6 ASSUMED
save('runcam_thumb_pro_4k', cam.clean(), mass_g=16.5)

# 9. EMAX ES08MA II (12 g): case 23.0 x 11.5, 20.5 tall to the gear top, tabs 32.5 overall x 1.6 at 15.5 above the bottom,
#    holes 27.8 apart dia 2.0, output spline dia 4.8 x 3.5 (total 24.0), shaft 5.75 from the -x end (centre of the 11.5 width).
#    Frame: case bottom z=0, centered y, case x -11.5..11.5, shaft at x = -11.5+5.75 = -5.75. Horn: 1-arm 15 mm x 4 x 1.5 at z 24..25.5.
s = box(-11.5, 11.5, -5.75, 5.75, 0, 20.5).fuse(box(-16.25, 16.25, -5.75, 5.75, 15.5, 17.1))
for hx in (-13.9, 13.9):
    s = s.cut(cylz(14, 18, 1.0, x=hx))
s = s.fuse(cylz(20.5, 24.0, 2.4, x=-5.75)).fuse(cylz(17.1, 20.5, 5.75, x=-5.75))
s = s.fuse(cylx(11.5, 30, 1.0, z=4.0))                                   # lead stub
save('emax_es08ma2_servo', s.clean(), mass_g=12.9, note='modeled from listing dims (23x11.5x24, 32.5 tab span), +/-0.5 mm')
horn = cylz(24.0, 25.6, 3.5, x=-5.75).fuse(box(-5.75, -5.75 + 15, -2, 2, 24.0, 25.6))
save('emax_servo_horn_1arm15', horn.clean(), mass_g=0.5)
horn2 = cylz(24.0, 25.6, 3.5, x=-5.75).fuse(box(-5.75 - 12, -5.75 + 12, -2, 2, 24.0, 25.6))
save('emax_servo_horn_2arm12', horn2.clean(), mass_g=0.6)

import json
json.dump(META, open(os.path.join(OUT, 'standins_meta.json'), 'w'), indent=1)
print('STANDINS DONE')
