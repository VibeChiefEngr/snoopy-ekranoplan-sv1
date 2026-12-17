"""Priority 2: nested rib sheets for wing center section, outer panels, tailplane, fin + ply detail parts."""
import os, sys, json, csv
sys.path.insert(0, os.path.dirname(__file__))
from params import *

OUT = os.path.join(os.path.dirname(__file__), '../laser/ribsets')
os.makedirs(OUT, exist_ok=True)
STRIP = 4 * IN

VARIANT = sys.argv[1] if len(sys.argv) > 1 else 'fit300'
MAXLEN = 300 - 2 * 3.0 - 1.0 if VARIANT == 'fit300' else 1e9
if VARIANT == 'fit300':
    OUT = os.path.join(os.path.dirname(__file__), '../laser/ribsets')
else:
    OUT = os.path.join(os.path.dirname(__file__), '../laser/ribsets_400wide_onepiece')
os.makedirs(OUT, exist_ok=True)
SHEETS = {  # material: (W, H, description)
    'balsa2.4': (400.0, STRIP, '3/32in (2.4 mm) balsa, 4in x 16in (half of a 4x36 sheet; Falcon bed is 400x415)'),
    'balsa1.6': (400.0, STRIP, '1/16in (1.6 mm) balsa, 4in x 16in'),
    'ply3': (400.0, 300.0, '3 mm lite ply (poplar), 400 x 300 mm (cut from 12x24in)'),
}

def items_for(R, side_tag=''):
    items = {}
    table = []
    for r in R:
        res = make_rib(r['chord'], label=r['name'], label_h=3.0, **r['kw'])
        if max(p.bounds[2] - p.bounds[0] for _, p in res['parts']) > MAXLEN and not r['kw'].get('split_hinge'):
            res = make_rib(r['chord'], label=r['name'], label_h=3.0, split_at=0.49, **r['kw'])
        for nm, p in res['parts']:
            eng = [e for e in res['engraves'] if e.representative_point().within(p.buffer(0.3))]
            aft = (nm == 'A')
            mat = r.get('aft_material', r['material']) if aft else r['material']
            qty = r.get('aft_qty', r['qty']) if aft else r['qty']
            pname = r['name'] + (('-' + nm) if nm else '')
            for k in range(qty):
                items.setdefault(mat, []).append(dict(name=pname, geoms=[('cut', p)] + [('engrave', e) for e in eng]))
            minx, miny, maxx, maxy = p.bounds
            table.append(dict(part=pname, panel=r['panel'], station_mm=round(r.get('y', r.get('z', 0)), 1),
                              chord_mm=round(r['chord'], 1), material=mat, qty=qty,
                              cut_len_mm=round(maxx - minx, 1), height_mm=round(maxy - miny, 1),
                              area_mm2=round(p.area, 0), holes=res['info']['holes']))
    return items, table

def ply_details():
    """extra 3 mm ply parts: avionics tray, wing bolt plates, fin root/tailplane doublers, servo plates."""
    it = []
    # avionics tray 110 x 64 for ARK FPV FC (30.5 mm M3 pattern) + strap notches + lightening
    tray = box(0, 0, 110, 64)
    for dx in (-15.25, 15.25):
        for dy in (-15.25, 15.25):
            tray = tray.difference(Point(30 + dx, 32 + dy).buffer(1.65, 24))
    tray = tray.difference(Point(30, 32).buffer(9, 32))
    for x in (62, 96):
        tray = tray.difference(box(x, 6, x + 4, 58))       # velcro/strap notches
    for (x, y) in ((4, 4), (106, 4), (4, 60), (106, 60)):
        tray = tray.difference(Point(x, y).buffer(1.65, 24))  # M3 to hull bosses
    e = text_poly('AVIONICS  ARK FPV 30.5', 2.5, 55, 61 - 4, anchor='c')
    it.append(dict(name='TRAY', geoms=[('cut', tray), ('engrave', e)]))
    for k in range(4):   # wing bolt hard-point plates (glued top & bottom of CS between C1 and C2)
        p = box(0, 0, 36, 24).difference(Point(18, 12).buffer(M3_CLR / 2, 24))
        it.append(dict(name=f'WBP{k}', geoms=[('cut', p), ('engrave', text_poly('WB', 2.5, 18, 4, anchor='c'))]))
    for k in range(4):   # servo mount plates (KST X10 mini 23.5x10 cut-out pattern; check your servo)
        p = box(0, 0, 40, 22).difference(box(8.25, 6, 31.75, 16)).difference(Point(5, 11).buffer(1.0, 16)).difference(Point(35, 11).buffer(1.0, 16))
        it.append(dict(name=f'SRV{k}', geoms=[('cut', p), ('engrave', text_poly('S', 2.2, 20, 3.0, anchor='c'))]))
    return it

if VARIANT == 'fit300':
    SHEETS = {'balsa2.4': (300.0, STRIP, '3/32in (2.4 mm) balsa, 4in x 12in strip'),
              'balsa1.6': (300.0, STRIP, '1/16in (1.6 mm) balsa, 4in x 12in strip'),
              'ply3': (300.0, 300.0, '3 mm lite ply (poplar), 300 x 300 mm')}

def main():
    allitems = {}; table = []
    for R in (wing_ribs(), tail_ribs(), fin_ribs()):
        its, tb = items_for(R)
        table += tb
        for k, v in its.items():
            allitems.setdefault(k, []).extend(v)
    allitems['ply3'] += ply_details()
    summary = []
    for mat, its in allitems.items():
        W, H, desc = SHEETS[mat]
        sheets = nest(its, W, H, gap=2.0, margin=3.0, step=2.0)
        for i, sh in enumerate(sheets):
            nm = f'{mat.replace(".", "p")}_sheet{i + 1:02d}'
            layers = sheet_layers(sh)
            layers.append(('engrave', text_poly(f'{nm}', 2.0, W - 3, 1.5, anchor='ll')))
            # move label inside if overflow
            lab = layers[-1][1]; minx, miny, maxx, maxy = lab.bounds
            layers[-1] = ('engrave', affinity.translate(lab, (W - 3) - maxx, 0))
            for l, g in layers:
                b = g.bounds
                assert b[0] >= -1e-6 and b[1] >= -1e-6 and b[2] <= W + 1e-6 and b[3] <= H + 1e-6, (nm, b)
            write_svg(os.path.join(OUT, nm + '.svg'), W, H, layers, f'{nm}: {desc}')
            write_dxf(os.path.join(OUT, nm + '.dxf'), layers)
            used = sum(Polygon(unary_union([g for l, g in it['geoms'] if l == 'cut']).convex_hull.exterior).area for it in sh['placed'])
            summary.append(dict(file=nm, material=mat, W=W, H=H, parts=[it['name'] for it in sh['placed']],
                                hull_util=round(used / (W * H), 2)))
    with open(os.path.join(OUT, 'rib_table.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(table[0].keys())); w.writeheader(); w.writerows(table)
    json.dump(summary, open(os.path.join(OUT, 'sheets.json'), 'w'), indent=1)
    for s in summary:
        print(s['file'], s['material'], len(s['parts']), s['hull_util'])

if __name__ == '__main__':
    main()
