"""Electrical arrangement renders: COTS electrical parts in colour, hull ghosted, harness polylines, numbered callouts."""
import sys, os, json, glob
import numpy as np, pyvista as pv
sys.path.insert(0, os.path.dirname(__file__))
from harness_routes import ROUTES, COL
pv.OFF_SCREEN = True
D = os.path.abspath(os.path.dirname(__file__) + '/../cad')
OUTD = os.path.abspath(os.path.dirname(__file__) + '/../renders'); os.makedirs(OUTD, exist_ok=True)
ELEC = json.load(open(D + '/elec_parts.json')); EXTRA = json.load(open(D + '/extra_parts.json'))
meshes = {os.path.basename(f)[:-4]: pv.read(f) for f in glob.glob(D + '/mesh/*.stl')}
NAMES = {}
for k, (num, lab, col) in ELEC.items(): NAMES[k] = (int(num), lab, col)
for k, v in EXTRA.items():
    if not k.startswith('_'): NAMES[k] = (int(v['num']), v['label'], v['color'])
LABEL_ONLY = {2: ('XT60 (pack lead / tray cage)', (300.0, 0.0, 36.0))}
LEG = sorted(set((n, l) for n, l, c in NAMES.values()) | {(k, v[0]) for k, v in LABEL_ONLY.items()})
LEGTXT = '\n'.join(f'{n:>2}  {l}' for n, l in LEG)
RAILS = [('VBAT 3S (12/20 AWG)', 'vbat'), ('motor phases', 'phase'), ('5 V servo bus', 'servo'), ('servo PWM signal', 'sig'),
         ('FC 5 V / UART', 'fc5'), ('3.3 V + I2C', 'v33'), ('5.2 V PAB (camera)', 'v52')]
def harness(scale=1.0, xr=None):
    out = []
    for rid, (lab, ck, d, pts, dashed) in ROUTES.items():
        P = np.array(pts, float)
        if xr is not None and (P[:, 0].max() < xr[0] or P[:, 0].min() > xr[1]): continue
        r = max(d / 2 * scale, 0.6)
        if dashed:
            segs = []
            for a, b in zip(P[:-1], P[1:]):
                L = np.linalg.norm(b - a); n = max(int(L / 12), 1)
                for i in range(0, n, 2):
                    segs.append(pv.Line(a + (b - a) * i / n, a + (b - a) * min(i + 1, n) / n).tube(radius=r * 0.8))
            out.append((pv.merge(segs), COL[ck]))
        else:
            out.append((pv.lines_from_points(P).tube(radius=r, n_sides=14), COL[ck]))
    return out
def centroid(n):
    m = meshes[n]; return np.array(m.center)
def shot(fn, cam_pos, focal, up, title, size=(2400, 1200), parallel=False, pscale=None, xr=None, tube_scale=1.0, label_off=(0, 0, 0),
         ghost_op=0.07, show_nums=None, label_font=22, legend=True):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for n, m in meshes.items():
        if xr is not None:
            b = m.bounds
            if b[1] < xr[0] or b[0] > xr[1]: continue
        if n in NAMES:
            p.add_mesh(m, color=NAMES[n][2], smooth_shading=True, specular=0.3)
        else:
            p.add_mesh(m, color='#9aa7b0', opacity=ghost_op, smooth_shading=True)
    for t, c in harness(tube_scale, xr):
        p.add_mesh(t, color=c, smooth_shading=True)
    pts, labs = [], []
    seen = set()
    for n, (num, lab, col) in NAMES.items():
        if n not in meshes or num in seen: continue
        if show_nums is not None and num not in show_nums: continue
        c = centroid(n)
        if xr is not None and not (xr[0] <= c[0] <= xr[1]): continue
        seen.add(num); pts.append(c + np.array(label_off)); labs.append(str(num))
    for num, (lab, c) in LABEL_ONLY.items():
        if show_nums is not None and num not in show_nums: continue
        if xr is not None and not (xr[0] <= c[0] <= xr[1]): continue
        pts.append(np.array(c) + np.array(label_off)); labs.append(str(num))
    if pts:
        p.add_point_labels(np.array(pts), labs, font_size=label_font, point_size=1, shape='rounded_rect', shape_color='#fffbe6',
                           shape_opacity=0.95, text_color='black', always_visible=True, margin=4, bold=True)
    p.camera.position = cam_pos; p.camera.focal_point = focal; p.camera.up = up
    if parallel:
        p.enable_parallel_projection(); p.camera.parallel_scale = pscale
    else:
        p.camera.zoom(1.0)
    p.add_text(title, position='upper_left', font_size=13, color='black')
    p.screenshot(f'/tmp/{fn}_raw.png'); p.close()
    compose(fn, title, show_nums)
    print('wrote', fn, flush=True)

from PIL import Image, ImageDraw, ImageFont
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def compose(fn, title, show_nums):
    im = Image.open(f'/tmp/{fn}_raw.png').convert('RGB'); W, Hh = im.size
    pw = 560; out = Image.new('RGB', (W + pw, Hh), 'white'); out.paste(im, (0, 0))
    d = ImageDraw.Draw(out); fb = ImageFont.truetype(FB, 26); fr = ImageFont.truetype(FR, 21); fs = ImageFont.truetype(FR, 19)
    x0 = W + 20; y = 30
    d.text((x0, y), 'Callouts', font=fb, fill='black'); y += 42
    for n, l in LEG:
        if show_nums is not None and n not in show_nums: continue
        d.rounded_rectangle((x0, y - 2, x0 + 38, y + 26), radius=6, fill='#fffbe6', outline='#999999')
        d.text((x0 + 19, y + 12), str(n), font=fs, fill='black', anchor='mm')
        d.text((x0 + 50, y), l, font=fr, fill='#222222'); y += 33
    y += 18; d.text((x0, y), 'Harness (wire ids per wire table)', font=fb, fill='black'); y += 42
    for lab, ck in RAILS:
        d.line((x0, y + 12, x0 + 40, y + 12), fill=COL[ck], width=8)
        d.text((x0 + 52, y), lab, font=fr, fill='#222222'); y += 33
    d.line((x0, y + 12, x0 + 12, y + 12), fill=COL['v33'], width=6); d.line((x0 + 22, y + 12, x0 + 34, y + 12), fill=COL['v33'], width=6)
    d.text((x0 + 52, y), 'reserved pitot path (dashed)', font=fr, fill='#222222'); y += 40
    fy = max(y + 10, Hh - 60); d.text((x0, fy), 'Hull and wings ghosted. Coordinates: x aft from', font=fs, fill='#666666')
    d.text((x0, fy + 24), 'the bow, y + port, z up. Project Snoopy v6.4', font=fs, fill='#666666')
    out.save(f'{OUTD}/{fn}.png')

T = 'Snoopy v6.4 electrical arrangement'
shot('elec_side', (700, -4000, 120), (700, 0, 120), (0, 0, 1), f'{T} - side (from starboard), hull ghosted, harness drawn', size=(2600, 1300), parallel=True, pscale=330, tube_scale=1.6, label_off=(0, -60, 0))
shot('elec_top', (700, 0, 4000), (700, 0, 120), (0, 1, 0), f'{T} - top (port up), wand on port float, ToF in starboard stub', size=(2600, 1900), parallel=True, pscale=600, tube_scale=1.6, label_off=(0, 0, 60))
shot('elec_iso', (-650, -1500, 1050), (650, 0, 100), (0, 0, 1), f'{T} - iso from starboard bow', size=(2600, 1500), tube_scale=1.6)
shot('elec_h2_bay', (165, -330, 300), (320, 0, 62), (0, 0, 1), 'H2 avionics bay close-up: ARK stack x 267, pack + XT60, BEC on +y wall, RP1, GPS shelf, splice, C2 camera lead',
     size=(2400, 1500), xr=(170, 470), tube_scale=1.0, ghost_op=0.10, show_nums={1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 19}, label_font=24)
shot('elec_tail', (780, -700, 420), (1000, 0, 200), (0, 0, 1), 'Tail run: twisted phase leads P5/P6 (1.05 m) and servo trunk up the fin to the contra nacelle',
     size=(2200, 1500), xr=(780, 1250), tube_scale=1.4, ghost_op=0.10, show_nums={12, 15, 16}, label_font=24)
