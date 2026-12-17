"""Print-ready extras for the zip: flat plug sheets (hull access plugs, gear-off blanking plugs) and hull segments oriented rear-(groove)-face-down."""
import os, json, numpy as np, trimesh
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); OUT = ROOT + '/cad_out_rev2'; FP = ROOT + '/first_print'
os.makedirs(FP + '/printables/oriented', exist_ok=True); PD = FP + '/printables'
AP = json.load(open(os.path.dirname(__file__) + '/access_ports.json'))
nport = sum(1 for d in AP.values() for q in d['ports'] if q.get('mode') == 'port')
def peg(r, h, cap_r, cap_h, x, y):
    a = trimesh.creation.cylinder(radius=r, height=h, sections=48); a.apply_translation([x, y, h / 2])
    b = trimesh.creation.cylinder(radius=cap_r, height=cap_h, sections=48); b.apply_translation([x, y, -cap_h / 2 + 0])   # cap below: sheet prints cap-down
    m = trimesh.util.concatenate([a, b]); m.apply_translation([0, 0, cap_h]); return m
def sheet(items, ncol, pitch, fn):
    ms = []
    for i, (r, h, cr, ch) in enumerate(items): ms.append(peg(r, h, cr, ch, (i % ncol) * pitch, (i // ncol) * pitch))
    m = trimesh.util.concatenate(ms); m.export(PD + '/' + fn); return m.bounds
# hull access plugs: body d8.8 (0.1 mm/side in the d9 port) x 1.6 (skin 1.2 + 0.4), cap d11.5 x 0.8 sits on the outside of the skin; print cap-down
n_h = nport + 6
b1 = sheet([(4.4 - 0.0, 1.6, 5.75, 0.8)] * n_h, 6, 14.0, 'plug_sheet_hull_ports.stl')
# gear-off blanking: 6 x insert hole d4.0 -> peg d3.8 ; 3 x pin socket d3.4 -> peg d3.2 ; both 6 mm long (through pad + skin), cap d7 x 0.8 ; + 2 spares each
b2 = sheet([(1.9, 6.0, 3.5, 0.8)] * 8 + [(1.6, 6.0, 3.0, 0.8)] * 5, 5, 10.0, 'plug_sheet_gear_blanks.stl')
print('hull port plugs', n_h, b1.tolist()); print('gear blanks', b2.tolist())
# orient hull segments: rotate +X (rear/groove face normal) to -Z -> rear face on the bed
R = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])
rep = {}
for k in range(1, 9):
    m = trimesh.load(OUT + f'/stl/hull_seg{k}.stl'); m.apply_transform(R)
    m.apply_translation([-(m.bounds[0][0] + m.bounds[1][0]) / 2, -(m.bounds[0][1] + m.bounds[1][1]) / 2, -m.bounds[0][2]])
    m.export(PD + f'/oriented/hull_seg{k}_rear_down.stl'); e = m.extents
    rep[k] = [round(float(v), 1) for v in e]; print(k, 'footprint x y', rep[k][:2], 'height', rep[k][2], 'fits 220x220x250:', e[0] <= 220 and e[1] <= 220 and e[2] <= 250, 'watertight', m.is_watertight)
json.dump(dict(hull_oriented_extents=rep, hull_port_plugs=n_h), open(PD + '/oriented_report.json', 'w'))
