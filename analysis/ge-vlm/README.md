# Ground-effect vortex-lattice model: 1:30 A-90 Orlyonok

Linear potential-flow VLM (vortex rings plus a mirror-image ground plane) for the 1:30 Orlyonok
model. It covers the wing alone, tip-float endplates at several gaps, and the high T-tail. The results
are checked against free-air theory, AeroSandbox, Wieselsberger's ground-effect fit, and
Rozhdestvensky (2000) eq. 9.30 and Figs 9.4/9.5 (our notes in `../../reference/book/`).
Built 2026-12-02. All units are SI. h = trailing-edge clearance / MAC (lowest TE point).

## Bottom line
| item | result |
|---|---|
| **Cruise height** | **h_TE ≈ 0.15 MAC ≈ 50 mm** (band 40–65 mm, h = 0.12–0.20). Floor about 0.06 MAC (20 mm). Don't plan routine flight below 0.1 (33 mm) until height-hold is proven on logs. |
| **L/D, complete model** (C_x0 ≈ 0.037, CL 0.6–0.8) | free air ≈ 8.5–9 → **≈ 13–16 at h = 0.10–0.20 with floats** (13.3 at CL 0.6, h = 0.15; 14.1 at h = 0.05). Without floats: 12.1 at h = 0.15. |
| **L/D, wing alone** (C_x0 0.012, CL 0.6) | 30 (h = 0.15, floats with gap 0.025) / 24 (no floats). Book-style "K_max" numbers need CL_opt > 1 and are not reachable at Re 3×10⁵. |
| **Stability (Irodov)** | **Wing alone is unstable at every h** (SSM = x_h − x_θ ≈ −0.07 to −0.10 MAC). No CG fixes that (book p295). **With the A-90-proportion T-tail it's stable**: SSM ≈ +0.29 to +0.31 MAC (about 100 mm) for h = 0.04–0.3, with C_y^h < 0 everywhere. About the CG at 0.45 MAC, SSM ≈ +0.25 to +0.29 MAC. The margin decays out of GE (0.08 at h = 1; ≈ 0 at h = 1, θ = 6°). |
| **CG** | With −2° tail incidence, trim at θ = 4° needs the **CG at 0.44–0.47 MAC aft of the MAC LE** (≈ 210 mm aft of the root LE). That is just aft of the centre of height (X_h ≈ 0.41–0.46) and well ahead of the centre of pitch (X_θ ≈ 0.73–0.80), so both Irodov conditions hold. |
| **Endplates (floats)** | They give a real but modest gain in linear VLM: μ at h = 0.1 goes 3.3 (none) → 4.3 / 4.9 / 5.2 for gap 0.05 / 0.025 / 0.015 MAC. That is +7–9 % L/D for the complete model. The book shows much stronger gap sensitivity (see Discrepancies). |
| **Height–speed binding** (eq. 11.69, CG at 0.45, h = 0.1) | About +14 mm of trim height per +1 m/s near 15 m/s: speeding up climbs. Use it as a throttle → height feedforward term. Note: as transcribed in our notes, (11.69) has U₀ in the numerator, which isn't dimensionally consistent with C_y ∝ 1/U². I used dh/dU₀ = 2C_y/(U₀C_y^h)·(x_cg−x_θ)/(x_θ−x_h), giving +0.044 MAC per m/s. Re-check the page image. |

Best plot to show: **`plots/2_LD_vs_h.png`** (L/D vs h with the mm axis). For stability use
`plots/3_aero_centres_vs_h.png`.

## Files
| file | what |
|---|---|
| `gevlm.py` | numpy vortex-ring VLM with ground images. Kutta–Joukowski forces on every bound segment, Trefftz-plane induced drag (with images). |
| `geometry.py` | A-90 1:30 geometry, endplates, T-tail, pitch/height placement |
| `analysis.py` | one case → coefficients; central-difference θ and h derivatives → X_θ, X_h, SSM |
| `validate.py` | free-air and ground validation → `results/validation.json` |
| `run_sweep.py` | full sweep (7 A-90 configs × 14 h + free air, plus rectangular-wing book cases) → `results/sweep.json`, `results/book_figs.json` (≈ 75 min on 5 cores) |
| `drag_buildup.py` | C_x0 component build-up at 15 m/s |
| `postprocess.py` | tables and plots 1–4 → `results/summary_table.csv`, `results/book_compare.json` |
| `plot_geometry.py` | plot 5 |
| `make_summary_pdf.py` | `summary.pdf` (summary page plus all plots) |
| `run_all.sh` | whole pipeline |
| `summary.md`, `summary.pdf` | short summary |
| `sources/` | downloaded public papers used for geometry and context |

Plots: `plots/1_mu_vs_h.png`, `plots/2_LD_vs_h.png`, `plots/3_aero_centres_vs_h.png`,
`plots/4_endplate_gap.png`, `plots/5_geometry_3d.png`.

## 1. Geometry, with sources and assumptions
Published full-scale data:
- Span 31.5 m, wing area 304–304.6 m², length 58.1 m, height 16.3 m, max mass 140 t, cruise 350–370 km/h. Sources: [en.wikipedia A-90](https://en.wikipedia.org/wiki/A-90_Orlyonok), [aveaprom.ru](http://www.aveaprom.ru/drugie-ekran-orl.php), [Old Machine Press](https://oldmachinepress.com/2019/11/20/alexeyev-sm-6-and-a-90-orlyonok-ekranoplans/).
- Wing aspect ratio 3.25 and **sweep 15°**: [ru.wikipedia](https://ru.wikipedia.org/wiki/Орлёнок_(экраноплан)) and aveaprom.ru. Old Machine Press says AR 3.0.
- **Horizontal stabiliser 121 m²**: [fr.wikipedia](https://fr.wikipedia.org/wiki/A-90_Orlyonok), citing the ARPA *Wingship Investigation* (1994).
- Tip floats act as "aerodynamic and planing endplates", there is a T-tail, and the stabiliser is large "for stable flight at various heights": АэроХобби 1992-02 (razlib.ru), quoted in search results. Filippone & Selig, AIAA-98-0761 (`sources/`) describe "small tip skegs, TE flaps; tapered and swept tailplane with zero dihedral".
- Operating height 0.5–5 m (Old Machine Press). Zammit et al. 2024 (`sources/zammit2024.pdf`) use h_TE/c_m = 0.4 ≈ 4.2 m, which implies c_m ≈ 10.5 m.

1:30 model as modelled:

| quantity | value | basis |
|---|---|---|
| span b | 1.050 m | 31.5/30 |
| area S | 0.3384 m² | 304.6/900 |
| AR λ | 3.26 | b²/S |
| mean chord S/b | 0.322 m | |
| taper ratio | 0.65 (root 0.391, tip 0.254 m) | **assumed**, from photos; not published |
| MAC (reference chord) | **0.327 m**, LE 65 mm aft of root LE | from the taper |
| LE sweep | 15° | published |
| dihedral/anhedral | 0° | **assumed** (looks flat in photos) |
| airfoil | flat plate (camber/thickness not modelled) | VLM limitation |
| tail area | 0.1344 m² (121 m² full) | published |
| tail AR / taper / LE sweep | 2.5 / 0.5 / 30° → span 0.58 m, MAC 0.24 m | **assumed** |
| tail arm (wing MAC c/4 → tail MAC c/4) | 0.867 m (26 m full) | **assumed** from side-view proportions |
| tail height above wing TE plane | 0.367 m (11 m full) | **assumed** (T-tail on fin top) |
| tail incidence | −2° relative to wing chord | **assumed** (sets trim CG only) |
| tail volume V_H | 1.05 | result of the above |
| endplates (floats) | vertical plates under the tip chord, bottom edge level at gap δ_ep·MAC above the water | idealised floats |
| fuselage/hull, fin | not modelled | see limitations |

## 2. Method and validation
- Vortex-ring lattice (Katz & Plotkin): ring leading segment at panel 1/4, collocation point at 3/4, flat wake parallel to the ground to 60 lengths downstream. Every segment is mirrored at z → −z with −Γ (ground plane). Mesh: wing 24 chordwise × 28 spanwise (cosine) for h < 0.2 and 16 × 28 above; endplates 6 vertical; tail 8 × 16. At h = 0.03, refining from 24 to 48 chordwise panels changes CL by < 0.5 % and CDi by 1.2 %.
- Geometry is "exact": panels sit at their true pitched positions, so θ and h are real geometric changes. h is held at the lowest TE point. θ derivatives are taken at constant h (TE reference, as in the book). Central differences use ±0.25° and ±5 % h.
- **Lift and moment**: Kutta–Joukowski with the full local velocity, which captures the ground-image bound-vortex effect. (The Trefftz lift ρVΣΓ is wrong in GE because the ground carries part of the momentum; it is reported only as a check.) **Induced drag**: Trefftz plane with images (primary). The near-field drag is shown as the uncertainty band for no-endplate wings. It gives μ 0–11 % higher. For endplate configs the near-field drag excludes endplate forces, so it isn't comparable and isn't plotted.
- Endplate KJ forces are dropped from lift and moment. The z-force there is potential-flow suction at the sharp bottom edge, about −0.05 to −0.12 in CL, which a real sharp float keel won't hold. This is a judgement call worth ±5–15 % on CL with floats.
- **Validation** (`results/validation.json`):
  - Free air, rectangular AR 6: CL_α = 4.27/rad and e = 1.01. AeroSandbox VLM on the same wing gives 4.28 and 1.01 (agreement within 0.2 %). AR 3.26: 3.34 vs AeroSandbox 3.34.
  - Lifting line and Helmbold give 4.53 (AR 6) and 3.52 (AR 3.26). Our VLM is 5–6 % lower. That is a known VLM-vs-lifting-line difference, and CL_α still drifts down about 1 % with finer spanwise meshes (e slightly > 1 is the same discretisation effect).
  - Ground, AR 6, CDi/CDi_free at equal CL: 0.467 / 0.663 / 0.836 at h/b = 0.09 / 0.18 / 0.34, against Wieselsberger's 0.493 / 0.673 / 0.847 (within 2–5 %). At h/b = 0.025 the result is 0.143, matching McCormick's fit (0.142); that point is outside Wieselsberger's fitted range.

## 3. Key results (A-90 planform; full table in `results/summary_table.csv`)
θ = 4° unless noted. μ = CL²/(πλ·CDi) from a CL² fit over θ = 2–8°. L/D at CL 0.6 uses the complete-model C_x0 = 0.037.

| h (MAC) | h (mm) | CL, wing | μ, wing | μ, gap 0.025 | L/D wing+T | L/D EP0.025+T | X_θ / X_h / SSM, W+T | X_θ / X_h / SSM, EP0.025+T |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 16 | 0.62 | 5.2 | 6.6 | 13.6 | 14.1 | 0.80/0.41/+0.39 | 0.78/0.49/+0.29 |
| 0.07 | 23 | 0.56 | 4.1 | 5.6 | 13.2 | 13.8 | 0.77/0.41/+0.36 | 0.75/0.46/+0.30 |
| 0.10 | 33 | 0.50 | 3.3 | 4.9 | 12.7 | 13.5 | 0.75/0.41/+0.34 | 0.74/0.43/+0.30 |
| 0.15 | 49 | 0.43 | 2.7 | 4.4 | 12.1 | 13.3 | 0.75/0.41/+0.33 | 0.73/0.42/+0.31 |
| 0.20 | 65 | 0.39 | 2.3 | 4.3 | 11.6 | 13.2 | 0.75/0.42/+0.32 | 0.73/0.42/+0.31 |
| free air | – | 0.24 | 1.04 | – | ≈ 8.8 | – | X_θ = 0.74 | – |

X values are measured aft of the wing-MAC LE, in MAC. The wing alone has X_θ ≈ 0.26 and X_h ≈ 0.35, giving SSM ≈ −0.08 (unstable). Endplates move both centres aft by about 0.07 and leave the wing-alone SSM negative.

CL_α rises from 3.4/rad (free air) to about 4.6 at h = 0.1. dCL/dh ≈ −1.7 at h = 0.1 and −4.2 at h = 0.03 (strong height stiffness).

**Speeds:** V = √(2mg/(ρ S CL)). A 3 kg model flies at 15.4 m/s at CL 0.6 (13.3 m/s at CL 0.8). The Froude-scaled 5.2 kg model needs 20 m/s at CL 0.6. Re = 2.7–4.5×10⁵ on the MAC.

**C_x0 build-up** (`drag_buildup.py`, 15 m/s, referred to S):
- wing 0.0099 (½ laminar)
- hull 0.0116 (boxy, planing steps)
- tail 0.0043
- fin 0.0026
- floats 0.0008
- misc (nacelle, nose EDFs, gaps) 0.004
- +10 % interference

**Total ≈ 0.037.** Uncertainty is about ±25 %, and L/D scales roughly as 1/√C_x0 at the optimum and less at CL 0.6. A low-Re wing alone is about 0.012.

## 4. Comparison with the book and rozh_ge.py
- **μ(h) vs eq. 9.30** (`rozh_ge.mu`, λ = 3.26):
  - VLM vs rozh: h = 0.03 → 8.0 vs 11.1; 0.05 → 5.2 vs 6.6; **0.10 → 3.31 vs 3.32 (match)**; 0.20 → 2.3 vs 1.7.
  - Eq. 9.30 is asymptotic and ∝ 1/h. The VLM goes roughly as h^−0.5 between 0.03 and 0.2, so the two cross near h ≈ 0.1. Above about 0.15 the asymptotic formula under-predicts (it → 0 as h → ∞); use VLM there. Below 0.07 the VLM is lower, partly because the fit spans θ = 2–8°: at 8° the LE is 0.14c higher than the TE, so the mean gap is much larger than h.
  - For λ = 1 (the open spot-check from orlyonok-applications.md): rozh gives μ = 1.06 at h = 0.1 and 3.5 at h = 0.03, against VLM 1.53 and 2.1. The same crossover holds; the spot-check is now done.
- **Fig 9.5** (rectangle, λ = 1, h = 0.1, with the book-implied C_x0 = 0.0047 = C_y,opt/2K):
  - VLM K_max: 28.6 / 26.9 / 25.8 for gaps 0.015 / 0.025 / 0.035 (16.7 with no endplates).
  - Book solid lines (no leak contraction): about 31 / 23 / 19. Dashed lines (with contraction): about 41.5 / 30.5 / 25.
  - **The trend direction agrees, but the VLM's gap sensitivity is about 4× weaker.** Correction to our notes: "K≈40 at 0.015 vs ≈30 at 0.025" are the *dashed* (contraction) values. The solid pair is about 31 vs 23.
- **Fig 9.4** (λ = 0.8, read as an endplate 0.06 deep, so gap = h − 0.06; C_x0 = 0.0052): VLM K_max 26.5 / 25.1 / 24.1 / 22.7 at h = 0.07 / 0.075 / 0.08 / 0.09, against the book's 35.5 / 26.5 / 21.5 / 15. Linear VLM gets the middle right but **cannot reproduce the steep 35 → 15 collapse**.
- Why: the book's extreme-GE theory resolves the channel flow under the wing and the jet through the endplate gap (nonlinear in θ/h, with the contraction coefficient). Its Re is 1.3–6×10⁶. The VLM treats the gap only as a vortex-sheet edge with an image. The plausible reading is that the **real gap effect is stronger than the VLM says**. So keep the float keels sharp and low anyway: the book suggests a bigger payoff than the VLM credits.

## 5. Limitations (read before trusting a number below h = 0.1)
- **Linear, inviscid, thin, flat plate.** Thickness, camber, and the lower-surface shape dominate extreme GE (the 2-D channel result C_y = θ/(h+θ) vs the linear θ/h). Reflex and S-camber change X_h and X_θ by tenths of a chord (book Fig 11.1). Treat h < 0.1 results as trends only.
- No viscous effects: no flow separation, no LE-suction loss at low Re (book Figs 9.7–9.8), and no stall. CL_opt from the drag polar comes out > 1 and is not achievable, which is why L/D is quoted at CL 0.6–0.8.
- Rigid flat wake: no wake roll-up and no wake deflection toward the ground.
- No hull or fin. A hull typically moves X_θ forward by a few % MAC and reduces the margin, so keep ≥ 0.1 MAC in reserve. Bridging and blockage under the hull centre-section is ignored.
- Fixed-gap endplates grow to (h − gap) deep as h rises. Above h ≈ 0.3 that is no longer the A-90 float, so plots cut endplate curves at 0.3. Real floats have a fixed depth: at the recommended 50 mm cruise height, a gap of 0.025–0.05 MAC means float keels hanging about 34–42 mm below the TE.
- Calm water only, so waves aren't modelled. Pond ripples of 10–20 mm are a large fraction of h at the 1:30 scale. That argues for 50 mm rather than 20–30 mm.
- The geometry assumptions (taper, tail span/arm/height, dihedral, incidence) are mine. Re-run with measured drawings when you have them; only `geometry.py` needs editing.

## 6. What to do with it
- Build the T-tail at full A-90 proportion (V_H ≈ 1.05). It is the entire stability margin.
- Put the CG at 0.42–0.47 MAC aft of the MAC LE (≈ 200–220 mm aft of the root LE). Never put it aft of about 0.7.
- Set ArduPilot terrain/rangefinder hold at 50 mm TE clearance (sensor offset to the TE). Log h and speed to check the binding slope (+14 mm per m/s).
- Next steps: add thickness and camber with a 2-D panel method plus images, or run CFD (the GPU rig) at h < 0.1. Then export CL, Cm, CD(h, θ) tables from this code for a JSBSim/SITL GE aero model.

## 7. Rev 2.1 re-run (rev 2 tail: b 0.876 m, S_t 0.1347 m^2, AR 5.7, 45 deg LE sweep, z 362 mm) - Dec 03
Files: `geometry_rev2.py` (patches geometry), `run_rev2.py` -> `results_rev2/sweep_rev2.json` (166 cases), `analysis_rev2.py` -> `results_rev2/stability_rev2.json`, `plots_rev2/stability_rev2.png`, `plot_side_cg.py` -> `plots_rev2/side_view_cg_np.png`.
- Centre of pitch (neutral point) X_theta: W+T 0.89-0.90 MAC at h/MAC 0.15 (alpha 4-6 deg: 0.89 -> 0.98), wing+floats+T 0.855-0.93; worst case over h 0.04-0.3 and both configs 0.855 MAC (x = 953 mm). Rev 1 was 0.74.
- Centre of height X_h 0.42-0.52 MAC (h 0.1-0.2). SSM = X_theta - X_h = +0.39 MAC minimum (+0.43-0.47 at h 0.15); rev 1 +0.30.
- Allowable CG (stick-fixed, hull reserve 0.10 MAC): aft 0.755 MAC (x 921 mm); forward 0.39 MAC (x 801 mm) where trim needs half the elevator authority (+-15 deg surface, tau 0.5); includes the thrust-line (nacelle 0.30 m above CG) nose-down moment. Elevator-neutral CG with the tail at -2 deg: 0.72 MAC; with the -4 deg tail built into the CAD: ~0.52.
- Design CG 843.6 mm = 0.520 MAC: 0.335 MAC (110 mm) ahead of the neutral point, inside the band, needs tail incidence -4.2 deg at h 0.15 (-3.6 at h 0.10, -4.6 at h 0.20) -> CAD tail built at -4 deg, elevator trim ~ -0.5 deg surface.
