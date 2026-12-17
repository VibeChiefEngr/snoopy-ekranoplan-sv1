#!/usr/bin/env python3
"""Bird vs Snoopy nondimensional comparison. Bird numbers come only from bird_data.json (cited);
Snoopy numbers from the SITL metrics JSON. Usage: plot_birds.py METRICS.json RUN_POWERED RUN_ZOOM OUT.png"""
import sys, json, os
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(os.path.join(HERE, 'bird_data.json')))
M = json.load(open(sys.argv[1])); RP, RZ, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
SPAN = 1.0395; VS = 9.76
plt.style.use('dark_background'); BG = '#0d1117'
plt.rcParams.update({'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'font.size': 11, 'axes.grid': True, 'grid.alpha': 0.25})
CB, CS, CE = '#58a6ff', '#f0883e', '#8b949e'
def turn(run, k=0): return M[run]['turns'][k]
fig, axs = plt.subplots(2, 2, figsize=(16, 10)); (a, b), (c, d) = axs
def rng(ax, y, lo, hi, col, lab, mid=None, est=False, txt=None):
    ax.plot([lo, hi], [y, y], color=col, lw=9, solid_capstyle='butt', alpha=0.55 if est else 0.9)
    if mid is not None: ax.plot(mid, y, 'w|', ms=16, mew=2)
    ax.text(hi, y, '  ' + (txt or ''), va='center', fontsize=9, color='w')
# (a) skimming height
sk, pe = B['black_skimmer'], B['brown_pelican']
rows = [('black skimmer, skimming', sk['skim_h_m'][0] / sk['span_m'], sk['skim_h_m'][1] / sk['span_m'], None, CB, '1-8 cm, b 0.76 m'),
        ('brown pelican, gliding', pe['glide_h_m'][0] / pe['span_m'], pe['glide_h_m'][2] / pe['span_m'], pe['glide_h_m'][1] / pe['span_m'], CB, '24-45 cm (mean 33), b 2.10 m'),
        ('brown pelican, flapping', pe['flap_h_m'][0] / pe['span_m'], pe['flap_h_m'][2] / pe['span_m'], pe['flap_h_m'][1] / pe['span_m'], CB, '52 +- 10 cm'),
        ('Snoopy GE cruise (wing)', 0.06 / SPAN, 0.09 / SPAN, 0.073 / SPAN, CS, 'h 73 mm target (SITL band 60-90 mm)')]
for i, (lab, lo, hi, mid, col, t) in enumerate(rows): rng(a, i, lo, hi, col, lab, mid, txt=t)
a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows]); a.set_xlim(0, 0.45); a.set_xlabel('cruise height / span  h/b')
a.axvspan(0, 0.1, color=CS, alpha=0.07); a.set_title('(a) Skimming height over water')
# (b) pull-up height
al = B['wandering_albatross']; sp = al['span_m_est']
rowsb = [('wandering albatross DS cycle top', al['cycle_alt_m'][0] / sp, al['cycle_alt_m'][1] / sp, None, CB, True, '9-15 m on b ~3 m (span EST)'),
         ('Snoopy pop-up target', 0.8 / SPAN, 0.8 / SPAN, None, CS, False, 'H_TURN 0.8 m'),
         ('Snoopy SITL peak (powered)', turn(RP)['peak_h'] / SPAN, turn(RP)['peak_h'] / SPAN, None, CS, False, f"{turn(RP)['peak_h']:.2f} m"),
         ('Snoopy SITL peak (zoom)', turn(RZ)['peak_h'] / SPAN, turn(RZ)['peak_h'] / SPAN, None, CS, False, f"{turn(RZ)['peak_h']:.2f} m")]
for i, (lab, lo, hi, mid, col, est, t) in enumerate(rowsb):
    if lo == hi: b.plot(lo, i, 'o', color=col, ms=11); b.text(lo, i, '   ' + t, va='center', fontsize=9)
    else: rng(b, i, lo, hi, col, lab, est=est, txt=t)
b.set_yticks(range(len(rowsb))); b.set_yticklabels([r[0] for r in rowsb]); b.set_xscale('log'); b.set_xlim(0.3, 10); b.set_xlabel('pull-up height / span')
b.set_title('(b) How high the turn goes')
# (c) speed traded through the manoeuvre
tp, tz = turn(RP), turn(RZ)
def vmax(run): return M[run].get('vmax', {}).get('0', None)
rowsc = [('albatross, Idrac 1932 (via Sachs 2005)', al['V_lower_turn_ms_Idrac'] / al['V_upper_turn_ms_Idrac'], CB, '28 m/s low turn / 14 m/s top turn'),
         ('albatross, Sachs 2012 (IMU/GPS)', al['V_range_ms'][1] / al['V_range_ms'][0], CB, '~10 to ~30 m/s'),
         ('Snoopy SITL, powered climb', tp['V_max'] / tp['min_V'], CS, f"{tp['V_max']:.1f} / {tp['min_V']:.1f} m/s"),
         ('Snoopy SITL, zoom climb', tz['V_max'] / tz['min_V'], CS, f"{tz['V_max']:.1f} / {tz['min_V']:.1f} m/s")]
for i, (lab, v, col, t) in enumerate(rowsc): c.barh(i, v - 1, left=1, color=col, alpha=0.9); c.text(v, i, '  ' + t, va='center', fontsize=9)
c.set_yticks(range(len(rowsc))); c.set_yticklabels([r[0] for r in rowsc]); c.set_xlim(1, 3.8); c.set_xlabel('V_max / V_min through one manoeuvre')
c.set_title('(c) Energy trading: speed swing'); c.text(1.02, -0.75, 'Snoopy min speed kept >= 1.15 x free-air stall (11.2 m/s)', fontsize=9, color=CE)
# (d) load factor
rowsd = [('albatross optimal DS cycle (model)', al['n_opt_model'][0], al['n_opt_model'][1], CB, True, 'max n 2.8-3.3, Sachs 2005 [model]'),
         ('Snoopy level 45 deg turn (theory)', 1 / np.cos(np.radians(45)), 1 / np.cos(np.radians(45)), CS, False, 'n = 1.41'),
         ('Snoopy SITL peak, powered', tp['max_n'], tp['max_n'], CS, False, f"{tp['max_n']:.2f}"),
         ('Snoopy SITL peak, zoom', tz['max_n'], tz['max_n'], CS, False, f"{tz['max_n']:.2f}")]
for i, (lab, lo, hi, col, est, t) in enumerate(rowsd):
    if lo == hi: d.plot(lo, i, 'o', color=col, ms=11); d.text(lo, i, '   ' + t, va='center', fontsize=9)
    else: rng(d, i, lo, hi, col, lab, est=est, txt=t)
d.set_yticks(range(len(rowsd))); d.set_yticklabels([r[0] for r in rowsd]); d.set_xlim(1, 4.5); d.set_xlabel('load factor n (g)')
d.set_title('(d) Load factor')
fig.suptitle('Birds over water vs Snoopy pop-up turn (nondimensional; blue = published bird data, orange = Snoopy SITL)', fontsize=14, fontweight='bold')
fig.text(0.01, 0.005, 'Albatross span 3.0 m is an estimate (not in the cited papers). Albatrosses turn only ~50-70 deg per cycle (median 54 deg, Bousquet 2017), '
         'so a 180 deg reversal is ~3 cycles for them; Snoopy does it in one pop-up. Sources: see README.', fontsize=9, color=CE)
fig.tight_layout(rect=(0, 0.02, 1, 0.96)); fig.savefig(OUT, dpi=100); print('wrote', OUT)
