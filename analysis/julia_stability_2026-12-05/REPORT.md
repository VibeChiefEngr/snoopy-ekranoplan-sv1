# AEB-40 step 1 — independent CG and longitudinal stability check, Project Snoopy (1:40 A-90, all-printed)

Date: 2026-12-05. Code: Julia 1.13.4 on the compute node (`~/snoopy/julia_stability/`), own vortex-ring lattice plus an analytic cross-check. Independent of the Dyad run (that run's tail was undersized, so it is not used as a reference).
Step 2 (hardware CAD) was **not** started.

## 1. Bottom line

* **Recommended CG band: 40–48 % MAC = 618–637 mm from the bow. Target 44–46 % MAC = 627–633 mm.**
  (x_mm = 520.74 + p · 243.05, p = fraction of MAC. MAC LE is at 520.74 mm; MAC = 243.05 mm.)
* Static pitch stability is not the limit. The worst-case pitch static margin is ≥ 5 % MAC up to 66 % MAC (681 mm).
  The limit is the **height/speed (heave) oscillation**. In the quasi-steady model it grows slowly at 10 m/s, h/c 0.15 once the CG is aft of about 46 % MAC. Don't go aft of 50 % (642 mm) until height hold has been flown.
* Irodov height criterion: **satisfied** (x_h ahead of x_NP) for **h/c ≤ about 0.7**. Margin (x_NP − x_h)/MAC is +0.45 at h/c 0.15 and +0.15 at 0.5. It is negative above h/c ≈ 0.72 (about 175 mm of wing-TE height). There ∂CL/∂h tends to zero and the criterion stops meaning anything, and no CG can fix that. The wing alone is Irodov-unstable at all heights. The tail gives the stability.
* Current CG against that band:

| Config | AUW g | CG mm | % MAC | Verdict | Nose ballast to 46 % | to 44 % |
|---|---|---|---|---|---|---|
| LW design (≈1363 g, 3S1300) | 1362.8 | 642.1 | 49.9 | aft edge, OK for first flight but marginal | +22.7 g | +34.6 g |
| **v4 hull (1.2 mm) at LW density, current CAD** | 1534.3 | 636.3 | 47.6 | OK, aft half of the band | +10.1 g | +23.4 g |
| v4 hull + 0.8 mm wing panels only (+135 g in the wings) | 1669.3 | 635.7 | 47.3 | OK | +9.3 g | +23.6 g |
| Option B (≈1594 g build as in the DfAM, here 1586.8 g) | 1586.8 | 655.0 | 55.2 | **outside**; dynamics bad | +62.2 g | +76.3 g |
| v4 hull + Option B (likely final) | 1709.3 | 651.6 | 53.8 | **outside** | +56.8 g | +71.9 g |

  (Existing nose ballast in the CSV is already 12 g. The ballast figures are extra mass at the nose.) A 3S1300 battery cannot go further forward (front stop), so a shift is not an option.
  Option B puts about 29 g of extra wall thickness on the tail panels, fin and floats, all aft of the CG. That is what moves the CG to 54–55 %. Thickening the wing panels only keeps 47 %.
* Eigenvalues at the current CG (v4, 47.6 %): the short period is well damped everywhere (ωn 8.6–13 rad/s, ζ 0.52–0.63). The heave pair is neutral to slightly unstable at 10 m/s, h/c 0.15 (+0.023 ± 5.3 i /s, so doubling takes ≈ 30 s) and clearly unstable at 12 m/s and h/c 0.15 (+0.42 ± 7.4 i, doubling in 1.7 s). It is stable at h/c ≥ 0.3 up to 10–11 m/s, and at h/c ≥ 0.5 up to 12 m/s. A quasi-steady model has no unsteady ground-effect damping, so treat the pair as marginal and model-sensitive. The sign is robust to the thrust model but not to unmodelled damping. Add height and pitch-rate damping in the flight controller.
* **CAD change before printing: tail incidence −4° → about −2.5°, adjustable (shim).** Everything else is OK (see §9).

## 2. Assumptions and inputs (units)

Frame: x aft from the bow, y to port, z up; z = 0 is the flat wing underside (CAD datum). +My is nose up. SI inside the code.

| Item | Value |
|---|---|
| Air density ρ, g | 1.225 kg/m³, 9.80665 m/s² |
| Wing S, b, MAC, AR | 0.24896 m², 1.0395 m, 0.24305 m, 4.34 |
| Wing AC (free-air lattice) / MAC LE | 581.5 mm (22.8 % MAC, half-chord line) / 520.74 mm; TE at the MAC 763.8 mm |
| Tail S_t, b_t, AR_t, sweep | 0.09846 m², 0.74898 m, 5.70, 45° |
| Tail AC, arm l_t, height above CG | 1274.0 mm, 692.5 mm, z_t = 185 mm (CG z ≈ 84 mm, so tail plane z ≈ 270 mm above the wing underside) |
| Tail volume V_H | 1.127 |
| Thrust line | nacelle axis 311 mm above the wing underside (about 227 mm above the v4 CG); thrust moment −T·(311 mm − z_cg), nose-down for thrust above the CG |
| Wing incidence / tail incidence in CAD | 0° / −4° |
| Wing zero-lift angle α0L | −4° (camber assumption) |
| Wing pitching moment Cm0 (about the quarter chord, nose-down) | −0.07 |
| Elevator effectiveness τ_e, throw | 0.5, ±20° |
| Tail dynamic-pressure ratio η_t | 1.0 |
| CD0 (parasitic, acts at CG height) | 0.045 |
| CLmax wing / tail | 1.25 / 0.9 (stall flag only, no stalled aerodynamics) |
| Thrust lapse | T(V) = T0 (22 − V)/(22 − V0) (throttle fixed) |
| Hull clearance | measured at the lowest of floats (x 479–768 mm, bottom −21.75 mm) and the hull keel stations. h/c = height of the wing TE (at the MAC) above the water over c = MAC |
| Ground | flat rigid water surface at z = −h. Wake flat and parallel to the ground |
| Ballast location | nose, 60 mm from the bow (check against the nose ballast pocket) |
| Mass roll-up | point masses from the CAD CSV and `hull_v4_parts.tsv` (v4 hull at 1.2 mm from the part volumes at LW density), plus own-inertia boxes by part type (±20 %) |
| Config definitions | LW design: `mass_design_lw_3S1300.tsv`. v4: LW design with the v4 hull volumes. Option B: +135 g on the wing and tail panels, +49 g on rigid parts, +40 g on joints, spread pro rata |
| Hyper PLA | only used to check the CAD CG (not flyable at 1995 g) |

The roll-up reproduces the CAD numbers: LW 1362.8 g / 642.1 mm (CAD 1362.9 g / 642.3 mm); v4 1534.3 g / 636.3 mm (CAD 1534.4 g / 636.5 mm). The DfAM "1369 g" is about 6 g above the CSV sum (1362.9 g).

## 3. Method

* **Lattice** (Katz & Plotkin vortex rings, written from scratch in `src/vlm.jl`): flat wing plus flat T-tail. Bound vortex at ¼ chord, collocation at ¾ chord, wake along +x. Ground effect by mirror images (z → −z, Γ → −Γ). Forces by Kutta–Joukowski on segments. Camber and elevator deflection act as a boundary-condition tilt (wing +4°, tail τ_e·δe). Wing Cm0 enters as a pure couple. Mesh: wing 24×6, tail 16×4 (208 rings). Results for h/c < 0.1 are under-resolved (panel 40 mm against h of 12–24 mm). They are in the CSV but not plotted.
* **Hull**: Munk-type moment (DATCOM integral). dCm/dα of the hull is 0.1877 /rad nose-up, worth about −3.8 % MAC of NP, with wing upwash factors (1 + 0.3 x/x_LE ahead, 1 under, 1 − 0.5 aft).
* **Neutral points**: moments about the CG (rotation at constant CG height) give the true short-period NP (NP_cg, primary). Moments about the ground-fixed TE pivot give the classic Irodov centres x_θ and x_h. The exact Irodov margin uses x_h and x_NP, both about the CG, so it is (NP_cg − x_h_cg)/MAC. The CG position only enters through the requirement NP_cg > x_cg.
* **Analytic cross-check** (`aero.jl`, `analytic_np`): Helmbold lifting line with half-chord sweep (a_w 3.99, a_t 3.74 /rad), Wieselsberger/McCormick ground factor, an equivalent horseshoe with images for the downwash at the tail, DATCOM free-air ε_α = 0.348.
* **Trim**: unknowns α and δe, Newton iteration. T = drag (lattice Fx plus q S CD0). **Linearisation**: five wind-axes states [V, γ, q, θ, h_cg] with α = θ − γ. Stick and throttle fixed. Tail-based q and α̇ derivatives. Numerical Jacobian from the lattice.

### Validation (`validate.jl`)
* Free-air rectangular AR 6: CLα 4.309 /rad, e = 1.02 (theory ≈ 4.3).
* Induced-drag ratio in ground effect against the 33(h/b)^1.5 fit: h/b 0.09 0.473 vs 0.471; 0.18 0.677 vs 0.716; 0.34 0.838 vs 0.867. The (16h/b)² form is 0.675/0.892/0.967, noticeably higher.
* Snoopy wing alone, free air: CLα 3.85 (Helmbold 3.94), AC 22.8 % MAC.
* Mesh convergence of NP_cg (coarse / base / fine): h/c 0.15 95.8 / 95.5 / 95.5 %; h/c 0.5 83.8 / 83.5 / 83.4 %; free air 71.5 / 71.2 / 71.2 %. x_h moves about ±2 % MAC (46.9 / 50.5 / 51.9 %).

## 4. Mass, CG, inertia (`outputs/mass_cg_rollup.csv`)

| Config | AUW g | CG mm | % MAC | z_cg mm | Ixx | Iyy | Izz (kg·m²) | k_y/L |
|---|---|---|---|---|---|---|---|---|
| LW design | 1362.8 | 642.1 | 49.9 | 86.9 | 0.0530 | 0.1538 | 0.1813 | 0.292 |
| v4 | 1534.3 | 636.3 | 47.6 | 84.0 | 0.0535 | 0.1670 | 0.1942 | 0.287 |
| v4 + wing panels B | 1669.3 | 635.7 | 47.3 | 78.3 | 0.0649 | 0.1687 | 0.2060 | 0.276 |
| Option B | 1586.8 | 655.0 | 55.2 | 85.0 | 0.0681 | 0.1781 | 0.2161 | 0.291 |
| v4 + Option B | 1709.3 | 651.6 | 53.8 | 83.4 | 0.0686 | 0.1868 | 0.2248 | 0.287 |
| v4 in Hyper PLA (check only) | 1995.5 | 622.1 | 41.7 | 78.9 | 0.0546 | 0.2074 | 0.2341 | 0.280 |

Iyy is 0.15–0.19 kg·m², i.e. k_y/L ≈ 0.29. The Dyad prompt used Iyy = 0.02 kg·m², which is about 8× too small. Ballast to hit a CG is in the table in §1 and the CSV.

## 5. Neutral point, out of ground effect and against height (`static_vs_height.csv`)

v4 CG, all percentages of MAC from the MAC LE.

| h/c | h_TE mm | x_θ (classic) | **x_NP (about CG)** | x_h (about CG) | **Irodov margin (exact)** | Classic margin | Wing-alone x_θ / x_h | analytic NP (McCormick) |
|---|---|---|---|---|---|---|---|---|
| 0.10 | 24 | 123.6 | 103.9 | 47.4 | +0.566 | +0.694 | 20.5 / 16.7* | 77.9 |
| 0.15 | 37 | 111.5 | 95.5 | 50.5 | **+0.450** | +0.560 | 23.2 / 29.4 | 78.9 |
| 0.20 | 49 | 104.8 | 91.6 | 52.3 | +0.393 | +0.480 | 24.0 / 31.5 | 79.6 |
| 0.30 | 73 | 97.7 | 87.5 | 56.8 | +0.307 | +0.366 | 24.3 / 32.4 | 80.2 |
| 0.50 | 122 | 91.3 | 83.5 | 68.0 | +0.154 | +0.189 | 24.1 / 32.0 | 79.1 |
| 0.70 | 170 | 87.9 | 80.9 | 79.3 | +0.016 | +0.040 | 24.0 / 30.9 | 77.2 |
| 1.00 | 243 | 84.6 | 78.2 | 92.9 | −0.147 | −0.131 | 23.8 / 29.2 | 74.5 |
| 2.00 | 486 | 79.9 | 73.9 | 113.8 | −0.399 | −0.391 | 23.7 / 26.5 | 69.9 |
| out of ground effect | — | 77.0 | **71.2** | — | — | — | 23.6 | 66.8 |

\* h/c 0.1 is at the edge of lattice resolution. Wing alone: x_θ is about 23–24 % MAC and x_h 29–32 %, so the wing alone is Irodov-unstable at every height. The tail makes the airplane stable because x_NP is far aft of x_h.

* The out-of-ground-effect NP is 71.2 % (lattice, rotation about the CG) or 77.0 % (x_θ, TE pivot). The analytic model gives 66.8 %. Their spread is the real uncertainty: the downwash gradient at the tail is ε_α = 0.383 (lattice), 0.348 (DATCOM), 0.485 (horseshoe), 0.40 (hand estimate).
* Ground effect moves the NP aft by 9–33 points (h/c 0.5 → 0.1) mainly by cutting the tail downwash; it is partly offset by the wing-lift increase. Exact Irodov margin crosses zero at h/c ≈ 0.72.
* NP_cg is 6–7 % MAC lower than x_θ because the wing sits below the CG: rotation about the CG at constant height moves the wing vertically. This is the "pendulum" effect.
* Static pitch SM at the v4 CG (47.6 %): +47.9 points at h/c 0.15 and +23.6 out of ground effect. These are large because V_H = 1.127 with a long arm.

Plots: `outputs/np_vs_height.png`, `irodov_margin_vs_height.png`, `irodov_xh_vs_xtheta.png`, `downwash_vs_height.png`.

## 6. CG band (`cg_scan.csv`, `cg_scan_*.png`)

| Limit | CG limit | Source |
|---|---|---|
| Pitch SM ≥ 5 % MAC in the worst case (out of ground effect, NP 71.2 %) | ≤ 66 % MAC (681 mm) | lattice |
| Same, with the pessimistic assumption set (tail ×0.85, tail 100 mm lower, hull Munk ×2: NP 51.5 %) | ≤ 46 % MAC (633 mm) | §8 |
| Irodov criterion | any CG with NP_cg > CG, for h/c ≤ 0.7 | exact margin independent of CG |
| Heave-oscillation growth at 10 m/s, h/c 0.15 | zero at 46 % (v4), 44 % (LW design), 51 % (v4 + Option B) | `cg_scan_eigen.png` |
| Forward limit: elevator ≤ 12° at all of V 9–12, h/c 0.15–0.3 | no limit above 30 % MAC (|δe| 9.6° at 30 %) | model |

Result: first-flight window **40–48 % MAC (618–637 mm); target 44–46 % (627–633 mm)**. Forward of about 40 % the hydrodynamics of the takeoff matter (not modelled; the model does not set a lower limit). Max real part of the slow pair at h/c 0.15, 10 m/s for v4: −0.056/s at 44 %, −0.013 at 46 %, +0.034 at 48 %, +0.085 at 50 %, +0.40 at 60 %. In the worst combination of speed and height nothing is stable: the minimum is near 38–42 % MAC (+0.14/s at 40 %, +0.43 at 48 %). A fast, low flight should be avoided in any case.

## 7. Trim and eigenvalues in ground effect (`trim_eigen_grid.csv`, `trim_*.png`, `eigenvalues_v4_10mps.png`)

v4, CG 47.6 % MAC:

| V m/s | h/c | α deg | δe deg | T N | Hull clearance mm | Short period | Slow pair | Real root /s |
|---|---|---|---|---|---|---|---|---|
| 9 | 0.15 | 8.84 | −1.9 | 0.98 | +6 | ωn 8.65, ζ 0.52 | heave, stable (−0.12) | |
| 10 | 0.15 | 5.15 | +2.70 | 1.01 | +12 | ωn 10.2, ζ 0.57 | +0.023 ± 5.31 i | −0.226 |
| 10 | 0.30 | 6.95 | +0.73 | 1.16 | +46 | ωn 9.0, ζ 0.62 | −0.21 ± 3.24 i | −0.34 |
| 12 | 0.15 | 1.34 | +7.36 | 1.19 | +15 (floats) | ωn 13.2, ζ 0.63 | +0.42 ± 7.4 i | −0.19 |

* Trim thrust is about 1.0–1.3 N, well below what the motor delivers, so there is margin.
* At 10 m/s and h/c 0.15 the lift coefficient is 0.98 and L/D is 14.9. Lowest hull point is the keel at x = 857 mm. At h/c 0.10 the clearance falls to about 2 mm, so operate at h/c ≥ 0.15.
* Stall speeds at CLmax 1.25: LW 8.4 m/s, v4 8.9 m/s, v4 + Option B 9.4 m/s. At 9 m/s the v4 wing is at CL ≈ 1.14 (close to the assumed limit) and the v4 + Option B wing is stalled (CL 1.23). The lowest sensible flying speed is therefore about 10 m/s for the heavy builds.
* The slow pair is a height/speed heave oscillation. It grows with speed and with lower height, and worsens with an aft CG. Plot `time_height_response.png`: at 10 m/s the response is neutral; at 12 m/s, h/c 0.15 it grows to about 200 mm in 8 s.
* The sign of the slow pair is the same for four thrust-lapse choices (constant thrust, zero at 15, 22 and 40 m/s) but a quasi-steady model has no unsteady ground-effect damping. Treat the result as a warning and not a prediction.
* Recommended envelope: V ≤ about 10.5 m/s at h/c 0.15–0.3, or h/c ≥ 0.5 up to 12 m/s. Add height and pitch-rate damping in the flight controller.

## 8. Sensitivity (`sensitivity.txt`, v4, 10.5 m/s, h/c 0.2)

| Change | Effect |
|---|---|
| α0L −3° / −5° | δe +1.2° / +5.3° (baseline +3.25°). NP_cg h/c 0.1 98 / 111 % |
| Cm0 −0.04 / −0.10 | δe +4.2° / +2.3° |
| τ_e 0.4 / 0.6 | δe +4.1° / +2.7° |
| CD0 0.060 / 0.035 | thrust 1.35 / 0.93 N |
| Hull Munk off / ×2 | NP out of ground effect 75.1 / 67.3 % |
| Tail area ×0.85 | NP out of ground effect 64.7 % |
| Tail 100 mm lower | NP out of ground effect 61.1 % |
| Pessimistic set (tail ×0.85, 100 mm lower, hull ×2) | NP out of ground effect 51.5 %; Irodov margin at h/c 0.2 is +0.216, still stable |
| Tail size ×0.70 / 0.85 / 1.0 / 1.15 (V_H 0.79 / 0.96 / 1.13 / 1.30) | NP_cg at h/c 0.15 75.5 / 86.0 / 95.5 / 104.1 %; free air 57.6 / 64.7 / 71.2 / 77.1 %; Irodov margin at h/c 0.5 0.089 / 0.124 / 0.154 / 0.181 |
| Wing incidence +1° / +2° / +3° | hull attitude at 10 m/s, h/c 0.15 5.15° → 4.2° / 3.3° / 2.35°; clearance gain only +1.5 to +2.5 mm; elevator demand +1.6° per degree |

The tail is adequate and not worth enlarging. Don't shrink it below ×0.85.

## 9. Comparison with earlier numbers

| Quantity | Hand estimate (semi-stability JSON) | Dyad run (CG 45 %, h/c 0.15) | Julia analytic | **Julia lattice (this work)** |
|---|---|---|---|---|
| NP out of ground effect, % MAC | 77.6 | 52.8 | 66.8 | 71.2 (about CG); 77.0 (TE pivot) |
| NP in ground effect, % MAC (h/c 0.15) | 90.7 | 62.7 | 78.9 | 95.5 (about CG); 111.5 (TE pivot) |
| Static margin at CG 46 % out of ground effect | 31.6 (in ground effect) | — | 20.8 | 25.2 |
| x_h, % MAC | not computed | 109.5 | — | 50.5 |
| Irodov margin, h/c 0.15 | not computed | −0.47 (unstable) | — | **+0.45 (stable)** |
| Trim δe, 10 m/s, h/c 0.15 | — | +0.3° | — | +2.7° (v4, CG 47.6 %) |
| Trim thrust N | — | 0.95 | — | 1.01 |
| Hull clearance mm | — | −10.6 | — | +12 |
| Short period | — | ωn 18.3, ζ 0.81 | — | ωn 10.2, ζ 0.57 |
| Height / heave mode | — | +2.7 /s (unstable) | — | +0.023 ± 5.3 i /s (marginal) |
| Iyy kg·m² | — | 0.02 | — | 0.167 |
| CG band | 622.8–647.1 mm (42–52 %) | — | — | 618–637 mm (40–48 %) |

The hand estimate sits between my analytic and lattice results out of ground effect, so I trust it to about ±6 points. The Dyad run disagrees with all of them. Its undersized tail pulls the NP forward by about 18 points, it has the wrong Iyy, and it has the wrong sign for the Irodov criterion and for the height mode. The Dyad result should be set aside.

## 10. What to change in the CAD before printing

1. **Tail incidence −4° → about −2.5°, and make it adjustable (±2° shim or a wedge at the stub).** Incidence for zero elevator at 10.5 m/s, h/c 0.2: −2.35° (v4), −1.27° (LW design), −2.17° (v4 + Option B). With −2.5° the elevator spans about −6° to +3° over 9–12 m/s, centred in the ±20° throw. With −4° the elevator is parked at +3° to +7° nose-up in cruise, which costs authority and adds trim drag.
2. **Tail size and height: keep.** Don't shrink the tail by more than 15 %. Keep the T-tail high; a tail 100 mm lower cost 10 points of NP in free air.
3. **Wing incidence: keep 0°.** +1–2° is optional and gains only 1.5–2.5 mm of clearance.
4. **CG: v4 is at 47.6 % MAC, so add 10–23 g at the nose (or take 10–20 g out of the tail).** Do not thicken tail panels, fin or floats in Option B. Thicken the wing panels only (CG stays at 47 %). If the whole Option B build is used, the CG sits at 54–55 % and about 60 g of nose ballast is needed. That is 3.5 % more weight, with a higher stall speed (9.4 m/s).
5. Check the nose ballast pocket volume: +10 to +23 g of lead is about 1–2 cm³.

## 11. Caveats

* Potential flow with no stall, no viscosity and no hull lift, flat wake. Hull is only a Munk moment. Elevator effectiveness, α0L and Cm0 are assumptions (see §8).
* No unsteady ground-effect damping, no propeller slipstream on the tail (η_t = 1) and no thrust-line pitching beyond T·(z_T − z_cg).
* h/c < 0.1 is under-resolved. Water-takeoff hydrodynamics (hump drag, porpoising) are not modelled, so no forward CG limit comes from here.
* Heave-oscillation growth rates of ±0.1 /s are inside the model uncertainty. The CG sign convention (the growth rate rises with an aft CG) is the robust part.

## 12. Files

* `outputs/*.png` — 15 plots. Key ones: `np_vs_height.png`, `irodov_margin_vs_height.png`, `irodov_xh_vs_xtheta.png`, `cg_scan_static_margin.png`, `cg_scan_eigen.png`, `eigenvalues_v4_10mps.png`, `time_height_response.png`, `trim_elevator.png`, `trim_hull_clearance.png`.
* `outputs/*.csv` — `mass_cg_rollup`, `static_vs_height`, `trim_eigen_grid`, `cg_scan`; `sensitivity.txt`, logs.
* `src/` Julia code, `inputs/` converted CAD data. Rerun: `./run_all.sh` (about 2.5 min on the compute node) or `./run_remote.sh src/<script>.jl`.
