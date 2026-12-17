"""New printed parts / modified-part variants for the hardware integration (new files only; nothing upstream is touched).
  BALLAST_POD_nose      : PETG pod for 10-35 g nose ballast, glued into the (already printed) H1a through its open aft end
  BALLAST_POD_cap       : press-fit cap
  T0c_nacelle_cr2805    : nacelle with the firewall opened for the real Himax CR2805 (dia-30 rotor bore, 4 x 2.2 on BC 37, 45 deg)
  TAILKIT_*             : tail-incidence shim kit (0.5 mm PETG washers, rocker pivot pin)
Frame: assembly (x aft from bow, z up from the wing-underside datum)."""
import os, sys, math, json
SRC = '<repo>/cad/snoopy_1to40_printed/src'
ROOT = '<repo>/cad/snoopy_1to40_printed'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'new_parts')
sys.path.insert(0, SRC); os.chdir(SRC)
import cadquery as cq
from cadquery import Vector as V
import geom40 as G
import build40 as B
META = {}
def save(nm, sh, material, note):
    cq.exporters.export(cq.Workplane().add(sh), os.path.join(OUT, nm + '.step'))
    c = sh.Center(); bb = sh.BoundingBox()
    rho = dict(PETG=1.27, LWPLA=0.62, PLA=1.24)[material]
    META[nm] = dict(material=material, vol_cm3=round(sh.Volume() / 1000, 3), mass_g=round(sh.Volume() / 1000 * rho, 2),
                    centroid=[round(c.x, 1), round(c.y, 1), round(c.z, 1)], bbox=[round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], note=note)
    print(nm, META[nm], flush=True)
def cylx(x0, x1, r, y=0, z=0): return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))

# ---------------- nose ballast pod: OD 24 / ID 21, x 46..78 (2 mm short of the H1a/H1b joint face at x=80), axis z=70
XP0, XP1, ZP, RO, RI = 46.0, 78.0, 70.0, 12.0, 10.5
pod = cylx(XP0, XP1, RO, z=ZP).cut(cylx(XP0 + 1.6, XP1 + 1, RI, z=ZP))
# keel web (1.6 mm) from the pod down to the hull V, trimmed to the inside of the 1.2 mm H1a skin; glue line on the skin
void = B.hloft_any(0.6, 81.0, 1.2)
web = cq.Solid.makeBox(XP1 - XP0 - 6, 1.6, ZP - RO + 1 - 50.3, V(XP0 + 3, -0.8, 50.3))   # sits on the H1a keel fill (top z ~50)
web = web.intersect(void).cut(cylx(XP0, XP1, RI, z=ZP))
pod = pod.fuse(web).clean()
cap = cylx(XP1 - 3.0, XP1, RI - 0.1, z=ZP).fuse(cylx(XP1, XP1 + 1.2, RO, z=ZP)).cut(cylx(XP1 - 4, XP1 + 2, 1.5, z=ZP))   # 3 mm vent / fill hole
v_in = math.pi * RI ** 2 * (XP1 - 3.0 - (XP0 + 1.6)) / 1000
save('BALLAST_POD_nose', pod, 'PETG', f'inner volume {v_in:.2f} cm3: holds 35 g as lead (3.1 cm3) or steel shot+epoxy (~7.4 cm3)')
save('BALLAST_POD_cap', cap, 'PETG', 'press fit + CA, 3 mm fill hole for shot')

# ---------------- nacelle with the real contra mount
N = G.NAC; za = N['axis_z']
nac = cq.importers.importStep(os.path.join(ROOT, 'exports_semi', 'step', 'snoopy_1to40_printed_semi_T0c_nacelle.step')).val()
nac2 = nac.cut(cylx(N['x0'] - 1, N['x0'] + 4, 15.0, z=za))
for k in range(4):
    a = math.radians(45 + 90 * k)
    nac2 = nac2.cut(cylx(N['x0'] - 1, N['x0'] + 4, 1.1, y=18.5 * math.cos(a), z=za + 18.5 * math.sin(a)))
# re-close the firewall ring for the screw bosses: 4 bosses (r 3) behind the firewall at the holes, 6 mm long, M2 self-tap 1.6
for k in range(4):
    a = math.radians(45 + 90 * k); yy, zz = 18.5 * math.cos(a) * 0.93, za + 18.5 * math.sin(a) * 0.93
    b = cylx(N['x0'] + 3, N['x0'] + 9, 2.6, y=18.5 * math.cos(a), z=za + 18.5 * math.sin(a)).intersect(cylx(N['x0'], N['x0'] + 10, N['r'] - 0.5, z=za))
    nac2 = nac2.fuse(b).cut(cylx(N['x0'] - 1, N['x0'] + 10, 0.8, y=18.5 * math.cos(a), z=za + 18.5 * math.sin(a)))
nac2 = nac2.clean()
save('T0c_nacelle_cr2805', nac2, 'LWPLA', 'firewall bore dia 30 (rear rotor 27.8 + 1.1 radial), 4 x M2 on BC 37 at 45 deg, 4 bosses dia 5.2 x 6')

# ---------------- tail incidence kit: pivot is the existing front P4 fin-top pin; rear P3 pin -> M3 screw + 0.5 mm shim washers
xl, c = B.fin_x(B.Z_FIN_SPLIT)
xf, xr = xl + 0.22 * c, xl + 0.55 * c
arm = xr - xf
w = cq.Solid.makeCylinder(5.0, 0.5, V(xr, 0, B.Z_FIN_SPLIT), V(0, 0, 1)).cut(cq.Solid.makeCylinder(1.7, 2, V(xr, 0, B.Z_FIN_SPLIT - 1), V(0, 0, 1)))
save('TAILKIT_shim_washer_0p5', w, 'PETG', f'0.5 mm = {math.degrees(math.atan(0.5 / arm)):.3f} deg at the {arm:.1f} mm arm; nominal stack 4 (2.0 mm), range 0..8 = +/-{math.degrees(math.atan(2.0 / arm)):.2f} deg')
META['_tailkit'] = dict(x_pivot=xf, x_screw=xr, z_split=B.Z_FIN_SPLIT, arm=arm)
json.dump(META, open(os.path.join(OUT, 'new_parts.json'), 'w'), indent=1)
print('NEWPARTS DONE')
