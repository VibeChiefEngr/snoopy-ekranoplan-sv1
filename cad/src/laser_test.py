"""Priority 1: laser test files for a Creality Falcon diode laser (1:1 mm SVG + DXF)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *

OUT = os.path.join(os.path.dirname(__file__), '../laser/test')
os.makedirs(OUT, exist_ok=True)
STRIP = 4 * IN  # 101.6 mm = standard 4" balsa sheet width

def comb(nominal, x0, y0, tag):
    widths = [round(nominal - 0.20 + 0.05 * i, 2) for i in range(9)]
    tooth, depth, H = 6.0, 10.0, 24.0
    L = tooth * (len(widths) + 1) + sum(widths)
    body = box(x0, y0, x0 + L, y0 + H)
    eng = []
    x = x0 + tooth
    for w in widths:
        body = body.difference(box(x, y0 + H - depth, x + w, y0 + H + 1))
        eng.append(text_poly(f'{w:.2f}', 1.7, x + w / 2, y0 + 7.0, angle=90, anchor='c'))
        x += w + tooth
    eng.append(text_poly(tag, 1.8, x0 + L / 2, y0 + 1.9, anchor='c'))
    return [('cut', body)] + [('engrave', e) for e in eng], L, H

def kerf_ladder(x0, y0):
    W, H, n = 50.0, 16.0, 10
    g = [('cut', box(x0, y0, x0 + W, y0 + H))]
    for i in range(1, n):
        g.append(('cutline', LineString([(x0 + i * W / n, y0), (x0 + i * W / n, y0 + H)])))
    g.append(('engrave', text_poly('KERF = GAP / 11', 2.2, x0 + W / 2, y0 + H + 3.0, anchor='c')))
    return g, W, H + 5

def cal_square(x0, y0):
    g = [('cut', box(x0, y0, x0 + 25, y0 + 25)),
         ('engrave', box(x0 + 30, y0, x0 + 40, y0 + 10)),
         ('engrave', text_poly('25.00', 2.2, x0 + 12.5, y0 + 28.5, anchor='c')),
         ('engrave', text_poly('10.00', 2.0, x0 + 35, y0 + 13.5, anchor='c'))]
    return g, 40, 31

def rib_geoms(r, dx=0, dy=0):
    g = [('cut', affinity.translate(p, dx, dy)) for _, p in r['parts']]
    g += [('engrave', affinity.translate(e, dx, dy)) for e in r['engraves']]
    return g

def save(name, W, H, layers, title):
    for l, g in layers:
        minx, miny, maxx, maxy = g.bounds
        assert minx >= 0 and miny >= 0 and maxx <= W and maxy <= H, (name, l, g.bounds)
    write_svg(os.path.join(OUT, name + '.svg'), W, H, layers, title)
    write_dxf(os.path.join(OUT, name + '.dxf'), layers)
    return dict(file=name, W=W, H=H)

def main():
    sheets = []
    # ---- T1: 1/16" (1.6 mm) balsa ----
    L = []
    g, cw, ch = comb(1.6, 4, 4, '1/16 NOTCH mm'); L += g
    g2, kw, kh = kerf_ladder(4 + cw + 8, 4); L += g2
    g3, sw, sh = cal_square(4 + cw + 8 + kw + 8, 4); L += g3
    W1 = 4 + cw + 8 + kw + 8 + sw + 4
    L.append(('engrave', text_poly('ORLYONOK 1:30  LASER TEST  1/16in BALSA', 3.0, 4, 44)))
    sheets.append(save('T1_fit_test_1p6mm_balsa', round(W1 + 0.5), 52, L, 'T1 1/16 balsa fit test'))
    # ---- T2: 3/32" (2.4 mm) balsa: tip-chord rib + comb/kerf/cal ----
    tip = make_rib(CT, tube=False, label='TIP TEST c254', label_h=3.0)
    minx, miny, maxx, maxy = unary_union([p for _, p in tip['parts']]).bounds
    L = rib_geoms(tip, 4 - minx, 40 - miny)
    g, cw, ch = comb(2.4, 4, 4, '3/32 NOTCH mm'); L += g
    g2, kw, kh = kerf_ladder(4 + cw + 8, 4); L += g2
    g3, sw, sh = cal_square(4 + cw + 8 + kw + 8, 4); L += g3
    W2 = max(4 + (maxx - minx) + 4, 4 + cw + 8 + kw + 8 + sw + 4)
    H2 = 40 + (maxy - miny) + 4
    L.append(('engrave', text_poly('3/32in BALSA', 3.0, W2 - 30, H2 - 8, anchor='c')))
    sheets.append(save('T2_tip_rib_and_fit_test_2p4mm_balsa', round(W2 + 0.5), round(H2 + 0.5), L, 'T2 3/32 balsa'))
    # ---- T3: root rib split in 2 (dovetail) to fit a 300 mm limit, nested on a 4" strip ----
    root_s = make_rib(CR, tube=True, label='ROOT', split_at=0.49)
    items = []
    for (nm, p) in root_s['parts']:
        eng = [e for e in root_s['engraves'] if e.within(p.buffer(0.5))]
        items.append(dict(name='ROOT-' + nm, geoms=[('cut', p)] + [('engrave', e) for e in eng]))
    sh = nest(items, 300, STRIP, gap=2.5, margin=3.0, step=2.0)
    assert len(sh) == 1, 'split root rib should fit one 101.6x300 strip'
    sheets.append(save('T3_root_rib_2piece_2p4mm_balsa', 300, STRIP, sheet_layers(sh[0]), 'T3 root rib 2-piece'))
    # ---- T4: root rib one piece (needs >=380 mm bed axis; all Falcon CR/Falcon2 are 400x415) ----
    root = make_rib(CR, tube=True, label='ROOT c391')
    minx, miny, maxx, maxy = root['parts'][0][1].bounds
    W4, H4 = round(maxx - minx + 8 + 0.5), round(maxy - miny + 8 + 0.5)
    sheets.append(save('T4_root_rib_1piece_2p4mm_balsa_OVER300', W4, H4, rib_geoms(root, 4 - minx, 4 - miny), 'T4 root rib 1-piece'))
    info = dict(sheets=sheets, root=root['info'], tip=tip['info'],
                root_cut_length=maxx - minx, root_height=maxy - miny)
    json.dump(info, open(os.path.join(OUT, 'test_sheets.json'), 'w'), indent=1, default=float)
    print(json.dumps(info, indent=1, default=float))

if __name__ == '__main__':
    main()
