"""Compose the Rev A hybrid h2 README block (numbers read from the JSON results) and prepend it to README.md (h1 + all-PLA text kept below)."""
import os, json, csv
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); A = os.path.join(R, '..', '..', 'analysis')
J = lambda p: json.load(open(os.path.join(R, p)))
m2 = J('reports/snoopy_1to60_revA_hybrid_h2_mass_cg.json'); m1 = J('reports/snoopy_1to60_revA_hybrid_mass_cg.json')
s2 = json.load(open(os.path.join(A, 'stability_1to60/results/stability_revA_hybrid_h2.json'))); s1 = json.load(open(os.path.join(A, 'stability_1to60/results/stability_revA_hybrid.json')))
h2 = json.load(open(os.path.join(A, 'hydrostatics_1to60/results/hydrostatics_revA_hybrid_h2.json'))); h1 = json.load(open(os.path.join(A, 'hydrostatics_1to60/results/hydrostatics_revA_hybrid.json')))
e2 = json.load(open(os.path.join(A, 'electrical_1to60/results/electrical_revA_hybrid_h2.json')))
L = J('reports/snoopy_1to60_revA_hybrid_h2_lightening.json'); HY = J('exports_hybrid_h2/hybrid_params.json')
c2, c1 = s2['configs']['crawl'], s1['configs']['crawl']; r2, r1 = s2['performance']['crawl'], s1['performance']['crawl']; u2, u1 = s2['performance']['run'], s1['performance']['run']
P = e2['pack']; mc2, mc1 = m2['configs'], m1['configs']
f = lambda x, n=1: f'{x:.{n}f}'
rows = '\n'.join(f"| {t['id']} | {t['item']} | **{t['delta_g']:+.1f}** | {t['status']} | {t['basis']} |" for t in L['rows'])
txt = f"""# Project Snoopy — Rev A **hybrid h2** (1:60): lightening + quick-swap battery pass

h2 = the hybrid below (now called h1, kept intact in `exports_hybrid/` and `README_hybrid_h1_archived.md`) with: a smaller 3S 1000 mAh pack on a **tool-free quick-swap battery hatch**, **no paint**, and a printed-part lightening review. CAD: `src/build60h2.py` -> `exports_hybrid_h2/`. Rev - (1:30) files are untouched.

![swap](renders/snoopy_1to60_revA_hybrid_h2_battery_swap_open.png)
![section](renders/snoopy_1to60_revA_hybrid_h2_battery_swap_section.png)

## h2.1 Headline numbers (h2 vs h1)

| | h2 crawl | h2 run (walk/run kit) | h1 crawl |
|---|---|---|---|
| all-up mass | **{f(mc2['crawl']['mass_g'])} g** ({f(mc2['crawl']['mass_g']/28.35)} oz) | {f(mc2['run']['mass_g'])} g | {f(mc1['crawl']['mass_g'])} g |
| wing loading (S = 8.46 dm²) | **{f(r2['wing_loading_g_dm2'])} g/dm²** | {f(u2['wing_loading_g_dm2'])} g/dm² | {f(r1['wing_loading_g_dm2'])} g/dm² |
| CG (no ballast) | **{f(c2['x_cg_mm'])} mm = {f(c2['x_cg_mac']*100)} % MAC** (cradle detent #{m2['battery']['crawl']['cradle_detent_index']}; recommended band 405–421 mm: **inside**) | {f(mc2['run']['cg_mm'][0])} mm = {f(mc2['run']['cg_mac']*100)} % MAC | {f(c1['x_cg_mm'])} mm |
| static margin free air (VLM / classical) | {f(c2['SM_free_air']*100)} % / {f(c2['SM_free_air_classical']*100)} % MAC | | {f(c1['SM_free_air']*100)} % / {f(c1['SM_free_air_classical']*100)} % |
| Irodov (CG ahead of X_θ min in GE) | margin {f(c2['margin_to_X_theta_GE']*100)} % MAC, SSM ok = {c2['irodov_SSM_ok']} -> **stable** | | {f(c1['margin_to_X_theta_GE']*100)} % |
| stall: free / GE / flaps 35° | {f(r2['Vs_free_ms'])} / **{f(r2['Vs_ge_ms'])}** ({f(r2['Vs_ge_ms']*2.237)} mph) / {f(r2['Vs_flap35_ms'])} m/s | {f(u2['Vs_free_ms'])} / {f(u2['Vs_ge_ms'])} / {f(u2['Vs_flap35_ms'])} | {f(r1['Vs_free_ms'])} / {f(r1['Vs_ge_ms'])} / {f(r1['Vs_flap35_ms'])} |
| cruise (same CL) | {f(r2['V_cruise_rec_ms'])} m/s, {f(r2['P_cruise_W'],0)} W | {f(u2['V_cruise_rec_ms'])} m/s | {f(r1['V_cruise_rec_ms'])} m/s |
| T/W static: full / fan 50 % / tail only | **{f(r2['TW_full'],2)} / {f(r2['TW_baseline_fan50'],2)} / {f(r2['TW_tail_only'],2)}** | {f(u2['TW_full'],2)} / {f(u2['TW_baseline_fan50'],2)} / {f(u2['TW_tail_only'],2)} | {f(r1['TW_full'],2)} / {f(r1['TW_baseline_fan50'],2)} / {f(r1['TW_tail_only'],2)} |
| endurance, cruise, 80 % usable | **{f(r2['endurance_min'])} min** on 3S 1000 | {f(u2['endurance_min'])} min | {f(r1['endurance_min'])} min on 3S 1500 |
| GM_T / GM_L at rest | {f(h2['GM_T_mm'],0)} / {f(h2['GM_L_mm'],0)} mm | | {f(h1['GM_T_mm'],0)} / {f(h1['GM_L_mm'],0)} mm |
| reserve buoyancy | {f(h2['reserve_buoyancy_pct'],0)} % | | {f(h1['reserve_buoyancy_pct'],0)} % |

Notes: the mass drop is {f(mc1['crawl']['mass_g']-mc2['crawl']['mass_g'])} g ({f((mc1['crawl']['mass_g']-mc2['crawl']['mass_g'])/mc1['crawl']['mass_g']*100)} %); the 85–95 g/dm² (720–800 g) target is **still not met** (+{f(mc2['crawl']['mass_g']-800,0)} g over the top of the band). T/W falls less than the mass because a 3S 1000 pack sags more (IR 30 vs 20 mΩ assumed, grade A; thrust ~ V², factors base {f(r2['thrust_sag_factors']['base'],3)} / full {f(r2['thrust_sag_factors']['full'],3)} / tail {f(r2['thrust_sag_factors']['tail'],3)}). Endurance falls from 21 to {f(r2['endurance_min'],0)} min because capacity fell by 1/3 and mass only by 5 %: that is the price of the smaller pack. Performance numbers are scaled from the scale-study row (grade A); the outer mould line is unchanged so the aero and stability method carry over.

## h2.2 Pack, connector and margins (all vendor figures: **verify**)

| | |
|---|---|
| pack | CNHL MiniStar 3S 1000 mAh 100C (listing: 28 × 29 × 62 mm ±1–5 mm, **98 g ±5 g**; one retailer lists 128.7 g shipping weight, so weigh the real pack). Out of stock at one listing; any 62 × 29 × 28 class 3S 1000 works, the shoe takes ±2 mm. |
| baseline takeoff (fan 50 %) | **{f(P['baseline']['I_A'])} A = {f(P['baseline']['C'])} C**: margin {f(P['baseline']['margin_vs_listed_cont'],1)}× on the listed 100 C, **{f(P['derated_margin_baseline'],1)}×** on a pessimistic real 40 C; sag {f(P['baseline']['sag_V'],2)} V |
| full-fan takeoff | **{f(P['full']['I_A'])} A = {f(P['full']['C'])} C for ~{f(P['full']['duration_s'],1)} s**: margin {f(P['full']['margin_vs_listed_cont'],1)}× on 100 C, {f(P['full']['margin_vs_listed_burst'],1)}× on the 200 C burst, **{f(P['derated_margin_full'],2)}× on a pessimistic 40 C (marginal, but only ~1.3 s)**; sag {f(P['full']['sag_V'],2)} V |
| connector | **Amass XT90 (blind-mate, vertical)**: 45 A continuous (10 AWG, ΔT < 85 °C) / 90 A short-term, 0.30 mΩ per pair. Margin **{f(P['connector']['margin_cont_vs_baseline'],2)}×** at baseline, **{f(P['connector']['margin_cont_vs_full'],2)}×** at full fan (1.3 s burst; 90 A short-term rating gives 2.2×). XT60 (35 A) would be {f(P['connector']['alt_XT60_margin_full'],2)}× at full fan: rejected. |
| insertion / extraction | **34–64 N (3.5–6.5 kgf)** per the Amass XT90E datasheet class (verify for plain XT90); rated ~100 mating cycles: replace the pair every ~100 swaps, so check the contacts each session. The pull is firm; you hook a pinch tab with two fingers. |
| fall-back | if the pull is too stiff, use an XT60 (lower force, 35 A: only OK with the takeoff fans at ≤ 50 %) (the pack and shoe geometry stay the same, only the plug/socket pair changes). Not applied. |
| spark | the XT90S anti-spark version avoids arcing on the ESC caps; pair choice is yours (+1 g, verify). |

## h2.3 Quick-swap battery system (what is modelled)

- **Separate battery hatch H3** x 344–452 mm, clear opening **43.6 × 102 mm**. The servo/electronics hatch is now **H4** x 456–489 mm with a 4 mm bridge rib between them; opening H3 never exposes the servos, the GPS (moved under the H4 lid) or the ESC/FC.
- **Lid latch: two printed quarter-turn cams, no screws, no tools.** A knob on the lid carries a 46 mm cam bar that turns under the 2 mm ledge (pointer across the boat = locked, along the boat = unlocked and the bar clears the opening). 1 mm closed-cell gasket tape on the ledge. Knobs stand 4.6 mm above the deck (visible deviation D-HY9).
- **Why not magnets (the first idea):** a 6 × 2 mm N52 disc leaves about 57 µT at 60 mm and 12 µT at 100 mm, which is comparable to Earth's field (~50 µT). Several of them in the lid would corrupt the compass in the SAM GPS and cannot be calibrated away reliably as the lid is opened and closed. Cams add 4 g and no magnetic risk. (If you still want magnets: 4 × 6 × 2 mm, keep the GPS at least 150 mm away and recalibrate with the lid closed.)
- **CRADLE (fixed)**: PETG, 17.5 g, rides the M3 lower rails at detent #{m2['battery']['crawl']['cradle_detent_index']} (x0 = {HY['cradle_x0']} mm). It carries the **floating XT90 socket cage** (1.0 mm of float all round, so the plug self-aligns), front and rear guide walls with lead-in funnels, a keyed rear corner and two detent dimples. The cage floor is 1.3 mm above the wing-stub top.
- **SHOE (drop-in)**: PETG, 7.4 g, carries the pack (two Velcro straps through notch pairs), the **XT90 plug on a forward tongue**, two bail posts and a **pinch tab**. The plug is lowered 9 mm into the socket and **seats exactly when the shoe plate lands on the cradle plate (hard stop)**. Two small bumps click into the cradle dimples as a positive detent (~ a few N, grade A) on top of the XT90 friction. Print with supports under the tongue; PETG.
- **Keyed**: the shoe's rear-right corner is chamfered and the cradle has a key block there, so it only goes in one way; the plug is polarised by the XT90 housing.
- **Access**: the shoe (36 mm) passes the 43.6 mm opening with 3.8 mm per side, and the pinch tab is above the pack (clear air fore/aft). You do not get fingers around the pack: you pinch the tab. Interference audit on the CAD (assembled): shoe/cradle, shoe/lid, plug/socket, pack/shoe, cams/lid/shoe, shoe/hull, cage/wing stub: **all 0 mm³** (the cradle's rail nubs overlap the hull rail detents by 7.6 mm³ by design).
- **Swap time (grade A, to be timed by you)**: knobs 2 s, lid off 2 s, pinch-and-pull 3 s, fresh shoe in 3 s, press-click 2 s, lid on 2 s, knobs 2 s = **about 16 s**; target < 30 s on land.
- **Splash**: the lid gasket plus the drip baffle is the same method as H2/H4; the battery hatch has **no vent notches** (the H4 lid vents the bay).
- **Pack count**: planned flight ≈ 10 min (about 2/3 of the {f(r2['endurance_min'],0)} min cruise endurance, leaving takeoff, turns and a landing reserve). A 1C charge of a 1000 mAh pack takes ~50 min. So: **3 packs for a 30–40 min session** (one charging), **4–5 packs for a 1 h+ day** or a charger that does two packs at once. Check each pack's voltage, not the clock.
- One README line only about hot-swap: a true hot swap (backup cell + diode ORing so the bus never drops) was **dropped** because the swap is made powered off between flights.

## h2.4 Mass ledger: grams per item (negative = saved)

Crawl mass h1 {f(L['total_h1_crawl_g'])} g -> h2 **{f(L['total_h2_crawl_g'])} g** ({L['applied_net_g']:+.1f} g net). **Printing is already near its floor**: the hull wall is 1.0 mm LW-PLA (two 0.4 mm lines), and 129 g of solid PLA sits in joints/collars/rails/bosses. Honest answer to "can we cut printed weight?": a few grams at no risk, ~15 g at some risk, and ~25 g only with a CAD rework of the joints. The applied savings are the pack, the paint and the shorter lead, not the printing.

| id | item | grams | status | basis |
|---|---|---|---|---|
{rows}

Reading the table:
- **Applied now: A1–A3 save {L['applied_savings_g']:.1f} g; A4–A7 (quick-swap hardware) cost back {sum(t['delta_g'] for t in L['rows'] if t['status']=='APPLIED (cost)'):+.1f} g.**
- **Best next step: O1 (0.8 mm upper walls, ≈ 10–15 g, print a test coupon and a slam-drop test first), then O5b (rework joint features).** Not applied: needs a print test and a regenerated hull.
- **Do not**: LW-PLA at the joints (O5), bulkhead holes (O6; breaks compartment isolation, the flooding survival in H4 relies on it), PETG→LW sleds on the rails (O4; creep).
- **1.5 mm laser-ply bulkheads (O7)**: ply 0.60 g/cm³ × 1.5 mm is **heavier** than 1.0 mm LW-PLA (+{L['rows'][[t['id'] for t in L['rows']].index('O7')]['delta_g']:.1f} g). They only help if you also cut windows (O8, -18.7 g with the thinner shell), which gives up compartment isolation. Plywood (and the laser) stay useful for foam templates, not for this hull.
- **O9 (EPP 20 g/L)** is the only large non-printed saving left (-13.4 g); softer foam, test the tail first.

## h2.5 What was verified / not

- CAD: 55 parts valid single solids; 23 printed parts fit the bed (`reports/snoopy_1to60_revA_hybrid_h2_bedfit.json`); mass, stability, hydrostatics (all six compartment-flooded cases survive), electrical rerun; `lighten60h2.py` ledger (`reports/..._h2_lightening.{{csv,json}}`).
- Not done: a physical swap-force/ time test, the real pack weight, XT90 insertion force of the pair you buy, a splash test of the cam lid, FreeCAD/fdm-dfam checks of the shoe tongue overhang. **Nothing was bought.**
- Deviations (new): D-HY9 two cam knobs 4.6 mm above the deck and a second small hatch seam (H3/H4); everything else is internal.

---

"""
old = open(os.path.join(R, 'README_hybrid_h1_archived.md')).read()
open(os.path.join(R, 'README.md'), 'w').write(txt + '# ARCHIVED VARIANT: Rev A hybrid **h1** (3S 1500, painted, one long H3 hatch)\n\n' + old.split('\n', 1)[1])
print('README written', len(txt))
