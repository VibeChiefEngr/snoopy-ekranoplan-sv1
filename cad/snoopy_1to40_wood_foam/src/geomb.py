"""Config B (wood/foam) geometry helpers. Reads the v6 geometry module READ-ONLY (no v6 file is written)."""
import sys, os, math
os.environ.setdefault('SNOOPY_WING', 'semi')
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/src')
import geom40 as G                      # noqa: E402
import numpy as np                      # noqa: E402
from shapely.geometry import Polygon, box as sbox   # noqa: E402

TAIL_INC = -2.5                          # v6 regen value (brief); params2 still says -4.0
T_FOAM = 6.0                             # Depron skin
X_NOSE_END = 150.0                       # printed nose cap + EDF channel module ends here (foam aft of it)
Y_ROOT = 49.625                          # v6 wing root face
SPAR_XC = 0.28
SPAR_Y_END = 396.05                      # 8/6 carbon tube end (v6)
HINGE_C = G.TE_CHORD                     # 37.95 mm constant-chord flaps/ailerons

def chord(y): return G.CR + (G.CT - G.CR) * abs(y) / G.SEMI
def xle(y): return G.X_WLE + G.TAN_LE * abs(y)
def clarky(c):
    p = G.af_poly(c)                     # x 0..c, z from 0 (flat bottom)
    return p
def af_z(c, xc):
    """upper/lower surface z of the flat-bottom Clark Y at x/c."""
    x = np.asarray(G.AF_X); yu = np.interp(xc, x, G.AF_YU) * c; yl = np.interp(xc, x, G.AF_YL) * c
    return yl, yu
def tail_c(y): T = G.TAIL; return T['cr'] + (T['ct'] - T['cr']) * abs(y) / (T['b'] / 2)
def tail_xl(y): T = G.TAIL; return T['x_le'] + math.tan(math.radians(T['sweep'])) * abs(y)
def tail_xform(px, pz, y):
    T = G.TAIL; xl = tail_xl(y); a = math.radians(TAIL_INC); ca, sa = math.cos(a), math.sin(a)
    xp = 0.25 * T['cr'] - (xl - T['x_le']); dx = px - xp
    return (xl + xp + dx * ca + pz * sa, y, T['z'] - dx * sa + pz * ca)
def naca10(c):
    p = G.af_poly(c, 'naca0010'); return Polygon([(x, y - 0.05 * c) for x, y in p.exterior.coords])
def fin_at(z):
    F = G.FIN; f = (z - F['z_root']) / (F['z_top'] - F['z_root'])
    return F['x_le_root'] + f * (F['x_le_top'] - F['x_le_root']), F['c_root'] + f * (F['c_top'] - F['c_root'])
def sec(x, inset=0.0):
    return Polygon(G.sec_yz(x, inset=inset, aft=x > G.X_STEP)).buffer(0)
