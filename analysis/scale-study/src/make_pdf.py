"""Project Snoopy scale study: 2-page summary PDF (weasyprint). Numbers pulled from results/*.csv."""
import csv, os, weasyprint
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = {r['scale']: r for r in csv.DictReader(open(f'{D}/results/scale_sweep.csv'))}
f = lambda r, k, n=1: f"{float(r[k]):.{n}f}"
cols = [('50', '1:50'), ('55', '1:55 runner-up'), ('60', '1:60 RECOMMENDED'), ('30', '1:30 ref.')]
rows = [
 ('Length / span mm (in)', lambda r: f"{f(r,'L_mm',0)} / {f(r,'span_mm',0)} ({float(r['L_mm'])/25.4:.1f} / {float(r['span_mm'])/25.4:.1f})"),
 ('Flying mass g (lb)', lambda r: f"{f(r,'mass_g',0)} ({f(r,'mass_lb',2)})"),
 ('Wing loading g/dm²', lambda r: f(r,'wl_gdm2',0)),
 ('Stall free / GE / GE+flap m/s', lambda r: f"{f(r,'Vs_free')} / {f(r,'Vs_ge')} / {f(r,'Vs_flap')}"),
 ('Cruise m/s / Re', lambda r: f"{f(r,'V_cruise')} / {float(r['Re_cruise'])/1e3:.0f}k"),
 ('T/W full / baseline / tail-only', lambda r: f"{f(r,'TW',2)} / {f(r,'TW_base',2)} / {f(r,'TW_tail',2)}"),
 ('Hump margin baseline / tail-only', lambda r: f"{f(r,'hump_margin')}× / {f(r,'hump_tail_only')}×"),
 ('Endurance (pack)', lambda r: f"{f(r,'endur_min',0)} min ({r['batt']})"),
 ('Takeoff baseline: peak/avg A, W', lambda r: f"{f(r,'PAR50_Ipk')} / {f(r,'PAR50_Iavg')} A, {f(r,'PAR50_Ppk',0)} W"),
 ('Tail-only / full peak A', lambda r: f"{f(r,'TAIL_Ipk')} / {f(r,'FULL_Ipk',0)}"),
 ('Takeoff time base / tail / full s', lambda r: f"{f(r,'PAR50_t')} / {f(r,'TAIL_t')} / {f(r,'FULL_t')}"),
 ('Cruise current / power', lambda r: f"{f(r,'I_cruise')} A / {f(r,'P_cruise_W',0)} W"),
 ('GE height / scaled 1.5–2 m wave mm', lambda r: f"{f(r,'ge_h_mm',0)} / {f(r,'wave_lo_mm',0)}–{f(r,'wave_hi_mm',0)}"),
 ('Mass ÷ Froude mass', lambda r: f(r,'mass_vs_froude',2)),
]
t = '<table><tr><th></th>' + ''.join(f'<th>{h}</th>' for _, h in cols) + '</tr>'
for name, fn in rows:
    t += f'<tr><td>{name}</td>' + ''.join(f'<td{" class=rec" if s=="60" else ""}>{fn(R[s])}</td>' for s, _ in cols) + '</tr>'
t += '</table>'
dev = [("Tail prop diameter", "94 mm scale → 152 mm (6x4E)", "1.63×", "smallest COTS contra (CR2805)", "ext"),
 ("Prop blades", "4+4 → 2+2", "count", "COTS APC", "ext"),
 ("Bow engines", "NK-8-4K → 2×30 mm EDF inside bow, flush scoops", "70 mm pair in 95 mm bow", "COTS + EDF-assist", "mostly int"),
 ("Wing section", "→ Clark Y 14 % (from 1:30)", "profile", "low-Re GE lift, build", "ext"),
 ("Hull section / tail dihedral", "chined V; stab 0° (from 1:30)", "moderate / small", "printability", "ext"),
 ("Deck hatches", "47.6 mm clear (0.8 beam)", "panel lines", "2-finger access", "ext, minor"),
 ("Module joints", "4 hull joints, flush M2 underside", "seams", "production-line build", "ext, minor"),
 ("Rails + sleds, 7 servos", "dovetail stringers, 3 sleds", "none outside", "access, parts count", "int"),
 ("Ribs / skin", "1/16 in balsa, 1.0 mm skin (=60 mm FS)", "thicker", "handling minimums", "int"),
 ("Mass / speed", "824 g (+30 % Froude), 15.3 m/s (+19 %)", "dynamic", "COTS doesn't scale", "—"),
 ("Floats", "scale, pending GM check", "TBD", "roll stability at rest", "ext if grown"),
 ("Option: twin tail motors", "2 props on stab-LE pods", "MAJOR", "−16 % static A; not recommended", "ext")]
dt = '<table class=small><tr><th>Item</th><th>Model 1:60</th><th>Size</th><th>Reason</th><th>Int/Ext</th></tr>' + ''.join(
    '<tr>' + ''.join(f'<td>{c}</td>' for c in d) + '</tr>' for d in dev) + '</table>'
hw = [("Tail", "Himax CR2805-1430 contra combo; run APC 6x4E/EP", "n/a, in stock", "himaxmotors.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo"),
 ("Bow EDF ×2", "AEO Power-X 30 mm 8000Kv (197 g/15.2 A @11.1 V)", "n/a ea", "turbines-rc.com …/3551-edf-shrouded-fan-aeo-rc-power-x-30mm…"),
 ("Alt EDF ×2", "XFly Galaxy 40 mm 5000Kv (360 g @12.5 V)", "n/a ea, in stock", "rc-castle.com product_id=10363"),
 ("Battery", "CNHL Black 3S 1500 100C, 74×34×28.5, 143.5 g", "An/a in stock (AU)", "chinahobbyline.com.au …1500mah-11-1v-3s-100c"),
 ("Servos ×7", "EMAX ES9051 4.1 g, 0.8 kg·cm (coat/boot)", "n/a, in stock", "shop.emax-usa.com/products/emx-sv-0272-es9051"),
 ("FC/ESC, RX", "ARK FPV + ARK 4IN1, RP1, Pocket (carried over)", "owned/ordered", "1:30 order list")]
ht = '<table class=small><tr><th>Part</th><th>Pick</th><th>Price/stock (2026-12-04)</th><th>Link</th></tr>' + ''.join(
    '<tr>' + ''.join(f'<td>{c}</td>' for c in h) + '</tr>' for h in hw) + '</table>'
P = f'file://{D}/plots/'
html = f"""<html><head><style>
@page {{ size: letter; margin: 11mm 12mm; }}
body {{ font-family: 'DejaVu Sans', sans-serif; font-size: 7.6pt; line-height: 1.25; }}
h1 {{ font-size: 13pt; margin: 0 0 2mm 0; }} h2 {{ font-size: 9pt; margin: 2.5mm 0 1mm 0; color:#234; }}
table {{ border-collapse: collapse; width: 100%; }} td, th {{ border: 0.4pt solid #999; padding: 0.6mm 1.2mm; }}
th {{ background: #e8eef4; }} td.rec {{ background: #e6f4e6; font-weight: bold; }} .small td, .small th {{ font-size: 6.8pt; }}
img {{ width: 100%; }} .two {{ display: flex; gap: 2mm; }} .two img {{ width: 50%; }} p {{ margin: 1mm 0; }}
</style></head><body>
<h1>Project Snoopy: Orlyonok A-90 scale study</h1>
<p><b>Recommendation: 1:60</b>, 968 mm (38.1 in) long, 525 mm span, ≈824 g (1.8 lb). <b>Runner-up: 1:55</b> (1056 mm, ≈940 g, more endurance and margin).
Lift and structure both scale with area (skin is already at the 1.0 mm print minimum), so stall stays ≈12 m/s and Re stays above 130k at every scale studied. The scale is set by <b>access, the hardware envelope, and waves</b>.
Hand-in-hull access ends at ≈1:47. Below that, <b>dovetail-rail sleds</b> (battery; FC/ESC shelf) and 13 bolt-together modules, each printing in one piece on the Ender-3 V3 SE, keep it maintainable.
The floor is ≈1:64–1:67, where the two-finger hatch, the ARK 4IN1 on a sled, and the 40 mm EDF pair in the bow all run out. 1:60 keeps ≈8 mm margin on each.
Baseline mode (tail full, EDFs at 50 % thrust as EDF-assist blowers) peaks at <b>22.7 A on 3S</b> (target &lt;60 A). All values are <b>estimates</b> from models calibrated to the 1:30 study, with no EDF-assist lift credited.</p>
<h2>Top candidates (3S bus; tail CR2805 contra + 6x4E, 2× AEO 30 mm EDF, 7× ES9051, ARK stack)</h2>{t}
<p>Bus at 1:60, baseline / full / cruise: 2S 34 / 62 / 4.4 A · <b>3S 23 / 41 / 2.9 A (pick)</b> · 4S 17 / 31 / 2.2 A (CR2805 is 3S max) · 6S 11 / 21 / 1.5 A (no COTS at this size).
Tail at 1:60: contra 6x4E 73 g, 6.1 N, 12.2 A static · single 7x5E 41 g, 2.1 A cruise · twin 6x4E 80 g, −16 % current at equal static thrust, same cruise current, one-motor-out 314 N·mm vs rudder 125 N·mm at liftoff (needs auto-cut), major deviation → <b>keep contra</b>.
Compressed-air bow thrusters were rejected: one-shot burst, no landing EDF-assist, heavy vessel, and printed parts must never be pressurized.</p>
<div class=two><img src="{P}1_mass_wingloading_stall.png"><img src="{P}4_current_by_mode.png"></div>
<div class=two><img src="{P}2_TW_hump_margin.png"><img src="{P}3_reynolds.png"></div>
<div style="page-break-before: always"></div>
<div class=two><img src="{P}5_silhouette_comparison.png"><img src="{P}6_modules_rails_1to60.png"></div>
<h2>Deviations from the A-90 (internal changes preferred)</h2>{dt}
<h2>Key hardware for 1:60 (no purchases made; listing prices, not quotes)</h2>{ht}
<h2>Carry-over and risks</h2>
<p><b>Carries over:</b> ARK FPV/4IN1/GPS, RP1 and Pocket radio, the parametric CAD pipeline (re-run at scale 60), GE-VLM coefficients, the powertrain models, and the laser/print/insert workflow.
<b>The printed 1:30 nose</b> doesn't fit 1:60. Keep it as the first part of a later 1:30 "big" version (still valid; PAR50 mode drops its peak from 113 A to 65 A), as an XFly 50 EDF-assist and insert test article, and as a likeness reference.</p>
<p><b>Risks:</b> (1) Calm water only: GE height 25 mm, scaled wave limit 25–33 mm. (2) The wing rests ≈9 mm under water and must be sealed; float GM is not yet checked. (3) Wiring, fastener, and contra masses are estimates. (4) 6x4E is a non-designated prop on the CR2805, so watch temperatures. (5) Micro servos aren't waterproof. (6) Hump/CLmax/EDF part-throttle models are assumptions. (7) Jeep cargo length ≈1.95 m is inferred; 1:60 fits easily with the wings off.
Details: README.md, results/*.csv, src/.</p>
</body></html>"""
weasyprint.HTML(string=html).write_pdf(f'{D}/Project_Snoopy_scale_study.pdf')
print('pdf ok')
