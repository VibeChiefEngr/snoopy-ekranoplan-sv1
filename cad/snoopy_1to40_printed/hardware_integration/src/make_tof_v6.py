"""v6.3 SECONDARY height sensor: ST VL53L1X / VL53L4CD ToF in the wing-stub bottom void (starboard, x 640, y -40) looking DOWN through a flush 1.2 mm PMMA window cut into the flat wing-bottom skin (z 0..1.2).
Stack (z up from the wing-underside datum): window 0-1.2 | black gasket 0.8 (two apertures + septum) 1.2-2.0 | module chip face down (chip 1.56) 2.0-3.56 | PCB 0.8 3.56-4.36 | PETG frame ledge under the PCB, lid over it.
 H3b_wing_stub_tof_v6 : H3b with the 12.4 x 10.4 window hole    PETG_tof_frame_v6 : frame+lid   PETG_tof_hood_v6 : 2 mm spray lip ahead of the window (outside, glued to the skin)
 STDIN_tof_window, STDIN_tof_gasket, STDIN_tof_module (Pololu 3415/3692 class 12.7 x 17.8 PCB; chip offset along the board is ASSUMED, check the real board)"""
import os, sys, json
SRC = '<repo>/cad/snoopy_1to40_printed/src'
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); OUT = os.path.join(HI, 'v6_parts')
sys.path.insert(0, SRC); os.chdir(SRC)
import cadquery as cq
from cadlib import bx
JP = os.path.join(OUT, 'v6_parts.json'); META = json.load(open(JP)); RHO = dict(PETG=1.27)
TX, TY = 640.0, -40.0            # chip / window centre
BX0 = 636.0                       # board centre x (chip 4 mm toward +x of the board centre), board long axis along x
def box(cx, cy, sx, sy, z0, z1): return bx(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0, z1)
def save(nm, sh, material, note, mass=None):
    cq.exporters.export(sh, f'{OUT}/{nm}.step'); cq.exporters.export(sh, f'{OUT}/{nm}.brep')
    c = sh.Center(); v = sh.Volume() / 1000
    META[nm] = dict(material=material, vol_cm3=round(v, 3), mass_g=mass if mass is not None else (round(v * RHO.get(material, 1.24), 2) if material else None), centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)], note=note, valid=sh.isValid(), n_solids=len(sh.Solids()))
    print(nm, META[nm]['mass_g'], META[nm]['centroid'], META[nm]['valid'], flush=True)
H3b = cq.importers.importStep(HI + '/../shop_next/hull_v6_parts/H3b_wing_stub.step').val()
hull = cq.Workplane('XY').add(H3b).cut(box(TX, TY, 12.4, 10.4, -1.0, 1.25)).val()
save('H3b_wing_stub_tof_v6', hull, 'PETG', 'H3b with a 12.4 x 10.4 window hole through the 1.2 mm flat wing-bottom skin at x 640, y -40 (print file: regenerate STL; print flat as before)', mass=META.get('H3b_wing_stub_tof_v6', {}).get('mass_g'))
win = box(TX, TY, 12.0, 10.0, 0.0, 1.2); save('STDIN_tof_window', win, None, 'cast PMMA (or PC) 12 x 10 x 1.2, flush with the wing bottom, silicone-sealed all round; hydrophobic coating on the outer face', mass=0.2)
gk = cq.Workplane('XY').add(box(TX, TY, 12.0, 10.0, 1.2, 2.0)).cut(box(TX - 0.0, TY - 2.2, 5.5, 3.2, 1.19, 2.01)).cut(box(TX - 0.0, TY + 2.2, 5.5, 3.2, 1.19, 2.01)).val()
save('STDIN_tof_gasket', gk, None, 'black (940 nm opaque) EVA/silicone gasket 0.8 mm: TX and RX apertures with an opaque septum between (ST AN5231)', mass=0.05)
mod = cq.Workplane('XY').add(box(BX0, TY, 17.8, 12.7, 3.56, 4.36)).union(cq.Workplane('XY').add(box(TX, TY, 4.9, 2.5, 2.0, 3.56))).val(); save('STDIN_tof_module', mod, None, 'VL53L1X (Pololu 3415 / Adafruit 3967) or VL53L4CD (Pololu 3692 / Adafruit 5396) carrier, chip face DOWN; chip 4.9 x 2.5 x 1.56 mm; board 17.8 x 12.7 x 0.8; ~0.5 g without header', mass=0.5)
fr = cq.Workplane('XY').add(box(BX0, TY, 20.2, 15.1, 1.2, 5.0)).cut(box(BX0, TY, 18.2, 13.1, 3.56, 5.01)).cut(box(TX, TY, 15.4, 10.6, 1.19, 3.57))
fr = fr.cut(box(BX0 - 4, TY, 8, 3, 4.4, 5.01)).cut(box(BX0 - 10.0, TY, 2.4, 3, 3.56, 5.01)).val()
save('PETG_tof_frame_v6', fr, 'PETG', 'PETG frame glued (epoxy) to the skin inside around the window hole: lower pocket for gasket+chip, ledge under the PCB at z 3.56, upper pocket for the PCB, wire notch; potting/coating over the module after bench cal')
lip = cq.Workplane('XZ').polyline([(TX - 9.5, 0.0), (TX - 6.5, 0.0), (TX - 6.5, -2.0), (TX - 8.3, -2.0)]).close().extrude(8.0, both=True).translate((0, TY, 0)).val()
save('PETG_tof_hood_v6', lip, 'PETG', 'outside spray lip 2 mm tall x 3 x 16, chamfered at the bow side, 8 mm ahead of the window centre, glued to the skin; open at the sides and aft, no pockets (it drains)')
META['_tof'] = dict(window=[TX, TY], z_window=[0.0, 1.2], chip_z=[2.0, 3.56], board_cx=BX0)
json.dump(META, open(JP, 'w'), indent=1)
# interference check vs the hull part
H = cq.Workplane('XY').add(hull)
for nm in ('PETG_tof_frame_v6', 'STDIN_tof_module', 'STDIN_tof_gasket', 'STDIN_tof_window'):
    s = cq.importers.importStep(f'{OUT}/{nm}.step').val(); print('overlap with hull', nm, round(hull.intersect(s).Volume(), 3), 'mm3')
