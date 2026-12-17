"""Parametric mass / CG / ballast / inertia model for the wood+foam side study (configs A=v6, B, C, D).
Starts from the v6 LW 7x5 mass CSV (read only), removes the structure each config replaces and adds wood/foam items
built from the concept-CAD volumes (cad_out/cad_volumes.json) and planform areas.  All masses in g, positions in mm
(X aft from the bow tip, Y port, Z up, flat wing bottom z = 0)."""
import os, sys, csv, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np
import geomb as B
G = B.G
V6 = '<repo>/cad/snoopy_1to40_printed/reports/v6_mass_cg_lw_7x5_2026-12-05.csv'
CAD = json.load(open(os.path.join(ROOT, 'cad_out', 'cad_volumes.json')))
RPT = os.path.join(ROOT, 'reports'); os.makedirs(RPT, exist_ok=True)

# ---------------- materials (g/cm3 or g/m2) with sources ----------------
MAT = {
 'balsa_sheet': (0.112, 'g/cm3', 'light balsa ~7 lb/ft3 (Specialized Balsa grades: light 6-10, medium 10-14 lb/ft3); select sheets by weight'),
 'balsa_rib':   (0.144, 'g/cm3', 'light-medium balsa ~9 lb/ft3 for ribs, sticks, posts'),
 'lite_ply':    (0.45,  'g/cm3', 'poplar laser lite-ply ~450 kg/m3 (Panguaneta / Kitronik poplar laser ply class), approx'),
 'depron':      (0.033, 'g/cm3', 'Depron 6 mm: 198 g/m2, 33 kg/m3 (R&G datasheet via lindinger.at)'),
 'xps':         (0.028, 'g/cm3', 'XPS insulation board (Foamular 150 class) ~1.5-1.8 lb/ft3'),
 'glass_cloth': (25.4,  'g/m2',  '0.75 oz/yd2 E-glass (Fiberglass Warehouse / Radical RC listing)'),
 'resin_wet':   (40.0,  'g/m2',  'finishing epoxy wet-out + fill on foam/balsa, squeegeed: ~1.6x cloth weight (A)'),
 'film':        (43.0,  'g/m2',  'Oracover Oralight opaque 43 g/m2 incl. adhesive (lindinger.at); transparent 36 g/m2'),
 'glue_frac':   (0.07,  '-',     'aliphatic/CA glue allowance as a fraction of wood mass (A)'),
 'lw_pla':      (0.62,  'g/cm3', 'foamed LW-PLA as in v6'),
}
rho = {k: v[0] for k, v in MAT.items()}
GLASS = rho['glass_cloth'] + rho['resin_wet']                   # 65.4 g/m2 per layer
vol = CAD['volumes_cm3']

def tri_centroid(ya, yb, xle, ch, xc=0.45):
    """area-weighted centroid of a tapered panel between ya..yb, at x/c = xc. returns (area_mm2, x, y)."""
    ys = np.linspace(ya, yb, 200); c = np.array([ch(y) for y in ys]); w = c / c.sum()
    return np.trapezoid(c, ys), float(np.sum(w * np.array([xle(y) + xc * ch(y) for y in ys]))), float(np.sum(w * ys))

rows = {}   # config -> list of dict(item, group, mass_g, x, y, z, source, span, chord)
def item(lst, name, group, m, x, y, z, src, span=0.0, chord=0.0):
    lst.append(dict(item=name, group=group, mass_g=round(float(m), 2), x_mm=round(float(x), 1), y_mm=round(float(y), 1), z_mm=round(float(z), 1), source=src, span=span, chord=chord))

v6 = list(csv.DictReader(open(V6)))
v6 = [r for r in v6 if not r['item'].startswith('TOTAL')]
def v6row(r):
    d = dict(item=r['item'], group=r['group'], mass_g=float(r['mass_g']), x_mm=float(r['x_mm']), y_mm=float(r['y_mm']), z_mm=float(r['z_mm']), source='v6 CSV: ' + r['source'], span=0.0, chord=0.0)
    n = r['item']
    # self-inertia sizes for panel items (same treatment in every config)
    if n.startswith('W1'): d['span'], d['chord'] = 224.0, 265.0
    elif n.startswith('W2'): d['span'], d['chord'] = 246.0, 215.0
    elif n[:2] in ('T1', 'T2', 'T3', 'E1', 'E2'): d['span'], d['chord'] = 119.0, 130.0
    elif n.startswith(('CA', 'CF')): d['span'], d['chord'] = 200.0, 38.0
    return d
def is_hull(n): return n.startswith(('H1a', 'H1b', 'H2_', 'H3a', 'H3b', 'H4a', 'H4b', 'H5a', 'H5b'))
def is_wing(n): return n.startswith(('W1', 'W2', 'CA', 'CF'))
def is_tailplane(n): return n[:2] in ('T1', 'T2', 'T3', 'E1', 'E2')
def is_fin(n): return n.startswith(('T0_fin', 'CR_rudder'))
def is_float(n): return n.startswith(('FLa', 'FLb', 'FRa', 'FRb'))
def is_pin(n): return n.startswith('PIN_')

# ---------------- wood/foam blocks ----------------
def wing_wood(lst):
    """built-up wing, both halves: 1.6 mm balsa ribs (CAD), lite-ply root (3 mm) / tip (1.5 mm) ribs, flat bottom
    1.6 mm light balsa sheet + 0.75 oz glass (waterproof), top D-box 1.6 mm sheet to the spar + 1.6x5 cap strips,
    LE 6x6, hinge spar 1.6x15, outboard spruce/balsa spar beyond the tube, Oralight film over the top, glass on the bottom,
    3 mm tapered balsa flaps/ailerons with film."""
    ya, yb = B.Y_ROOT, G.SEMI
    A, xc, yc = tri_centroid(ya, yb, B.xle, B.chord, 0.42)          # full panel (mm2) per half
    A_cs = (G.AIL_Y[1] - G.FLAP_Y[0]) * B.HINGE_C                   # flaps + ailerons per half
    A_main = A - A_cs
    parts = []
    m_ribs = vol['wing_ribs_balsa'] * rho['balsa_rib']                         # 18 ribs (both halves)
    m_ply = vol['wing_ribs_ply'] * rho['lite_ply'] * 0.65                       # 4 ribs, truss-lightened to 65 %
    m_bot = vol['wing_bottom_sheet'] * rho['balsa_sheet']
    m_glass_bot = 2 * A_main / 1e6 * GLASS * 1.05                               # 5 % overlap onto LE / root
    m_dbox = 2 * A * 0.33 * 1.04 * 1.6 / 1e3 * rho['balsa_sheet']               # top D-box (33 % chord, arc 1.04)
    m_caps = 18 * 0.62 * 240 * 1.6 * 5 / 1e3 * rho['balsa_sheet']               # cap strips on the open bay ribs
    m_le = 2 * (yb - ya) * 1.035 * 36 / 1e3 * rho['balsa_rib']                  # LE 6x6 shaped
    m_hs = 2 * (yb - ya) * 1.6 * 15 / 1e3 * rho['balsa_rib']                    # hinge (false) spar web
    m_osp = 2 * (yb - B.SPAR_Y_END) * (2 * 3 * 3 * 0.45 / 0.144 + 1.6 * 12) / 1e3 * rho['balsa_rib']   # spruce caps 3x3 (rho .45) + web
    m_film = 2 * A_main * 1.08 / 1e6 * rho['film']                               # whole top incl. D-box, +8 % overlaps
    m_cs = vol['wing_controls'] * 0.70 * rho['balsa_sheet'] + 2 * 2 * A_cs * 1.1 / 1e6 * rho['film']   # tapered sheet (70 % of slab) + film both sides
    wood = m_ribs + m_ply + m_bot + m_dbox + m_caps + m_le + m_hs + m_osp + vol['wing_controls'] * 0.70 * rho['balsa_sheet']
    m_glue = wood * rho['glue_frac']
    for nm, m, z, src in (('balsa ribs 1.6 mm (18)', m_ribs, 16, 'CAD volume x balsa_rib'), ('lite-ply root 3 mm + tip 1.5 mm ribs (4)', m_ply, 16, 'CAD volume x lite_ply x 0.65 (truss lightening)'),
                          ('bottom sheet 1.6 mm balsa (flat, waterproof)', m_bot, -0.8, 'CAD volume x balsa_sheet'), ('bottom 0.75 oz glass + finishing epoxy', m_glass_bot, -1.6, f'area x {GLASS:.1f} g/m2'),
                          ('top D-box sheet 1.6 mm to the spar', m_dbox, 30, '33 % chord x 1.04 arc'), ('cap strips 1.6 x 5', m_caps, 28, '18 bays'),
                          ('LE 6x6 + hinge spar web 1.6x15', m_le + m_hs, 10, 'span x section'), ('outboard spar beyond the 8/6 tube (spruce 3x3 caps + web)', m_osp, 18, '2 x 124 mm'),
                          ('Oralight film, top', m_film, 34, 'area x 43 g/m2 x 1.08'), ('glue allowance 7 %', m_glue, 15, 'glue_frac x wood')):
        item(lst, 'WING ' + nm, 'wood wing', m, xc, 0, z, src, span=2 * yb, chord=240)
    xcs = np.mean([B.xle(y) + B.chord(y) - B.HINGE_C / 2 for y in np.linspace(G.FLAP_Y[0], G.AIL_Y[1], 20)])
    item(lst, 'WING flaps + ailerons, 3 mm tapered balsa + film (4)', 'wood wing', m_cs, xcs, 0, 4, 'CAD volume x 0.7 + film', span=2 * 371, chord=38)
    item(lst, 'PETG wing-root rib sockets (2, printed, replace the H3 stub faces)', 'printed (B keeps)', 10.0, 545, 0, 18, 'est. 5 g each, PETG')
    return dict(A_half_mm2=A, A_main_half=A_main, xc=xc, yc=yc)

def tail_wood(lst):
    """tailplane both halves: 1.6 mm balsa ribs on the v6 4/2 carbon spars, 3 mm lite-ply root ribs, 4x4 LE, 1.6x10 hinge
    spar, 2.4 mm tapered balsa elevators, film; -2.5 deg incidence and 0.7c hinge line unchanged."""
    Tb = G.TAIL['b'] / 2; A, xc, yc = tri_centroid(18.0, Tb, B.tail_xl, B.tail_c, 0.40)
    m_ribs = vol['tail_ribs'] * rho['balsa_rib'] * 0.85                       # root ribs 3 mm balsa-ply, lightened
    m_le = vol['tail_sticks'] * rho['balsa_rib']
    m_hs = 2 * (Tb - 18) / math.cos(math.radians(30)) * 1.6 * 10 / 1e3 * rho['balsa_rib']
    m_el = vol['tail_elev'] * 0.8 * 0.70 * rho['balsa_sheet']                  # 2.4 mm (0.8 x 3 mm slab) tapered to 70 %
    m_film = 2 * 2 * A * 1.1 / 1e6 * rho['film']
    m_glue = (m_ribs + m_le + m_hs + m_el) * rho['glue_frac']
    zt = G.TAIL['z']
    item(lst, 'TAIL ribs (16, balsa 1.6 / root 3 mm)', 'wood tail', m_ribs, xc - 15, 0, zt, 'CAD volume x balsa_rib x 0.85', span=2 * Tb, chord=130)
    item(lst, 'TAIL LE 4x4 + hinge spar 1.6x10', 'wood tail', m_le + m_hs, xc - 10, 0, zt, 'CAD/section', span=2 * Tb, chord=130)
    item(lst, 'TAIL elevators 2.4 mm tapered balsa (2)', 'wood tail', m_el, xc + 45, 0, zt, 'CAD volume x 0.8 x 0.7', span=2 * Tb, chord=40)
    item(lst, 'TAIL Oralight film both sides', 'wood tail', m_film, xc, 0, zt, 'area x 2 x 43 g/m2 x 1.1', span=2 * Tb, chord=130)
    item(lst, 'TAIL glue 7 %', 'wood tail', m_glue, xc, 0, zt, 'glue_frac')
    return dict(A_half=A, xc=xc)

def fin_wood(lst):
    """fin: two 3 mm lite-ply posts (front post carries the T-tail/contra loads into the hull frames), 1.6 mm balsa ribs,
    1.6 mm balsa sheet both sides (torsion box, servo pockets), 0.75 oz glass over the sheet, 3 mm balsa rudder + film."""
    F = G.FIN; Sf = F['h'] * (F['c_root'] + F['c_top']) / 2 * 0.70           # fixed fin area (mm2)
    Sr = F['h'] * (F['c_root'] + F['c_top']) / 2 * 0.30
    m_posts = vol['fin_posts'] * rho['lite_ply']; m_ribs = vol['fin_ribs'] * rho['balsa_rib'] * 0.6   # ribs lightened
    m_sheet = 2 * Sf * 1.03 * 1.6 / 1e3 * rho['balsa_sheet']; m_glass = 2 * Sf / 1e6 * GLASS
    m_servo = 2 * 3.0                                                            # 1.5 mm ply servo mounting plates
    m_rud = vol['rudder'] * 0.75 * rho['balsa_sheet'] + 2 * Sr * 1.1 / 1e6 * rho['film']
    m_glue = (m_posts + m_ribs + m_sheet + m_rud) * rho['glue_frac']
    zc = 0.5 * (F['z_root'] + F['z_top']); xl, c = B.fin_at(zc)
    item(lst, 'FIN lite-ply posts (2) + servo plates', 'wood fin', m_posts + m_servo, xl + 0.45 * c, 0, zc - 10, 'CAD volume x lite_ply')
    item(lst, 'FIN ribs + 1.6 mm sheet both sides', 'wood fin', m_ribs + m_sheet, xl + 0.35 * c, 0, zc, 'CAD + area')
    item(lst, 'FIN 0.75 oz glass + epoxy over the sheet', 'wood fin', m_glass, xl + 0.35 * c, 0, zc, f'{GLASS:.1f} g/m2')
    item(lst, 'RUDDER 3 mm tapered balsa + film', 'wood fin', m_rud, xl + 0.85 * c, 0, zc, 'CAD volume x 0.75 + film')
    item(lst, 'FIN glue 7 %', 'wood fin', m_glue, xl + 0.4 * c, 0, zc, 'glue_frac')

def rudder_only(lst):
    F = G.FIN; Sr = F['h'] * (F['c_root'] + F['c_top']) / 2 * 0.30; zc = 0.5 * (F['z_root'] + F['z_top']); xl, c = B.fin_at(zc)
    item(lst, 'RUDDER 3 mm tapered balsa + film', 'wood fin', vol['rudder'] * 0.75 * rho['balsa_sheet'] * 1.07 + 2 * Sr * 1.1 / 1e6 * rho['film'], xl + 0.85 * c, 0, zc, 'CAD volume x 0.75 + film')

def floats_foam(lst):
    """XPS core floats (hot-wire / sanded), 0.75 oz glass + epoxy all over, printed nose tips, 1.5 mm ply tip-rib pad."""
    FL = G.FLT; L = FL['x1'] - FL['x0']; h = FL['zt'] - FL['zb']
    for s in (1, -1):
        v = vol['floats_xps'] / 2; area = 2 * (L * h * 0.8) + 2 * L * FL['w'] + h * FL['w']
        m = v * rho['xps'] + area / 1e6 * GLASS + 2.5 + 1.5
        item(lst, f'FLOAT {"L" if s > 0 else "R"}: XPS core + glass + printed nose tip 2.5 g + ply pad', 'foam float', m, 0.5 * (FL['x0'] + FL['x1']) - 10, s * (G.SEMI + FL['w'] / 2), 3.5, 'CAD volume x xps + area x glass')

def hull_foam(lst, strips):
    """foam hull: 3 mm lite-ply formers (16) + keel (CAD), 4x4 balsa longerons, 6 mm Depron planks (+12 % scrap/overlap fill),
    0.75 oz glass + epoxy all over plus a 2nd layer on the planing bottom, chine/joint fillets, foam-safe glue; printed nose cap
    (v4 H1a, already printed) + a printed EDF intake/channel + camera module (replaces H1b), printed tailcone tip omitted (carved XPS)."""
    xs = np.array([s['x'] for s in strips]); per = np.array([s['perim'] for s in strips]); bw = np.array([s['bottom_w'] for s in strips])
    zc = np.array([B.sec(x).centroid.y for x in xs])
    A_skin = CAD['skin_area_m2'] - 0.011 - 0.023                 # minus the two hatch openings and the wing-root intersections
    w = per / per.sum(); x_sk = float(np.sum(w * xs)); z_sk = float(np.sum(w * zc))
    m_dep = A_skin * 1.12 * 6.0 * 1e3 * rho['depron']             # m2 * mm * 1e3 = cm3
    m_gl = A_skin * GLASS
    bot = xs < G.X_STEP; A_bot = float(np.sum(bw[bot] * 10.0)) / 1e6
    m_gl2 = A_bot * GLASS; x_bot = float(np.sum(bw[bot] * xs[bot]) / np.sum(bw[bot]))
    fx = np.array([f['x'] for f in CAD['formers']]); fa = np.array([f['area_mm2'] for f in CAD['formers']])
    m_form = vol['formers'] * rho['lite_ply']; x_form = float(np.sum(fa * fx) / fa.sum())
    m_keel = vol['keel'] * rho['lite_ply']; m_long = vol['longerons'] * rho['balsa_rib']
    item(lst, 'HULL lite-ply formers 3 mm (16, CAD)', 'foam hull', m_form, x_form, 0, 55, 'CAD volume x lite_ply')
    item(lst, 'HULL lite-ply keel 3 x 14 mm (CAD)', 'foam hull', m_keel, 630, 0, -4, 'CAD volume x lite_ply')
    item(lst, 'HULL balsa longerons 4x4 (4)', 'foam hull', m_long, 630, 0, 60, 'CAD volume x balsa_rib')
    item(lst, f'HULL 6 mm Depron planks ({A_skin:.3f} m2 + 12 % scrap/fill)', 'foam hull', m_dep, x_sk, 0, z_sk, 'skin area (CAD loft) x 6 mm x depron')
    item(lst, 'HULL 0.75 oz glass + epoxy all over', 'foam hull', m_gl, x_sk, 0, z_sk, f'{GLASS:.1f} g/m2')
    item(lst, 'HULL 2nd glass layer, planing bottom ahead of the step', 'foam hull', m_gl2, x_bot, 0, -14, f'{A_bot:.3f} m2 x {GLASS:.1f} g/m2')
    item(lst, 'HULL fillets / sealant / hatch-frame lips', 'foam hull', 10.0, 600, 0, 60, 'est.')
    item(lst, 'HULL foam-safe glue (UHU Por / epoxy)', 'foam hull', 12.0, 600, 0, 60, 'est.')
    item(lst, 'H1a_bow nose cap (v4, already printed)', 'printed (B keeps)', 11.07, 51.7, 0, 71.8, 'v6 CSV')
    item(lst, 'PRINTED EDF intake/channel + camera module (replaces H1b, x 100-160)', 'printed (B keeps)', 0.55 * 70.69, 150, 0, 75, 'est. 55 % of H1b LW (skin aft of x150 becomes foam)')
    item(lst, 'PRINTED servo mounts (2, PETG) bonded to the H4 formers', 'printed (B keeps)', 6.0, 722, 0, 55, 'est.')
    item(lst, 'HULL carved XPS tailcone block (hollowed)', 'foam hull', 3.0, 1125, 0, 95, 'est.')
    return dict(A_skin=A_skin, A_bot=A_bot, m_form=m_form)

# ---------------- configurations ----------------
CONFIGS = {
 'A': dict(name='A  v6 all-printed (baseline)', hull='print', wing='print', tail='print', fin='print', floats='print'),
 'B': dict(name='B  wood/foam max (minimal prints)', hull='foam', wing='wood', tail='wood', fin='wood', floats='foam'),
 'C': dict(name='C  printed hull + tail, wood wing, foam floats', hull='print', wing='wood', tail='print', fin='print', floats='foam'),
 'D': dict(name='D  printed hull, wood wing + tail', hull='print', wing='wood', tail='wood', fin='print_rudder_wood', floats='foam'),
}
X_BALLAST = 60.0; X_TARGET = G.X_MAC_LE + 0.45 * G.MAC
THRUST_G = 0.75 * 1646.0          # 7x5 contra (throttle-capped) + 2 EDF, from the v6 hardware report: T/W 0.75 at 1.646 kg
CL_GE = 1.09                       # CLmax in ground effect implied by the v6 stall table (9.0 m/s at 1.37 kg)
Z_CONTRA = 311.2
def build(cfg):
    c = CONFIGS[cfg]; lst = []; info = {}
    for r in v6:
        n = r['item']
        if c['hull'] == 'foam' and (is_hull(n) or is_pin(n)) and not n.startswith('LID'): continue
        if c['wing'] == 'wood' and is_wing(n): continue
        if c['tail'] == 'wood' and is_tailplane(n): continue
        if c['fin'] == 'wood' and is_fin(n): continue
        if c['fin'] == 'print_rudder_wood' and n.startswith('CR_rudder'): continue
        if c['floats'] == 'foam' and is_float(n): continue
        lst.append(v6row(r))
    if c['hull'] == 'foam': info['hull'] = hull_foam(lst, CAD['hull_strips'])
    if c['wing'] == 'wood': info['wing'] = wing_wood(lst)
    if c['tail'] == 'wood': info['tail'] = tail_wood(lst)
    if c['fin'] == 'wood': fin_wood(lst)
    if c['fin'] == 'print_rudder_wood': rudder_only(lst)
    if c['floats'] == 'foam': floats_foam(lst)
    return lst, info
def props(lst):
    M = sum(r['mass_g'] for r in lst)
    cg = np.array([sum(r['mass_g'] * r[k] for r in lst) / M for k in ('x_mm', 'y_mm', 'z_mm')])
    return M, cg
def inertia(lst, cg):
    I = np.zeros(3)   # Ixx, Iyy, Izz in g mm2 about the CG (point masses + panel self-inertia: span^2/12, chord^2/12)
    for r in lst:
        m = r['mass_g']; d = np.array([r['x_mm'], r['y_mm'], r['z_mm']]) - cg
        I += m * np.array([d[1] ** 2 + d[2] ** 2, d[0] ** 2 + d[2] ** 2, d[0] ** 2 + d[1] ** 2])
        sp, ch = r.get('span', 0) or 0, r.get('chord', 0) or 0
        I += m * np.array([sp ** 2 / 12, ch ** 2 / 12, (sp ** 2 + ch ** 2) / 12])
    return I
GROUPS = {'hull': ('printed hull', 'foam hull'), 'wing': ('printed wing', 'wood wing'), 'tail + fin': ('printed tail', 'wood tail', 'wood fin'),
          'floats': ('printed float', 'foam float')}
def cat(r):
    g = r['group']
    for k, v in GROUPS.items():
        if g in v: return k
    if g == 'printed (B keeps)':
        return 'wing' if 'wing-root' in r['item'] else 'hull'
    return 'hardware + internals'
results = {}
for cfg in CONFIGS:
    lst, info = build(cfg)
    M0, cg0 = props(lst)
    # CG to 45 % MAC.  Order: (1) nose lead in the v6 pod if the CG is aft; (2) if the CG is forward, slide the 125 g pack aft
    # within what the hull allows (printed v6 bay: 25 mm; new foam hull: the bay can be laid out over the wing, up to 300 mm);
    # (3) any remainder as lead in the fin socket (x 1100).
    bal = M0 * (cg0[0] - X_TARGET) / (X_TARGET - X_BALLAST); batt_shift = 0.0; tail_bal = 0.0; bal_eff = max(bal, 0.0)
    if bal < 0:
        need = M0 * (X_TARGET - cg0[0]) / 125.0; lim = 300.0 if CONFIGS[cfg]['hull'] == 'foam' else 25.0
        batt_shift = min(need, lim)
        rem = M0 * (X_TARGET - cg0[0]) - 125.0 * batt_shift
        if rem > 1e-6: tail_bal = rem / (1100.0 - X_TARGET)
    full = [dict(r) for r in lst]
    if bal_eff > 0: full.append(dict(item='nose ballast (lead, pod x 60)', group='ballast', mass_g=round(bal_eff, 1), x_mm=X_BALLAST, y_mm=0, z_mm=68.8, source='to CG 45 % MAC', span=0, chord=0))
    if tail_bal > 0: full.append(dict(item='tail ballast (lead in the fin socket, x 1100)', group='ballast', mass_g=round(tail_bal, 1), x_mm=1100.0, y_mm=0, z_mm=90, source='to CG 45 % MAC (battery shift exhausted)', span=0, chord=0))
    if batt_shift:
        for r in full:
            if r['group'] == 'battery' and r['item'].startswith('CNHL'): r['x_mm'] += batt_shift; r['item'] += f' [moved {batt_shift:.0f} mm aft]'
    M, cg = props(full); I = inertia(full, cg)
    byg = {}
    for r in full: byg[cat(r)] = byg.get(cat(r), 0) + r['mass_g']
    tb = bal_eff + tail_bal
    if tb: byg['ballast'] = tb; byg['hardware + internals'] -= tb
    W = M / 1000 * 9.81; S = G.S_REF / 1e6
    res = dict(name=CONFIGS[cfg]['name'], M_no_ballast=M0, cg_no_ballast_x=cg0[0], cg_pct_no_ballast=(cg0[0] - G.X_MAC_LE) / G.MAC * 100,
               ballast_g=bal_eff + tail_bal, nose_ballast_g=bal_eff, tail_ballast_g=tail_bal, battery_aft_mm=batt_shift, AUW_g=M, cg=cg.tolist(), cg_pct=(cg[0] - G.X_MAC_LE) / G.MAC * 100,
               Ixx_kgm2=I[0] * 1e-9, Iyy_kgm2=I[1] * 1e-9, Izz_kgm2=I[2] * 1e-9, TW=THRUST_G / M, wing_loading_gdm2=M / (G.S_REF / 1e4),
               V_stall_GE_ms=math.sqrt(2 * W / (1.225 * S * CL_GE)), contra_arm_mm=Z_CONTRA - cg[2], by_group=byg, info=info)
    results[cfg] = res
    with open(os.path.join(RPT, f'mass_cg_config{cfg}.csv'), 'w', newline='') as f:
        wr = csv.writer(f); wr.writerow(['item', 'group', 'category', 'mass_g', 'x_mm', 'y_mm', 'z_mm', 'source'])
        for r in full: wr.writerow([r['item'], r['group'], cat(r), r['mass_g'], r['x_mm'], r['y_mm'], r['z_mm'], r['source']])
        wr.writerow(['TOTAL', '', '', round(M, 1), round(cg[0], 1), round(cg[1], 1), round(cg[2], 1), f'{res["cg_pct"]:.1f} % MAC'])
A = results['A']
for k, r in results.items():
    r['dM_vs_A'] = r['AUW_g'] - A['AUW_g']
    r['Iyy_ratio'] = r['Iyy_kgm2'] / A['Iyy_kgm2']; r['Ixx_ratio'] = r['Ixx_kgm2'] / A['Ixx_kgm2']; r['Izz_ratio'] = r['Izz_kgm2'] / A['Izz_kgm2']
    # same contra thrust: bow-down pitch acceleration ~ T*arm/Iyy; the wing/hull pitch-damping and M_alpha scale with V^2 ~ W
    r['bowdown_accel_ratio'] = (r['contra_arm_mm'] / r['Iyy_kgm2']) / (A['contra_arm_mm'] / A['Iyy_kgm2'])
    r['short_period_freq_ratio'] = math.sqrt(1 / r['Iyy_ratio'])         # same aero at the same speed
    r['bowdown_accel_ratio_sameTW'] = r['bowdown_accel_ratio'] * r['AUW_g'] / A['AUW_g']   # throttle reduced to the same T/W
json.dump(dict(materials=MAT, results=results, x_target=X_TARGET, thrust_g=THRUST_G), open(os.path.join(RPT, 'mass_summary.json'), 'w'), indent=1, default=float)
with open(os.path.join(RPT, 'config_summary.csv'), 'w', newline='') as f:
    wr = csv.writer(f); keys = ['M_no_ballast', 'cg_pct_no_ballast', 'ballast_g', 'battery_aft_mm', 'AUW_g', 'dM_vs_A', 'cg_pct', 'TW', 'wing_loading_gdm2', 'V_stall_GE_ms', 'Ixx_kgm2', 'Iyy_kgm2', 'Izz_kgm2', 'Iyy_ratio', 'contra_arm_mm', 'bowdown_accel_ratio', 'bowdown_accel_ratio_sameTW', 'nose_ballast_g', 'tail_ballast_g']
    wr.writerow(['config'] + keys + ['hull_g', 'wing_g', 'tail_fin_g', 'floats_g', 'hardware_internals_g'])
    for k, r in results.items():
        g = r['by_group']; wr.writerow([r['name']] + [round(r[x], 4 if 'kgm2' in x or 'ratio' in x else 2) for x in keys] + [round(g.get(c, 0), 1) for c in ('hull', 'wing', 'tail + fin', 'floats', 'hardware + internals')])
for k, r in results.items():
    print(f"{r['name']:38s} M0 {r['M_no_ballast']:7.1f} cg0 {r['cg_pct_no_ballast']:5.1f}% bal {r['nose_ballast_g']:5.1f}/{r['tail_ballast_g']:5.1f} batt+{r['battery_aft_mm']:4.1f} AUW {r['AUW_g']:7.1f} dM {r['dM_vs_A']:7.1f} "
          f"TW {r['TW']:.3f} WL {r['wing_loading_gdm2']:.1f} Vs {r['V_stall_GE_ms']:.2f} Iyy {r['Iyy_kgm2']:.4f} ({r['Iyy_ratio']:.2f}) Ixx {r['Ixx_ratio']:.2f} zcg {r['cg'][2]:.1f} bow {r['bowdown_accel_ratio']:.2f}")
    print('    ', {kk: round(v, 1) for kk, v in r['by_group'].items()})
