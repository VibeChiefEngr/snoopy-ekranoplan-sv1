"""Writes README.md: Rev A HYBRID (current) on top, the Rev A all-PLA README appended as the archived variant."""
import os, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); AN = os.path.join(ROOT, '..', '..', 'analysis')
J = lambda p: json.load(open(p))
MC = J(os.path.join(ROOT, 'reports', 'snoopy_1to60_revA_hybrid_mass_cg.json')); MA = J(os.path.join(ROOT, 'reports', 'snoopy_1to60_revA_mass_cg.json'))
ST = J(os.path.join(AN, 'stability_1to60', 'results', 'stability_revA_hybrid.json')); HY = J(os.path.join(AN, 'hydrostatics_1to60', 'results', 'hydrostatics_revA_hybrid.json'))
LK = J(os.path.join(AN, 'linkage_1to60', 'results', 'linkage_revA_hybrid.json')); EL = J(os.path.join(AN, 'electrical_1to60', 'results', 'electrical_revA_hybrid.json'))
BF = J(os.path.join(ROOT, 'reports', 'snoopy_1to60_revA_hybrid_bedfit.json')); MAN = J(os.path.join(ROOT, 'exports_hybrid', 'manifest.json'))
P = J(os.path.join(ROOT, 'exports_hybrid', 'hybrid_params.json'))
c, r = ST['configs']['crawl'], ST['configs']['run']; pf, pr = ST['performance']['crawl'], ST['performance']['run']
MAC, XLE = ST['MAC_mm'], ST['X_MAC_LE_mm']
u = HY['upright_survey_mm']; h10 = HY['heel10_survey_mm']; wf = HY['worst_flooded']; wf10 = HY['worst_flooded_heel10_survey_mm']
fl = HY['flooded_one_compartment']; worst_servo = min(fl, key=lambda k: fl[k].get('servo_low', 1e9))
SV = lambda s: s['wing servos: lowest body corner (M3)']; RX = lambda s: [v for k, v in s.items() if k.startswith('rod exits')][0]
L = []; A = L.append
A('# Project Snoopy — Rev A **hybrid** (1:60): printed hull + EPP foam flying surfaces + in-hull servos\n')
A('Rev A hybrid is the current 1:60 configuration. The Rev A all-PLA result is kept unchanged further down as an **archived variant** '
  '(its CAD outputs are copied to `exports_allPLA/`; the original `out/` folder is untouched but `out/` folders can be lost when the box is rebuilt). '
  'Rev - (1:30) files are frozen and were not touched. Grades: **V** vendor/verified, **B** earlier table, **A** estimate, **CAD** from geometry. '
  'Prices and links in the build guide are marked *verify*.\n')
A('![hybrid](renders/snoopy_1to60_revA_hybrid_iso_assembly.png)\n')
A('## H1. Headline numbers (hybrid vs all-PLA)\n')
A('| | Rev A hybrid CRAWL | Rev A hybrid RUN (walk/run kit fitted) | Rev A all-PLA (archived) |\n|---|---|---|---|')
A(f"| all-up mass | **{c['mass_g']:.0f} g** ({c['mass_g'] / 28.35:.1f} oz) | {r['mass_g']:.0f} g | {MA['configs']['crawl']['mass_g']:.0f} g (incl. 52 g ballast) |")
A(f"| wing loading (S = {ST['S_m2'] * 100:.2f} dm²) | **{pf['wing_loading_g_dm2']:.0f} g/dm²** ({pf['wing_loading_g_dm2'] * 0.3277:.0f} oz/ft²) | {pr['wing_loading_g_dm2']:.0f} g/dm² | {MA['configs']['crawl']['mass_g'] / (ST['S_m2'] * 100):.0f} g/dm² |")
A(f"| target 85–95 g/dm² (720–800 g) | **not met: +{c['mass_g'] - 800:.0f} g over the top of the band** (see H3 for the savings menu) | | |")
A(f"| CG | **{c['x_cg_mm']:.1f} mm = {c['x_cg_mac'] * 100:.1f} % MAC** (battery at M3 detent #{MC['battery']['crawl']['detent_index']}) | {r['x_cg_mm']:.1f} mm = {r['x_cg_mac'] * 100:.1f} % MAC | 415.7 mm = 48.3 % MAC |")
A(f"| allowed CG band | {c['allow_fwd_mm']:.0f}–{c['allow_aft_mm']:.0f} mm ({c['allow_fwd_mac'] * 100:.0f}–{c['allow_aft_mac'] * 100:.0f} % MAC) | {r['allow_fwd_mm']:.0f}–{r['allow_aft_mm']:.0f} mm | 398–455 mm |")
A(f"| recommended CG (on X_h, Irodov) | {ST['recommended_cg']['target_mm'][0]:.0f}–{ST['recommended_cg']['target_mm'][1]:.0f} mm ({ST['recommended_cg']['target_mac'][0] * 100:.0f}–{ST['recommended_cg']['target_mac'][1] * 100:.0f} % MAC): **inside** | inside | inside |")
A(f"| static margin out of GE (VLM / classical) | {c['SM_free_air'] * 100:.1f} % / {c['SM_free_air_classical'] * 100:.1f} % MAC | {r['SM_free_air'] * 100:.1f} % / {r['SM_free_air_classical'] * 100:.1f} % | 35.8 % / 29.3 % |")
A(f"| Irodov in GE: X_θ min / CG→X_θ margin / SSM min | {ST['X_theta_min_GE']:.3f} MAC / {c['margin_to_X_theta_GE'] * 100:.1f} % / {ST['SSM_min']:.3f} → **stable** | {r['margin_to_X_theta_GE'] * 100:.1f} % | same aero |")
A(f"| trim at 15.3 / 17 m/s | θ {c['trim_V15.3']['theta_deg']:.1f}°, elevator {c['trim_V15.3']['elevator_surface_deg']:.1f}° / θ {c['trim_V17']['theta_deg']:.1f}°, elevator {c['trim_V17']['elevator_surface_deg']:.1f}° | θ {r['trim_V15.3']['theta_deg']:.1f}° / {r['trim_V17']['theta_deg']:.1f}° | 9.2° / 6.7° |")
A(f"| stall: free air / in GE / flaps 35° | {pf['Vs_free_ms']:.1f} / {pf['Vs_ge_ms']:.1f} / {pf['Vs_flap35_ms']:.1f} m/s ({pf['Vs_ge_ms'] * 2.237:.0f} mph in GE) | {pr['Vs_free_ms']:.1f} / {pr['Vs_ge_ms']:.1f} / {pr['Vs_flap35_ms']:.1f} m/s | |")
A(f"| recommended cruise (same CL as the study) | **{pf['V_cruise_rec_ms']:.1f} m/s ({pf['V_cruise_rec_ms'] * 2.237:.0f} mph)**, ~{pf['P_cruise_W']:.0f} W | {pr['V_cruise_rec_ms']:.1f} m/s | 15.3–17 m/s |")
A(f"| static T/W: full / fan 50 % / tail only | {pf['TW_full']:.2f} / {pf['TW_baseline_fan50']:.2f} / {pf['TW_tail_only']:.2f} | {pr['TW_full']:.2f} / {pr['TW_baseline_fan50']:.2f} / {pr['TW_tail_only']:.2f} | 0.96 / 0.76 / 0.60 |")
A(f"| endurance (3S 1500, cruise) | **~{pf['endurance_min']:.0f} min** | ~{pr['endurance_min']:.0f} min | ~18 min |")
A(f"| servos | **5**: 2× ES08MA II (hull, wing) + 3× ES9051 (fin ×2, outlet) | | 7× ES9051 (4 in the wing) |\n")
A('Performance is scaled from the 1:60 scale-study row (Vs ∝ m^0.5, P ∝ m^1.5, same pack and propulsion; grade A). The aero outer mould line is unchanged, so the '
  'Rev - VLM data and the stability method carry over exactly; only mass and CG changed.\n')
A('## H2. What changed (build split)\n')
A('| Part | Rev A all-PLA | Rev A hybrid |\n|---|---|---|')
A('| hull M1–M5, nose, rails, sleds, hatches | LW-PLA / PETG | same (1.0 mm solid hull bottom kept); M3 gets an upper servo shelf, H3 lengthened to 330–488 mm, both lids get 3 vent notches + drip baffle + 1 mm closed-cell gasket |')
A('| wing centre | W0 printed out to y ±75 | **W0h** printed stub to y ±33 (inside the hull footprint + 3 mm fillet), Ø6 spar sleeves, tongue sockets |')
A('| outer wing, flaps, ailerons | printed shells, 4 servos inside | **EPP 30 g/L hot-wire cores**, laminating film, carbon spar; control surfaces cut from the core; no electronics in the foam |')
A('| wing root | lap tab + screw | **PETG root fitting** (2 mm lightened rib + tongue + linkage tower), 1 M2 nylon screw; wing still detaches |')
A('| floats | printed shells | **solid EPP**, glued + 2 × Ø2 carbon pins to the tip |')
A('| tailplane / elevators / rudder | printed (tailplane split in 2 for the bed) | **EPP** one-piece tailplane halves on Ø3 joiner; elevators/rudder 5 mm EPP sheet; fin stays printed |')
A('| ballast | 52 g crawl dummies | **none**; walk/run pockets kept on the M4 sled (O4 TX + Meshtastic) and the M2 camera shelf |')
A('| battery / ESC layout | battery M2, ESC/FC M3 | **battery on the M3 lower rails** (CG), **ESC/FC + PAB + BEC in M2** (short EDF leads, H2 vents) |')
A('| electrical fixes | XT60, MR30 on EDF, 3 A UBEC | **XT90 + 12 AWG**, **3.5 mm bullets** on the EDF, **5 V 5 A UBEC**, vented lids |\n')
A(f"EPP density 30 g/L (typical aeromodelling grades are ~20 and ~30 g/L, i.e. 1.3 / 1.9 lb/ft³; V: vendor listings). Film: 3 mil PET laminating film on the bottom "
  f"(~75 g/m², from 15.6 g/ft on a 27 in roll, V) and 1.7 mil on top (~42 g/m², A); total film {MC['film_area_dm2']:.0f} dm² → {MC['film_mass_g']:.1f} g incl. 8 % overlap.\n")
A('## H3. Mass / CG (no ballast)\n')
A('| group | hybrid crawl [g] | hybrid run [g] | all-PLA crawl [g] |\n|---|---|---|---|')
oldg = {k: v.get('crawl', 0) for k, v in MA['groups'].items()}
for g, v in sorted(MC['groups'].items(), key=lambda kv: -kv[1].get('run', 0)):
    A(f"| {g} | {v.get('crawl', 0):.1f} | {v.get('run', 0):.1f} | {oldg.get(g, ''):{'.1f' if g in oldg else ''}} |")
A(f"| **total** | **{c['mass_g']:.1f}** | **{r['mass_g']:.1f}** | **{MA['configs']['crawl']['mass_g']:.1f}** |\n")
A(f"CSV: `reports/snoopy_1to60_revA_hybrid_mass_crawl.csv`, `..._run.csv`. Grade split (crawl): " + ', '.join(f'{k} {v:.0f} g' for k, v in MC['grade_split_crawl'].items()) + '.\n')
A(f"Battery: 80 mm sled on the M3 lower rails, aft-most detent #{MC['battery']['crawl']['detent_index']} (sled {MC['battery']['crawl']['sled_front_detent']:.1f}–{MC['battery']['crawl']['sled_front_detent'] + 80:.1f} mm, kept clear of the servo/rod zone aft of 456 mm); "
  f"the ideal pack centre for 48 % MAC would be {MC['battery']['crawl']['x_centre_ideal']:.0f} mm, so the CG sits {(0.48 - c['x_cg_mac']) * MAC:.1f} mm ahead of that, still inside the X_h band. Each detent moves the CG {MC['cg_shift_per_detent_mm']:.2f} mm.\n")
A('**Getting toward 720–800 g (savings menu, not applied; numbers A):** 3S 1000 mAh pack (~100 g; the pack sits at the CG so the CG barely moves) −40 g and endurance ~15 min; '
  'EPP 20 g/L instead of 30 −13 g (softer); 1.7 mil film both sides −5 g; skip the shell paint −8 g; lighter sleds/fin re-print −10 g. All together ≈ 835 g (≈ 99 g/dm²). '
  'Reaching 800 g or less would need lighter propulsion (one contra motor) or thinner printed walls; neither is recommended for a "somewhat durable" water model.\n')
A('## H4. Hydrostatics at rest (hybrid, foam is solid buoyancy)\n')
A(f"Sealed + foam volume {HY['total_sealed_volume_cm3']:.0f} cm³ → reserve buoyancy **{HY['reserve_buoyancy_pct']:.0f} %** (all-PLA 298 %). Floating at {HY['mass_g']:.0f} g: "
  f"heave {HY['upright']['heave_d_mm']:.1f} mm, trim {HY['upright']['trim_deg']:.2f}° bow up, wing bottom {-u['wing bottom TE (immersion -)']:.1f} mm under water, step draft {u['keel at step (draft +)']:.1f} mm, "
  f"deck freeboard {u['deck centreline (min)']:.1f} mm, hatch seams {min(u['H2 hatch seam (z 74)'], u['H3 hatch seam (z 74)']):.0f} mm, EDF intakes {u['EDF intakes (deck)']:.0f} mm. "
  f"**GM_T {HY['GM_T_mm']:.0f} mm, GM_L {HY['GM_L_mm']:.0f} mm.** Asymmetric-load heel {HY['heel_case']['heel_asym_deg']:.2f}° (+wind {HY['heel_case']['heel_asym_plus_wind_deg']:.2f}°).\n")
A('One-compartment flooding (EPP cannot flood; cases are M1–M5 and the W0h stub):\n')
A('| flooded | trim [deg] | min deck [mm] | min hatch seam [mm] | EDF intakes [mm] | wing servos above water [mm] | rod exits above water [mm] | survives |\n|---|---|---|---|---|---|---|---|')
for k, v in fl.items():
    A(f"| {k} | {v['trim_deg']:.2f} | {v['min_deck']:.0f} | {v['min_hatch']:.0f} | {v['intakes']:.0f} | {v['servo_low']:.0f} | {v['rod_exit_low']:.0f} | {'yes' if v['survives'] else 'NO'} |")
A('\n**Servo / seal heights above the water (splash-proof dry bay check):**\n')
A('| condition | wing servos (lowest body corner) | servo horn / rods inside | rod exits (stuffing tubes, z 44) | fin servos | outlet servo | battery top |\n|---|---|---|---|---|---|---|')
for nm, s in (('at rest', u), ('10° heel (forced)', h10), (f"worst flooded ({wf['compartment']}, lowest hatch)", wf['survey_mm']), (f"worst flooded + 10° heel", wf10)):
    A(f"| {nm} | {SV(s):.0f} mm | {s['wing servos: horn / rod (M3, z 44)']:.0f} mm | {RX(s):.0f} mm | {s['fin servos (elevator, lowest)']:.0f} mm | {s['outlet servo (M1, lowest)']:.0f} mm | {s['battery top (M3)']:.0f} mm |")
A(f"\nLowest servo height over all single-compartment floods: {fl[worst_servo]['servo_low']:.0f} mm ({worst_servo} flooded). A 10° heel needs ~{[g for g in HY['GZ_curve'] if g['phi'] == 10][0]['GZ_mm']:.0f} mm × weight of heeling moment, far beyond the asymmetric-load case, so it is a conservative splash check. "
  'Every hull penetration (4 stuffing tubes at z 44 mm, the vent notches under the lid baffles) sits ≥ 25 mm above the water in all cases; there are **no hull penetrations below the waterline**.\n')
A('![waterline](renders/snoopy_1to60_revA_hybrid_waterline_side.png)\n')
A('## H5. In-hull servo linkages\n')
A('![section](renders/snoopy_1to60_revA_hybrid_servo_bay_section.png)\n')
A('Chain per wing side: hull servo horn → 1.2 mm steel lateral rod through a grease-packed 3/2 mm brass stuffing tube (hull side, z 44 mm) → 90° bellcrank in the PETG root tower '
  '→ vertical rod → torque-rod horn inside the wing root → **flap: 3/2 mm carbon tube on the hinge line; aileron: 1.5 mm steel rod running inside the flap tube** (coaxial). '
  'The tower and wing root are wet (free-flooding); only the servo bay is dry. One aileron servo drives both ailerons equal-and-opposite (both rods on one horn arm); one flap servo drives both flaps together (rods on opposite arms).\n')
A('| surface | servo | ratio (surface°/servo°) | full throw | torque needed air / in water [kg·cm] | servo rated | margin air / water | free play ± (pin joints / with ball links) |\n|---|---|---|---|---|---|---|---|')
for n, s in LK['surfaces'].items():
    A(f"| {n} (×{s['n_on_servo']}) | {s['servo']} | {s['ratio']:.2f} | {s['full_deflection_deg']:.0f}° ({s['servo_travel_deg']:.0f}° servo) | {s['T_servo_air_Nm'] / 0.0981:.2f} / {s['T_servo_water_Nm'] / 0.0981:.2f} | {s['T_servo_avail_Nm'] / 0.0981:.1f} | ×{s['margin_air']:.0f} / ×{s['margin_water']:.1f} | {s['slop_pm_deg']:.1f}° / {s['slop_with_ball_links_pm_deg']:.1f}° |")
A(f"\nFriction (A): {LK['assumptions']['F_seal_N']} N per grease-packed seal, {LK['assumptions']['T_bushing_Nm'] * 1000:.1f} mN·m per root bushing, μ {LK['assumptions']['mu']}; water case = surface still in the water at {LK['assumptions']['V_water']} m/s during the run, which sets the wing-servo size (ES08MA II metal gear, 1.6 kg·cm). "
  f"Aileron rod wind-up at full air load {LK['surfaces']['aileron']['windup_deg_at_full_air_load']:.1f}°. Rods: Euler buckling ≥ {min(LK['rod_buckling_N'].values()):.0f} N vs < 2 N loads.\n")
t = [d for d in LK['aileron_differential']['table'] if d['beta_bellcrank_deg'] == 25 and d['beta_horn_deg'] == 15][0]
A(f"**Differential:** 25° skewed bellcrank (8 mm in / 4 mm out) + 15° offset torque-rod horn → **+{t['up_deg']:.0f}° up / −{t['down_deg']:.0f}° down ({t['ratio_up_down']:.2f}:1)** at ±30° servo. "
  'Mirror-image bellcranks on the two sides (rod outboard = aileron up = long stroke). Set 0 % electronic differential; trim end points on the transmitter. Free play: use micro ball links at both bellcrank arms (brings the aileron to about ±0.8°).\n')
A('![linkage](../../analysis/linkage_1to60/plots/snoopy_1to60_revA_hybrid_linkage.png)\n')
A('**Waterproofing concept (splash-proof, not submarine):** servos hang from an upper shelf in M3 (bodies ≥ 31 mm above the water in every case above); rods exit above the static waterline through grease-packed stuffing tubes '
  '(silicone boots are a drop-in alternative); lids gasketed with 1 mm closed-cell tape, vent notches only under drip baffles at the lid high point; no hull penetrations below the waterline. '
  '**Bilge check after every session:** open both hatches, tip the model nose-down then tail-down over a towel, sponge out, and leave the hatches open to dry; a 1 g silica-gel sachet in M3 is cheap insurance. '
  '**Fly-by-wire wing plugs are not used in crawl.** Option for walk: sealed servo-in-wing with IP67 micro connectors at the root (e.g. potted JST-GH or 3-pin waterproof pigtails) if the linkages prove too sloppy.\n')
A('## H6. Electrical (hybrid)\n')
A('![one-line](../../analysis/electrical_1to60/plots/snoopy_1to60_revA_hybrid_one_line.png)\n')
A('| branch | peak A | wire | connector (margin) | part (margin) | flag |\n|---|---|---|---|---|---|')
for b in EL['branches']:
    A(f"| {b['branch']} | {b['I_peak_A']:.1f} | {b['AWG']} AWG, {b['length_m']} m ({b['drop_pct']:.1f} % drop) | {b['connector']} (×{b['conn_margin']:.2f}) | {b['part']} (×{b['part_margin']:.2f}) | {b['flag']} |")
A('\nAll four open items from the all-PLA pass are closed: XT90 main lead (12 AWG), 3.5 mm bullets on the EDF (ESC now 0.15 m from the fan), 5 V 5 A UBEC (all 5 servos stalled + camera ≈ 3.3 A), vent notches + drip baffles on both lids. '
  'Ratings for XT90 / bullets / UBEC are class values: verify on the datasheet of the exact part bought.\n')
A('## H7. Parts, files, bed fit\n')
A('| part | kind | material | size (OBB) [mm] | fits Ender-3 V3 SE |\n|---|---|---|---|---|')
bfd = {b['part']: b for b in BF}
for k, v in MAN.items():
    b = bfd.get(k)
    A(f"| {k} | {v['kind']} | {v['material']} | {' x '.join(f'{x:.0f}' for x in sorted(v['size'], reverse=True))} | {b['how'] if b else ('hot-wire / bought' if v['kind'] in ('foam', 'ref') else '')} |")
A(f"\nAll printed parts: one valid solid each and fit the bed (`reports/snoopy_1to60_revA_hybrid_bedfit.json`). Foam bodies are reference STEP/STL (for checking cores and the templates), not prints.\n")
A('- CAD: `src/build60h.py` (reuses `build60.py`), outputs `exports_hybrid/step`, `exports_hybrid/stl`, `exports_hybrid/manifest.json`, `exports_hybrid/snoopy_1to60_revA_hybrid_assembly.step`, `exports_hybrid/hybrid_params.json`')
A('- mass: `src/mass60h.py` → `reports/snoopy_1to60_revA_hybrid_mass_*.csv/json`; bed fit `src/bedfit60h.py`; renders `src/render60h.py` → `renders/snoopy_1to60_revA_hybrid_*.png`')
A('- stability `analysis/stability_1to60/src/stability60h.py`; hydrostatics `analysis/hydrostatics_1to60/src/hydro60h.py`; linkages `analysis/linkage_1to60/src/linkage60.py`; electrical `analysis/electrical_1to60/src/elec60h.py`')
A('- laser hot-wire templates + spar jig: `<repo>/laser_snoopy_hybrid/` (SVG/DXF/PNG)')
A('- beginner build guide: `<repo>/build-guide-hybrid/Project_Snoopy_RevA_hybrid_build_guide.md` + `.pdf`\n')
A('## H8. Deviations from the A-90 (hybrid, cumulative)\n')
for d in ['D-HY1 Wing, floats, tailplane, elevators and rudder are film-covered EPP (same outer mould line; slightly textured surface, softer edges).',
          'D-HY2 Two external PETG root linkage towers (≈ 12 × 34 × 48 mm each) on the wing top at the trailing-edge root. Not on the A-90; the most visible change.',
          'D-HY3 Visible spanwise seam at y ±33 mm (printed stub / foam panel joint).',
          'D-HY4 Flaps/ailerons on hinge-line torque rods with film/tape hinges (A-90 internal mechanisms differ; not visible).',
          'D-HY5 Floats glued on (not detachable).',
          'D-HY6 Elevators/rudder are flat 5 mm EPP with bevelled edges, not true NACA sections.',
          'D-HY7 Hatch H3 lengthened to 330–488 mm; vent notches on both lids (small, on the top).',
          'D-HY8 Internal layout swap: battery in M3, ESC/FC/PAB/BEC in M2 (not visible).',
          'D-TP (tailplane split for the bed) is **retired**: the foam tailplane is one piece per side. D-NAC (nacelle radius) and the other all-PLA deviations still apply.']:
    A(f'- {d}')
A('\n## H9. Assumptions and open items (hybrid)\n')
for d in ['EPP at 30 g/L; weigh your sheet: ±5 g/L changes the foam mass by ±7 g.',
          'Film masses: 3 mil from a vendor figure (V); 1.7 mil scaled (A).',
          'Hinge-moment coefficients, seal friction and joint clearances are estimates (A); bench-measure servo current at full throw after assembly (< 0.4 A each expected).',
          'The water-load case (surfaces in the water at 2.5 m/s) is an estimate; keep flaps at ≤ 15° until the hull is on the step.',
          'ES08MA II torque/backlash from catalog/estimate; verify. The 5 A UBEC mass (15 g) is a class value.',
          'Not run: FreeCAD / cadquery-part-to-print / fdm-dfam checks on the new printed parts (root fittings print flat, rib down, PETG; towers are thin walled - check them in the slicer).',
          'Performance is scaled from the scale-study row; no new aero/propulsion run was needed because the outer mould line is unchanged.']:
    A(f'- {d}')
A('\n---\n\n# ARCHIVED VARIANT: Rev A all-PLA (1:60)\n')
A('Unchanged text of the all-PLA pass, kept for reference. Its CAD outputs are copied to `exports_allPLA/` (the `out/` paths below still exist but can be lost when the box is rebuilt).\n')
arch = open(os.path.join(ROOT, 'README_allPLA_archived.md')).read()
arch = re.sub(r'^# ', '## [all-PLA] ', arch, count=1, flags=re.M)
open(os.path.join(ROOT, 'README.md'), 'w').write('\n'.join(L) + '\n' + arch)
print('README written', len(L))
