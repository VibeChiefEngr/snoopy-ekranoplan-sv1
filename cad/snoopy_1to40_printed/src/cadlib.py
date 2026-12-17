"""Rev A CAD helpers (CadQuery/OCC)."""
import math
import numpy as np
import cadquery as cq
from cadquery import Vector as V
from shapely.geometry import Polygon, box as sbox
from shapely import affinity

def wire3(pts):
    return cq.Wire.makePolygon([V(*p) for p in pts], close=True)

def loft(wires, ruled=False):
    return cq.Solid.makeLoft(wires, ruled)

def bx(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def cyl(p0, p1, r):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = float(np.linalg.norm(d))
    return cq.Solid.makeCylinder(r, L, V(*p0), V(*(d / L)))

def tube(p0, p1, ro, ri):
    return cyl(p0, p1, ro).cut(cyl(p0, p1, ri))

def sphere(c, r):
    return cq.Solid.makeSphere(r, V(*c), angleDegrees1=-90, angleDegrees2=90)

def fuse_all(lst):
    lst = [s for s in lst if s is not None]
    out = lst[0]
    for s in lst[1:]:
        out = out.fuse(s)
    return out.clean()

def largest_solid(shape):
    sols = shape.Solids()
    return max(sols, key=lambda s: s.Volume()) if sols else shape

def resample(poly, n):
    """poly (shapely) -> n points by arc length, CCW, starting at the vertex nearest (xmax, ymin)."""
    if poly.geom_type == 'MultiPolygon':
        poly = max(poly.geoms, key=lambda g: g.area)
    from shapely.geometry.polygon import orient
    poly = orient(poly, 1.0)
    c = np.array(poly.exterior.coords)[:-1]
    xmax, ymin = c[:, 0].max(), c[:, 1].min()
    k = int(np.argmin((c[:, 0] - xmax) ** 2 + 0.25 * (c[:, 1] - ymin) ** 2))
    c = np.roll(c, -k, axis=0); c = np.vstack([c, c[:1]])
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = np.linspace(0, seg[-1], n, endpoint=False)
    return np.c_[np.interp(s, seg, c[:, 0]), np.interp(s, seg, c[:, 1])]

def section_wire_xz(pts2, x0, y, z0, inc_deg=0.0, xpivot=0.0):
    """2-D (x,z) section at span station y (wing / tailplane), optional incidence (deg, + = LE up) about local xpivot."""
    a = math.radians(inc_deg); ca, sa = math.cos(a), math.sin(a)
    out = []
    for (px, pz) in pts2:
        dx = px - xpivot
        out.append((x0 + xpivot + dx * ca + pz * sa, y, z0 - dx * sa + pz * ca))
    return wire3(out)

def section_wire_xy(pts2, x0, y0, z):
    """2-D (x, y-thickness) section at height z (fin)."""
    return wire3([(x0 + px, y0 + py, z) for (px, py) in pts2])
