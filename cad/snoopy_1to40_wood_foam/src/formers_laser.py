"""Former + keel + fin-post cut files (3 mm lite ply, 1 unit = 1 mm, red hairline = cut) and the laser-time estimate."""
import os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, ezdxf, geomb as B
from shapely.geometry import Polygon, box as sbox
from shapely import affinity
G = B.G; L = os.path.join(ROOT, 'laser', 'formers_ply3'); os.makedirs(L, exist_ok=True)
CAD = json.load(open(os.path.join(ROOT, 'cad_out', 'cad_volumes.json')))
HEAVY = (150, 537, 665, 869, 935, 1000)
polys = []
for x in CAD['x_formers']:
    outer = B.sec(x, inset=B.T_FOAM); band = 12.0 if x in HEAVY else 6.0
    inner = outer.buffer(-band, join_style=2); p = outer.difference(inner)
    if x in HEAVY: p = p.union(outer.intersection(sbox(-60, -40, 60, outer.bounds[1] + 22))).buffer(0)
    if p.geom_type == 'MultiPolygon': p = max(p.geoms, key=lambda g: g.area)
    polys.append((f'F{x}', p))
xs = np.linspace(150, 1120, 60); zk = np.array([B.sec(x, inset=B.T_FOAM).bounds[1] for x in xs])
keel = Polygon([(x, z) for x, z in zip(xs, zk)] + [(x, z + 14.0) for x, z in zip(xs[::-1], zk[::-1])]).buffer(0)
# keel in two pieces (scarf at x 640) so it fits a 600 mm sheet
polys += [('KEEL_A', keel.intersection(sbox(140, -100, 645, 200))), ('KEEL_B', keel.intersection(sbox(635, -100, 1130, 200)))]
W, H, gap = 600.0, 400.0, 3.0
sheets = [[]]; cx = cy = gap; rowh = 0
for nm, p in sorted(polys, key=lambda t: -(t[1].bounds[3] - t[1].bounds[1])):
    b = p.bounds; w, h = b[2] - b[0], b[3] - b[1]
    if cx + w + gap > W: cx = gap; cy += rowh + gap; rowh = 0
    if cy + h + gap > H: sheets.append([]); cx = cy = gap; rowh = 0
    sheets[-1].append((nm, affinity.translate(p, cx - b[0], cy - b[1]))); cx += w + gap; rowh = max(rowh, h)
total_cut = 0.0
for i, sh in enumerate(sheets, 1):
    doc = ezdxf.new(); msp = doc.modelspace(); doc.layers.add('CUT', color=1)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">']
    for nm, p in sh:
        for ring in [p.exterior] + list(p.interiors):
            pts = list(ring.coords); total_cut += ring.length
            msp.add_lwpolyline(pts, close=True, dxfattribs={'layer': 'CUT'})
            svg.append('<polyline fill="none" stroke="#FF0000" stroke-width="0.1" points="' + ' '.join(f'{x:.2f},{H - y:.2f}' for x, y in pts) + '"/>')
        c = p.representative_point(); svg.append(f'<text x="{c.x:.1f}" y="{H - c.y:.1f}" font-size="4" fill="#000">{nm}</text>')
    svg.append('</svg>'); open(os.path.join(L, f'formers_sheet{i:02d}.svg'), 'w').write('\n'.join(svg)); doc.saveas(os.path.join(L, f'formers_sheet{i:02d}.dxf'))
# cut length of the rib sheets (DXF CUT layer)
def dxf_len(path):
    d = ezdxf.readfile(path); s = 0.0
    for e in d.modelspace():
        if e.dxf.layer != 'CUT': continue
        if e.dxftype() == 'LWPOLYLINE':
            pts = [p[:2] for p in e.get_points()]; pts += [pts[0]] if e.closed else []
            s += sum(np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pts[:-1], pts[1:]))
        elif e.dxftype() == 'LINE': s += np.hypot(*(np.array(e.dxf.end[:2]) - np.array(e.dxf.start[:2])))
        elif e.dxftype() == 'CIRCLE': s += 2 * np.pi * e.dxf.radius
    return s
rib = {}
for f in glob.glob(os.path.join(ROOT, 'laser', '*_sheets', '*.dxf')):
    t = os.path.basename(f).split('_')[0]; rib[t] = rib.get(t, 0) + dxf_len(f)
# speeds (mm/min) from the skill's diode table: 1.6 balsa 1000, 3 mm ply 200 x 2.5 passes, 1.5 ply 450 x 2
speed = {'t1p6': (1000, 1), 't1p5': (450, 2), 't3p0': (200, 2.5)}
mins = sum(L_ / speed[t][0] * speed[t][1] for t, L_ in rib.items())
# foam-hull extra parts not drawn (fin posts, servo plates, hatch frames, tail root ribs on ply, wing saddle doublers): +40 % of the former cut
ply_min = total_cut / 200 * 2.5 * 1.4
out = dict(formers_sheets=len(sheets), formers_cut_mm=total_cut, rib_cut_mm=rib, rib_minutes=mins, ply_minutes=ply_min,
           laser_hours_B=(mins + ply_min) / 60 * 1.3, laser_hours_wing_tail=mins / 60 * 1.3, laser_hours_wing=None,
           note='x1.3 for engraving, travel and re-runs; speeds are the skill starting values (unverified)')
json.dump(out, open(os.path.join(ROOT, 'reports', 'laser_time.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
