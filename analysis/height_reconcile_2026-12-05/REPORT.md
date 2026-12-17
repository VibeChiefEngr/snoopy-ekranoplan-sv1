# Snoopy height-stability reconciliation (Dyad v3 vs Julia lattice), 2026-12-05

Figures: `outputs/height_reconcile.png`, `outputs/hydrostatics.png`, `outputs/eps_ground_check.png`. Dyad prompt: `DYAD_PROMPT_v4_height_hydro.md`. Dyad v3 files (read-only copy): `../dyad_2026-12-05_v3/`.

## Verdict
Julia (B) is closer to right. The Dyad tail-downwash/ground-image term is NOT the faulty term. The faulty term is the wing ground-effect LIFT gradient: v3 builds it from Wieselsberger's induced-drag factor (AR_eff, so the lift ratio saturates at a0/CLa_free = 1.42) and gets dCL/d(h/c) = -0.35. Both lattices give a wing-alone ground-lift gradient 2.4x larger (-0.84 per h/c, Julia full aircraft), as thin-airfoil image theory predicts. Dyad's assumed +0.083c aft AC shift is a second, smaller error. Dyad's x_h is 135% MAC (aft of the NP) because of that; the corrected x_h is 45-60%.

A Python replica of the v3 equations reproduces Dyad's trim (3.11 deg, -1.96 deg elevator, 0.600 throttle) and its eigenvalues (-6.18, -4.64+-8.99i, +0.17, +1.84) exactly, so the term swaps below are clean:

| change from Dyad v3 (h = 0.05 m, 10 m/s) | x_h % | Irodov margin | largest Re(lambda) /s |
|---|---|---|---|
| Dyad v3 as run | 134.7 | -0.47 | +1.84 |
| only tail eps from lattice | 127.6 | -0.37 | +1.69 (still unstable) |
| only AC shift from lattice | 119.4 | -0.34 | +1.13 |
| only wing lift ratio K from lattice | 64.1 | +0.15 | -0.64 (stable) |
| wing K + AC shift + eps + tail slope 3.77 (all lattice) | 44.5 | +0.29 | -0.02 (oscillatory, wn 4.9 rad/s) |

(My x_NP definition = rotation about the CG at constant CG height and V gives 88% for v3 vs Dyad's own 71.7%; x_h agrees to 0.1%.)

## 1. How each model treats the tail downwash
* Dyad v3 (`snoopy.dyad` l.345-348): far-field pair of trailing vortices, semi-span pi*b/8 = 0.408 m, strength 2*CL/(pi*AR), evaluated at vertical separation h_t - h_wk (= 0.272 m) minus the image pair at h_t + h_wk. Wake at the wing-AC height flying along the path. Image: yes. Bound vortex and finite wake length: no. Tail slope 4.65 (unswept formula).
* Julia (`aero.jl`, `vlm.jl`): full vortex-ring lattice (wing 24x6, tail 16x4), flat wake parallel to the water, mirror images (z -> -z, Gamma -> -Gamma) of every ring including the tail, so the downwash includes bound vortex, wake legs, sweep and the tail's own image. Tail slope 3.77.
* Both include the ground image.

## 2. Independent dε/dh (`src/eps_check.py`, `src/ge_terms.jl`)
Wing-only vortex-ring lattice plus mirror image, evaluated along the tail quarter-chord line (41 spanwise stations, 0.749 m span, z = 0.2715 m above the wing plane, 0.69 m aft):
| wing AC height / c | eps/CL Julia lattice | eps/CL numpy lattice (own code) | eps/CL Dyad closed form |
|---|---|---|---|
| free air | 0.083 | 0.084 | 0.102 |
| 0.2 | 0.018 (interp.) | 0.012 | 0.021 |
| 0.3 | 0.029 (interp.) | 0.021 | 0.030 |
| 0.5 | 0.039 (interp.) | 0.035 | 0.045 |
d(eps/CL)/d(h/c) at 0.2: Julia lattice 0.084, numpy lattice 0.096, Dyad 0.096. The two lattice codes agree within 5% in free air and 10-30% in ground effect (my numpy code overestimates wing CL, which lowers its eps/CL); the Dyad closed form is within ~20% of the Julia lattice. The Dyad downwash term is slightly too strong, not wrong in form (its tail dL_t/dh is -9.5 N/m vs -5.4 N/m lattice; 1.24x of that is the unswept tail slope 4.65 vs 3.77).
The real discrepancy (term by term at h/c 0.2, 10 m/s, N/m or N.m/m): wing dL/dh -22 (Dyad) vs -53 (lattice); wing dM/dh about CG +0.55 vs -2.7 (Dyad's AC shift flips the sign); tail dL/dh -9.5 vs -5.4.
Literature: Irodov's criterion is x_theta - x_h > 0 (aperiodic height stability); Irodov and Shin et al. (TJSASS 53(182)) assume a high tail sees little ground effect, so the tail contributes little to x_h and the wing sets it (wing alone is height-unstable, an aft tail moves x_theta aft); Rozhdestvensky shows dCL/dh can change sign only at extreme small h. The lattice (tail share of dL/dh = 9%) is consistent with that; Dyad (tail share 31%, wing gradient too weak) is not. I did not pull the papers' numeric tables this run, so this is a trend check, not a quantitative one.

## 3. Corrected numbers (CG 47.6% MAC, 10 m/s, `outputs/sweep_height.csv`)
| h/c (wing plane at CG) | x_NP % | x_h % | Irodov margin | largest Re(lambda) /s |
|---|---|---|---|---|
| 0.20 | 73.7 | 44.9 | +0.29 | -0.04 (wn 4.9 rad/s) |
| 0.30 | 75.9 | 48.6 | +0.27 | -0.11 |
| 0.50 | 77.6 | 60.1 | +0.18 | -0.13 |
| 0.70 | 78.1 | 66.1 | +0.12 | -0.07 |
| 1.00 | 78.0 | 77.4 | +0.01 | +0.01 |
At 12 m/s: +0.01, -0.07, -0.13 at h/c 0.2, 0.3, 0.5. At h/c 0.15 the model gives +0.25/s (doubling 2.8 s, slow oscillation); below h/c 0.17 the lattice lift ratio saturates and the result is not trustworthy. Julia's own lattice (TE-based h/c) agrees: margin +0.39 at 0.2, slow pair marginal.
Sensitivity: the margin at h/c 0.3-0.5 stays positive while the wing keeps at least ~60% of the lattice ground-lift gain (Kscale 0.5 -> -0.10 at 0.5; 0.35 -> -0.09 at 0.3). Wing incidence, CG 40-55% do not change the margin (0.17-0.33); CG aft of 52% makes the slow pair marginal-unstable at h/c 0.2. Tail z_t, area, arm: raising the tail to z_t 0.30 m raises the margin (+0.40) but makes the slow oscillation grow (+0.5/s at h/c 0.15); +20% arm or +30% area damps it (Re -0.2 to -0.4 at h/c 0.15-0.3 for arm). The uncorrected Dyad model would need the tail ~0.8 m above the CG (impractical), and even S_t x3 stays unstable: geometry cannot fix a model error.
Flight-controller view: Dyad v3's +1.8-2.0/s (0.3 Hz, doubling 0.4 s) is stabilizable by a 2-3 Hz height+pitch-rate loop (rule of thumb crossover >= 3x the unstable pole = ~1 Hz; needs a ToF/laser altimeter at >= 20 Hz since baro cannot see 5-10 cm). The corrected residual is a lightly damped 0.8 Hz oscillation, growth <= 0.25/s at h/c 0.15 and ~0 at 0.2; a pitch-rate + height damping loop well inside the 2-3 Hz bandwidth handles it with large margin.

## CAD implication
No change to tail height, area or arm is needed for height stability for h/c 0.2-0.5. Keep z_t = 271.5 mm. Do not raise the tail. If a margin buffer is wanted for the slow oscillation, +20% tail arm (about +0.14 m) is the only lever that helps both margin and damping, but it is not required before the first print. Fly at h/c >= 0.2 (wing plane >= ~50 mm), and put height + pitch-rate damping in the FC.

## 4. Hull hydrostatics (`src/hydrostatics.py`, `outputs/hydro_*.csv`, `hydrostatics.png`)
CAD meshes exports_semi H1-H5, 4 floats, 4 wing panels, sealed envelope, fresh water, 1.534 kg, CG x = 636.4 mm.
* Hull is a V-bottom (keel -16.1 mm, chine +14 mm at half-width 44.6 mm); below the wing plane the hull + floats displace only 0.26 L. So the wing flat bottom DOES touch the water: at rest the waterline is 6.3 mm above the wing bottom (5.5 mm at 1.369 kg, 7.0 mm at 1.70 kg). Keel 22.4 mm deep, floats 28.1 mm deep. Trim 0.18 deg bow-up, LCB = CG.
* Share of displacement: wing 67% (1.02 L), hull 22% (0.33 L), floats 12% (0.18 L).
* Waterplane at rest 0.212 m2 (wing 0.168, hull 0.036, floats 0.007); LCF 625 mm (11 mm ahead of CG); I = 0.00169 m4; heave stiffness 2075 N/m; pitch stiffness 16.6 N.m/rad. v3's lumped 0.084 m2 with arms +0.30/-0.20 m gave ~49 N.m/rad, about 3x too stiff.
* H1/H2 STLs are not watertight and give no section where the hatch is open (x ~ 280-390 mm); the hull there is interpolated from neighbouring stations (error < 0.02 L).
