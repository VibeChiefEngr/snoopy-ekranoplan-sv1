"""Verify outputs: STEP re-import, STL watertight + bed fit, SVG/DXF dimensions."""
import os, sys, json, re, glob, math, itertools
import cadquery as cq, trimesh, ezdxf
ROOT = os.path.join(os.path.dirname(__file__), '..')
rep = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); rep.append(s)

M = json.load(open(os.path.join(ROOT, 'cad_out/manifest.json')))
say('## STEP re-import + STL checks')
for m in M['parts']:
    sh = cq.importers.importStep(os.path.join(ROOT, m['step'])).val()
    v = abs(sh.Volume()); ok = abs(v - m['volume_mm3']) / max(m['volume_mm3'], 1) < 0.01
    line = f"{m['name']:24s} STEP ok={sh.isValid() and ok} vol={v / 1000:8.1f} cm3"
    if m['printed']:
        t = trimesh.load(os.path.join(ROOT, m['stl']))
        d = sorted(t.extents)
        fits = (d[0] <= 220 and d[1] <= 220 and d[2] <= 250) or (d[0] <= 250 and (d[1] + d[2]) / math.sqrt(2) <= 220) \
            or (d[2] <= 250 and d[1] <= 220 and d[0] <= 220)
        # diagonal lying: smallest dim vertical, footprint (d1, d2) on the diagonal
        diag = d[0] <= 250 and (d[2] + d[1]) / math.sqrt(2) <= 220
        upright = d[2] <= 250 and d[1] <= 220 and d[0] <= 220
        line += f" | STL watertight={t.is_watertight} extents={[round(x) for x in t.extents]} bed-fit={'upright/flat' if upright else ('diagonal' if diag else 'NO')}"
    say(line)
for fn in ('orlyonok_assembly.step', 'orlyonok_assembly_exploded.step'):
    p = os.path.join(ROOT, 'cad_out', fn)
    if os.path.exists(p):
        a = cq.importers.importStep(p)
        say(f'{fn}: {os.path.getsize(p) / 1e6:.1f} MB, re-import solids={len(a.solids().vals())}')

say('\n## SVG / DXF dimension checks')
for svg in sorted(glob.glob(os.path.join(ROOT, 'laser/*/*.svg'))):
    t = open(svg).read()
    W = float(re.search(r'width="([\d.]+)mm"', t).group(1)); H = float(re.search(r'height="([\d.]+)mm"', t).group(1))
    vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', t).group(1).split()]
    nums = [float(x) for x in re.findall(r'[ML]\s*([-\d.]+),', t)]
    ys = [float(x) for x in re.findall(r'[ML]\s*[-\d.]+,([-\d.]+)', t)]
    inside = min(nums) >= -1e-3 and max(nums) <= W + 1e-3 and min(ys) >= -1e-3 and max(ys) <= H + 1e-3
    doc = ezdxf.readfile(svg[:-4] + '.dxf')
    msp = doc.modelspace(); xs = []; yy = []
    for e in msp.query('LWPOLYLINE'):
        for p in e.get_points('xy'):
            xs.append(p[0]); yy.append(p[1])
    ncut = len(msp.query('LWPOLYLINE[layer=="CUT"]')); neng = len(msp.query('LWPOLYLINE[layer=="ENGRAVE"]'))
    over = ' (OVER 300 mm)' if max(W, H) > 300 else ''
    say(f"{os.path.relpath(svg, ROOT):58s} {W:.1f}x{H:.1f} mm viewBox={vb[2]:.1f}x{vb[3]:.1f} geometry-inside={inside} "
        f"| DXF units={doc.units} extents={max(xs) - min(xs):.1f}x{max(yy) - min(yy):.1f} cut={ncut} engrave={neng}{over}")
open(os.path.join(ROOT, 'cad_out/verify_report.txt'), 'w').write('\n'.join(rep) + '\n')
