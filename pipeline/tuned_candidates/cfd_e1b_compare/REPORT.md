# SITL hold + pop-up, E1b + OpenFOAM laterals, three gain sets
Flown 2026-12-07 01:54–02:09 ET on the compute node (ArduPlane SITL). Plant: v6.7 S274, mass 1.7844 kg, CG 45.0 % MAC, elevator E1b 7.0 mm parallel-arm, Dyad A2 servo, OpenFOAM sideslip laterals of record (Cn_b +0.104, Cl_b −0.097, CY_b −0.737 /rad). Scenarios: `tsc1_lazy` (hold + shallow 2.6° bank, truncated 75 s) and `tsc5_pop45` (45° pop-up, 40 s).

## Carry
**Carry the it7 / baseline SITL gains** (`pipeline/inputs/gains_it7.txt`, K_TH=3.0, K_H=1.5, K_PHI=3, rate PIDs from `snoopy_sitl.parm`) for the re-fly. It is the only set that completes the pop-up without a water touch or capsize (re-entry min float gap **30.6 mm**).

Do not carry the headless Dyad set or the current Julia-tuned set for pop-up work. Both held cruise height well, then struck the water on the first pop-up descent and capsized.

## Results

| | Dyad headless (K_TH=1.36, K_H=1.87) | **it7 baseline (K_TH=3.0, K_H=1.5)** | Julia tuner (K_TH=3.88, K_H=0.53) |
|---|---|---|---|
| **tsc1 hold after t=20 s, h mean ± sd** | 85.7 ± 3.5 mm (76–95) | 82.5 ± 7.7 mm (66–96) | 84.4 ± 5.9 mm (73–96) |
| tsc1 max bank / min gap | 2.7° / 31.9 mm | 2.8° / 29.8 mm | 2.6° / 31.2 mm |
| tsc1 capsize / touch | no / no | no / no | no / no |
| **tsc5 pop-up completed** | no | **yes** (180° heading) | no |
| tsc5 peak h / t_peak | 886 mm @ 10.5 s | **992 mm @ 17.0 s** | 535 mm @ 10.5 s |
| tsc5 max bank | 180° (capsize) | **51.8°** | 180° (capsize) |
| **tsc5 re-entry min float gap** | **−4.9 mm (touch @ 11.82 s, h=357 mm, bank 44°)** | **+30.6 mm @ 22.4 s, h=62 mm** | **−2.4 mm (touch @ 11.01 s, h=375 mm, bank 44°)** |
| tsc5 after touch | capsized @ 17.4 s | settles ~95–127 mm, V≥12 m/s | capsized @ 16.3 s |

Figures: `sitl_dyad_vs_it7_vs_julia.png`, `sitl_popup_reentry.png`. Logs: `../cfd_e1b_{dyad,it7,julia}/`.

## Why Dyad fails the pop-up (and why K_TH is not the whole story)
The overnight 3-DoF Monte Carlo (wings-level hop) had Dyad touching water on re-entry in 98 % of runs vs 38 % for it7, and blamed the slower K_TH (1.36 vs 3.0) overshooting γ at ground-effect entry. SITL agrees on the ranking and on a too-steep descent, with a harsher failure mode because this is a **banked** pop-up:

- it7 takes a rounded path: still climbing at t=12 s (810 mm), peaks at 17 s, then comes down with pitch about +1 to +3° and a 30.6 mm gap.
- Dyad is already at 886 mm only 2.5 s after the trigger and is descending through 357 mm at 14.6 m/s, 44° bank, pitch −2°, when the floats first kiss (gap −4.9 mm). It is not a 85 mm γ-overshoot; it is a fast, nose-down, banked re-entry that hits well above ride height. Speed then collapses and it capsizes.
- The current Julia set has *higher* K_TH than it7 (3.88 vs 3.0) and still strikes even earlier (peak only 535 mm, touch at 11.0 s). So raising K_TH alone, on gains tuned for small-signal height-pitch ζ, is not enough. Julia was also tuned on the old Cn_b=0.05 / v6.6-linkage plant, not this one. Soft K_H (0.53) may be part of it.

Retune needed before Dyad or Julia can be carried: large-signal banked pop-up / descent, not only the 5 mm height-step / ζ=0.3 small-signal target. Likely levers: K_TH closer to 3, a descent-rate or pitch-down limit through GE, and a retune on the CFD laterals + E1b plant.

## Plant / gates
FAST after ingesting the OpenFOAM laterals: **PASS**, known-open only `takeoff_nose_down`. `cn_beta_positive` is closed (of-record Cn_b = +0.104 ≥ 0.02). VLM raw remains Cn_b_vlm = −0.0067. All-up mass 1.7844 kg, trim elevator 1.90° at 85 mm.

A leftover comparison, flown just before this one with Dyad gains but the old Cn_b=0.05 what-if (same E1b): tsc1 also held (gap 32 mm, bank 2.7°); tsc5 also capsized. Raw-VLM Cn_b (negative) capsized even on the hold, as expected.

the compute node was released at 02:09 ET; overnight visuals had already taken it (Blender) by the next probe.
