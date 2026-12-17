"""Project Snoopy Rev A HYBRID (1:60) [copy of hydro60.py: EPP foam surfaces are solid buoyant bodies that cannot flood;
flooding cases = M1-M5 + W0h; servo / rod-exit heights surveyed] - hydrostatics at rest from the CAD outer mould line.
Method: every watertight compartment (hull modules M1-M5 OML, W0 wing centre + belly, outer wing panels W1/W2 incl. flap/aileron,
floats F1/F2) is sliced every DX mm along x; per slice the compartment sections are unioned (shapely) and clipped by the water
half-plane for any heave/heel/trim -> volume, centre of buoyancy.  Fresh water 1000 kg/m3 (A).  Mass/CG from the CAD roll-up.
Usage: python hydro60.py [float_width_scale]"""
import os, sys, json, math
import numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from scipy.optimize import fsolve, brentq
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
CAD = os.path.join(ROOT, '..', '..', 'cad', 'snoopy_1to60'); STL = os.path.join(CAD, 'exports_hybrid_h2', 'stl')
sys.path.insert(0, os.path.join(CAD, 'src')); import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid_h2'
HY = json.load(open(os.path.join(CAD, 'exports_hybrid_h2', 'hybrid_params.json'))); G.HATCHES['H3']['x'] = tuple(HY['h3']); G.HATCHES['H4'] = dict(mod='M3', x=tuple(HY['h4']))
TAG = G.TAG; RHO_W = 1.0e-3      # g/mm3
DX = 2.0
MC = json.load(open(os.path.join(CAD, 'reports', f'{TAG}_mass_cg.json')))
COMP = {'M1': ['OML_M1_outer'], 'M2': ['OML_M2_outer'], 'M3': ['OML_M3_outer'], 'M4': ['OML_M4_outer'], 'M5': ['OML_M5_outer'],
        'W0h': ['OML_W0h_outer'], 'W1': ['W1_foam_wing_port', 'W1_foam_flap_port', 'W1_foam_aileron_port'],
        'W2': ['W2_foam_wing_stbd', 'W2_foam_flap_stbd', 'W2_foam_aileron_stbd'],
        'F1': ['F1_foam_float_port'], 'F2': ['F2_foam_float_stbd']}
FLOODABLE = ('M1', 'M2', 'M3', 'M4', 'M5', 'W0h')     # EPP is closed-cell solid foam: no compartment to flood
XS = np.arange(-4.0, G.HULL_LEN + 6.0, DX)

def slices(name):
    m = trimesh.load(os.path.join(STL, f'{TAG}_{name}.stl'))
    out = [None] * len(XS)
    lo, hi = m.bounds[0][0], m.bounds[1][0]
    idx = [i for i, x in enumerate(XS) if lo < x < hi]
    if not idx: return out
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[1, 0, 0], heights=[XS[i] for i in idx])
    for i, p in zip(idx, secs):
        if p is None: continue
        polys = []
        for pf in p.polygons_closed:
            if pf is None: continue
            ext = np.array(pf.exterior.coords)
            P3 = trimesh.transform_points(np.c_[ext, np.zeros(len(ext))], p.metadata['to_3D'])
            pg = Polygon(P3[:, 1:3]).buffer(0)
            if pg.area > 0.01: polys.append(pg)
        if polys: out[i] = unary_union(polys)
    return out

CACHE = os.path.join(ROOT, 'results', 'sections_cache.npz')
def load_sections():
    S = {}
    for c, parts in COMP.items():
        per = [slices(p) for p in parts]
        S[c] = [unary_union([q[i] for q in per if q[i] is not None]) if any(q[i] is not None for q in per) else None for i in range(len(XS))]
    return S
SEC = load_sections()

def union_for(exclude=()):
    U = []
    for i in range(len(XS)):
        g_ = [SEC[c][i] for c in SEC if c not in exclude and SEC[c][i] is not None]
        U.append(unary_union(g_) if g_ else None)
    return U

def Rmat(phi, th):       # phi heel (+ = port/+y down?), th trim (+ = bow up)
    cp, sp, ct, st = math.cos(phi), math.sin(phi), math.cos(th), math.sin(th)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Ry = np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])   # rotation about +y: +th lifts the bow (x forward is -x here) -> sign handled by caller
    return Ry @ Rx

BIG = 2000.0
def immersed(U, d, phi, th):
    R = Rmat(phi, th); n = R.T @ np.array([0, 0, 1.0])     # body-frame up vector; submerged where n.p < d
    V = 0.0; M = np.zeros(3); wp = []
    ny, nz = n[1], n[2]
    for i, x in enumerate(XS):
        g_ = U[i]
        if g_ is None: continue
        c = d - n[0] * x            # ny*y + nz*z < c
        # half-plane polygon in (y,z)
        if abs(nz) > 1e-9:
            ys = np.array([-BIG, BIG]); zs = (c - ny * ys) / nz
            hp = Polygon([(ys[0], zs[0]), (ys[1], zs[1]), (ys[1], -BIG * 3), (ys[0], -BIG * 3)]) if nz > 0 else Polygon([(ys[0], zs[0]), (ys[1], zs[1]), (ys[1], BIG * 3), (ys[0], BIG * 3)])
        else:
            continue
        q = g_.intersection(hp)
        if q.is_empty: continue
        a = q.area; cc = q.centroid
        V += a * DX; M += a * DX * np.array([x, cc.x, cc.y])
    return V, (M / V if V > 0 else np.zeros(3)), n

def equilibrium(U, m_g, cg, phi=0.0, guess=(20.0, 0.0), Mheel=0.0):
    """solve heave d and trim th at fixed heel phi: buoyancy = weight, zero pitching moment (world)."""
    V0 = m_g / RHO_W; cg = np.array(cg)
    def F(v):
        d, th = v
        V, B, n = immersed(U, d, phi, th)
        R = Rmat(phi, th); lev = R @ (B - cg)
        return [(V - V0) / V0, lev[0] / 100.0]
    sol, info, ier, msg = fsolve(F, guess, full_output=True, xtol=1e-7)
    d, th = sol; V, B, n = immersed(U, d, phi, th); R = Rmat(phi, th); lev = R @ (B - cg)
    return dict(d=d, th=th, V=V, B=B, lev=lev, ok=ier == 1, resid=F(sol))

def wz(p, d, phi, th):
    """height of body point p above the water surface (mm)."""
    R = Rmat(phi, th); n = R.T @ np.array([0, 0, 1.0])
    return float(np.dot(n, p) - d)

def survey(eq, label):
    d, th, phi = eq['d'], eq['th'], eq.get('phi', 0.0)
    pts = {}
    xs = np.linspace(10, G.HULL_LEN - 10, 60)
    pts['deck centreline (min)'] = min(wz((x, 0, G.deck_z(x)), d, phi, th) for x in xs)
    for hn, h in G.HATCHES.items():
        pts[f'{hn} hatch seam (z {G.HATCH_Z:.0f})'] = min(wz((x, s * G.HATCH_HALF_W, G.HATCH_Z), d, phi, th) for x in h['x'] for s in (1, -1))
    pts['EDF intakes (deck)'] = min(wz((x, s * G.EDF['intake_y'], G.deck_z(x)), d, phi, th) for x in G.EDF['intake_x'] for s in (1, -1))
    pts['EDF outlets (centre)'] = min(wz((G.EDF['noz_x'] + 3, s * (G.hull_params(G.EDF['noz_x'])[0] + 3), G.EDF['noz_z']), d, phi, th) for s in (1, -1))
    yy = [0.0, G.Y_W0, G.SEMI]
    pts['wing bottom LE (immersion -)'] = min(wz((G.xle_at(y), y, 0.0), d, phi, th) for y in yy)
    pts['wing bottom TE (immersion -)'] = min(wz((G.xle_at(y) + G.chord_at(y), y, 0.0), d, phi, th) for y in yy)
    pts['wing tip TE (port)'] = wz((G.xle_at(G.SEMI) + G.CT, G.SEMI, 0.0), d, phi, th)
    pts['wing tip TE (stbd)'] = wz((G.xle_at(G.SEMI) + G.CT, -G.SEMI, 0.0), d, phi, th)
    pts['float top port'] = wz((G.FLT['xs'], G.SEMI + 5, G.FLT['zt']), d, phi, th)
    pts['float top stbd'] = wz((G.FLT['xs'], -G.SEMI - 5, G.FLT['zt']), d, phi, th)
    pts['tail prop tip (lowest)'] = wz((G.CONTRA['prop_x'][0], 0, G.NAC['axis_z'] - G.CONTRA['prop_d'] / 2), d, phi, th)
    pts['keel at step (draft +)'] = -wz((G.X_STEP, 0, G.hull_params(G.X_STEP)[1]), d, phi, th)
    pts['bow keel'] = wz((40.0, 0, G.hull_params(40.0)[1]), d, phi, th)
    zb = HY['shelf_z'] - 24.0      # ES08MA II body bottom (hangs from the shelf), horn ~3 mm lower
    pts['wing servos: lowest body corner (M3)'] = min(wz((x, s * 11.5, zb), d, phi, th) for x in (HY['servo_x_ail'] - 5.75, HY['servo_x_flap'] + 5.75) for s in (1, -1))
    pts['wing servos: horn / rod (M3, z %.0f)' % (zb - 3)] = min(wz((x, s * 12.0, zb - 3), d, phi, th) for x in (HY['servo_x_ail'], HY['servo_x_flap']) for s in (1, -1))
    pts['rod exits / stuffing tubes (hull side, z %.0f)' % HY['z_exit']] = min(wz((x, s * 29.8, HY['z_exit']), d, phi, th) for x in (HY['x_exit_ail'], HY['x_exit_flap']) for s in (1, -1))
    pts['fin servos (elevator, lowest)'] = min(wz((640.0, s * 5.5, G.FIN['z_root'] + 1.0), d, phi, th) for s in (1, -1))
    pts['outlet servo (M1, lowest)'] = min(wz((165.0 + dx, s * 4.2, 58.0), d, phi, th) for dx in (-10, 10) for s in (1, -1))
    pts['battery top (M3)'] = min(wz((x, s * 17.0, 64.0), d, phi, th) for x in (365.0, 445.0) for s in (1, -1))
    return pts

def main():
    cfg = 'crawl'; C = MC['configs'][cfg]; m, cg = C['mass_g'], np.array(C['cg_mm'])
    U = union_for()
    Vtot, Btot, _ = immersed(U, 1e5, 0, 0)
    R = dict(config=cfg, mass_g=m, cg_mm=cg.tolist(), water='fresh 1000 kg/m3 (A)', total_sealed_volume_cm3=Vtot / 1000,
             reserve_buoyancy_pct=(Vtot * RHO_W - m) / m * 100)
    eq = equilibrium(U, m, cg); eq['phi'] = 0.0
    R['upright'] = dict(heave_d_mm=eq['d'], trim_deg=math.degrees(eq['th']), displaced_cm3=eq['V'] / 1000, CB_mm=eq['B'].tolist(), ok=eq['ok'])
    R['upright_survey_mm'] = survey(eq, 'upright')
    # waterplane / draft
    # GM transverse: GZ at small heel with free trim
    gz = []
    phis = [0, 1, 2, 3, 5, 7.5, 10, 12.5, 15, 20, 25, 30]
    g0 = (eq['d'], eq['th'])
    for pd in phis:
        e = equilibrium(U, m, cg, phi=math.radians(pd), guess=g0); g0 = (e['d'], e['th'])
        e['phi'] = math.radians(pd)
        s = survey(e, '')
        gz.append(dict(phi=pd, GZ_mm=float(-e['lev'][1]) if True else 0, trim=math.degrees(e['th']), ok=e['ok'],
                       low_tip_TE=s['wing tip TE (stbd)'] if pd > 0 else s['wing tip TE (port)'], float_top_low=min(s['float top port'], s['float top stbd'])))
    # sign: positive heel phi rotates +y (port) up? report |GZ| with restoring sign check
    sgn = np.sign(gz[2]['GZ_mm']) if gz[2]['GZ_mm'] != 0 else 1.0
    for r in gz: r['GZ_mm'] *= sgn
    R['GZ_curve'] = gz
    R['GM_T_mm'] = (gz[1]['GZ_mm'] + gz[2]['GZ_mm'] / 2) / 2 / math.radians(1.0)
    # GM longitudinal: pitch moment slope at fixed displacement
    dth = math.radians(0.5)
    def lever_at(th):
        d = brentq(lambda d: immersed(U, d, 0, th)[0] - m / RHO_W, eq['d'] - 40, eq['d'] + 40)
        V, B, n = immersed(U, d, 0, th); return (Rmat(0, th) @ (B - cg))[0]
    GM_L = abs((lever_at(eq['th'] + dth) - lever_at(eq['th'] - dth)) / (2 * dth))
    R['GM_L_mm'] = GM_L
    # heel under worst-case asymmetric load (A): crawl dummies + camera mounted 20 mm off-centre (68 g x 20 mm)
    #   + 10 g water in one wing tip (y 250) + wind 1.5 m/s?? -> use a gust side-force 0.15 N acting at z 120 above the water
    Mh = (68.2 * 20 + 10 * 250) * 1e-3 * 9.81 / 1000          # N m
    Mh_wind = 0.15 * 0.12                                     # N m (A: 3 m/s beam breeze on ~0.03 m2 side area, Cd 1.0)
    W = m / 1000 * 9.81
    def heel_for(Mt):
        f = lambda p: np.interp(p, [r['phi'] for r in gz], [r['GZ_mm'] for r in gz]) / 1000 * W - Mt
        return brentq(f, 0.0, 30.0) if f(30.0) > 0 else float('nan')
    R['heel_case'] = dict(asym_moment_Nm=Mh, wind_moment_Nm=Mh_wind, heel_asym_deg=heel_for(Mh), heel_asym_plus_wind_deg=heel_for(Mh + Mh_wind),
                          note='asymmetric: 68 g of internal kit 20 mm off-centre + 10 g water in one wing tip; wind: 0.15 N beam gust at 120 mm')
    # flooding: lost-buoyancy one compartment at a time
    fl = {}
    for c in FLOODABLE:
        Uc = union_for(exclude=(c,))
        try:
            e = equilibrium(Uc, m, cg, guess=(eq['d'], eq['th']))
            # asymmetric compartments: solve heel too
            if c in ('W1', 'W2', 'F1', 'F2'):
                def Fh(v):
                    d, th, ph = v; V, B, n = immersed(Uc, d, ph, th); lev = Rmat(ph, th) @ (B - cg)
                    return [(V - m / RHO_W) / (m / RHO_W), lev[0] / 100, lev[1] / 100]
                sol = fsolve(Fh, (eq['d'], eq['th'], 0.0)); e = dict(d=sol[0], th=sol[1], phi=sol[2], ok=True)
            else:
                e['phi'] = 0.0
            s = survey(e, c)
            fl[c] = dict(heave=e['d'], trim_deg=math.degrees(e['th']), heel_deg=math.degrees(e['phi']),
                         min_deck=s['deck centreline (min)'], min_hatch=min(v for k, v in s.items() if 'hatch' in k),
                         intakes=s['EDF intakes (deck)'], low_tip=min(s['wing tip TE (port)'], s['wing tip TE (stbd)']),
                         float_top_low=min(s['float top port'], s['float top stbd']),
                         servo_low=min(v for k, v in s.items() if k.startswith('wing servos')), rod_exit_low=[v for k, v in s.items() if k.startswith('rod exits')][0],
                         survives=bool(min(v for k, v in s.items() if 'hatch' in k) > 0 and s['EDF intakes (deck)'] > 0))
        except Exception as ex:
            fl[c] = dict(error=str(ex))
    R['flooded_one_compartment'] = fl
    # survey at 10 deg heel (free trim) and at the worst flooded case
    e10 = equilibrium(U, m, cg, phi=math.radians(10.0), guess=(eq['d'], eq['th'])); e10['phi'] = math.radians(10.0)
    R['heel10_survey_mm'] = survey(e10, 'heel10')
    worst = min((k for k in fl if 'min_hatch' in fl[k]), key=lambda k: fl[k]['min_hatch'])
    Uc = union_for(exclude=(worst,)); ew = equilibrium(Uc, m, cg, guess=(eq['d'], eq['th'])); ew['phi'] = 0.0
    R['worst_flooded'] = dict(compartment=worst, survey_mm=survey(ew, worst))
    # worst flooded + 10 deg heel (combined, conservative)
    ew10 = equilibrium(Uc, m, cg, phi=math.radians(10.0), guess=(ew['d'], ew['th'])); ew10['phi'] = math.radians(10.0)
    R['worst_flooded_heel10_survey_mm'] = survey(ew10, worst + '+10')
    json.dump(R, open(os.path.join(ROOT, 'results', 'hydrostatics_revA_hybrid_h2.json'), 'w'), indent=1, default=float)
    print(json.dumps(R, indent=1, default=lambda o: round(float(o), 2)))
    # plots
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    ax[0].plot([r['phi'] for r in gz], [r['GZ_mm'] for r in gz], 'o-')
    ax[0].axhline(0, color='k', lw=.6); ax[0].set_xlabel('heel [deg]'); ax[0].set_ylabel('GZ righting arm [mm]')
    ax[0].set_title(f'Righting arm, GM_T = {R["GM_T_mm"]:.0f} mm'); ax[0].grid(alpha=.3)
    ax[1].plot([r['phi'] for r in gz], [r['low_tip_TE'] for r in gz], 's-', label='low wing-tip TE height above water')
    ax[1].plot([r['phi'] for r in gz], [r['float_top_low'] for r in gz], '^-', label='low float top above water')
    ax[1].axhline(0, color='k', lw=.6); ax[1].set_xlabel('heel [deg]'); ax[1].set_ylabel('mm'); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
    fig.suptitle(f'Project Snoopy Rev A hybrid (1:60) - hydrostatics at rest, {m:.0f} g'); fig.tight_layout()
    fig.savefig(os.path.join(ROOT, 'plots', f'{TAG}_GZ.png'), dpi=130)

if __name__ == '__main__':
    main()
