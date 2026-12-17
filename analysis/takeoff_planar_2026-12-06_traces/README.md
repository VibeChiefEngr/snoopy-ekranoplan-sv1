# Project Snoopy — water-takeoff time traces (2026-12-06)

Julia planar takeoff model (planing + EDF-assist + slipstream) rerun to log the full state history and plot time traces.

## What was asked

Rerun the Dec 5 takeoff model so the time histories of speed, hull height / immersion, pitch, thrust and drag (the hump), wetted fraction, wing lift vs weight, and elevator can be plotted. Confirm the old 1.658 kg numbers first, then repeat at the v6.6 mass.

## How to rerun (on the compute node)

```sh
cd ~/snoopy/analysis/takeoff_planar_2026-12-06
./run.sh
```

`run.sh` uses the user-local Julia (`juliaup`) and a project-local Python venv (matplotlib, numpy via `uv`). No system packages.

## Cases

All 7×5, full model, unless noted:

| id | mass | notes |
|---|---|---|
| `old_7x5_*` | 1.658 kg, CG 44.7% MAC, Iyy 0.1717, z_cg 82 mm | Dec 5 confirmation |
| `v66_7x5_*` | 1.7758 kg, CG 45% MAC, Iyy 0.1839, z_cg 78.8 mm | v6.6 7×5 at 45% MAC (42.1 g nose lead) |
| `v66_6x4_s30_de-25` | 1.7669 kg, Iyy 0.1820, z_cg 78.0 mm, contra scale 1.0 | v6.6 6×4 worst case (30% battery, −25°) |

The five 7×5 procedures: full battery / 30% battery × elev −25° / 0°, plus rear prop only (EDFs failed) at 30% battery, elev −25°.

## Outputs

- `outputs/trace_<id>.csv` — 0.01 s state history (continues 1.5 s after liftoff)
- `outputs/takeoff_trace_summary.csv` and `takeoff_traces.md`
- `figures/takeoff_traces_overview_v66.png` — five v6.6 7×5 cases overlaid
- `figures/takeoff_traces_recommended_v66.png` — 30% battery, −25°, v6.6 mass in detail
- `figures/takeoff_mass_comparison.png` — old vs v6.6 table

A copy also lives at `Project Snoopy/CAD/analysis_2026-12-06_takeoff_traces/` on the compute node.

Physics of the integrator are unchanged from 2026-12-05; only the logger now keeps a dense history and runs a short window after liftoff. Liftoff is still declared after 0.2 s with water force below 0.02 N, and T/D at the hump is still thrust / peak water drag.


## Results (run on the compute node, Julia 1.13.4, 2026-12-06)

Old-mass confirmation: **5 / 5** Dec 5 cases matched (liftoff 10.1 / 9.6 / 13.3 / 12.2 / 9.7 m/s).

v6.6 7×5, 1.7758 kg, CG 45% MAC, Iyy 0.1839 kg·m²:

| Case | Hump V | Hump T/D | Liftoff t | Dist | Liftoff V |
|---|---|---|---|---|---|
| Full battery, elev −25° | 3.7 m/s | 2.79 | 2.21 s | 12.8 m | 10.1 m/s |
| 30% battery, elev −25° (recommended) | 3.7 m/s | 2.35 | 2.80 s | 15.4 m | 9.8 m/s |
| Full battery, elev 0° | 4.3 m/s | 2.27 | 3.32 s | 24.4 m | 13.1 m/s |
| 30% battery, elev 0° | 4.3 m/s | 1.94 | 4.07 s | 27.2 m | 12.1 m/s |
| Rear prop only, elev −25° (30% batt.) | 3.8 m/s | 1.53 | 4.81 s | 25.0 m | 9.8 m/s |

6×4 worst case (1.7669 kg, 30% battery, elev −25°): hump 3.8 m/s, T/D 2.09, liftoff 9.8 m/s in 3.60 s / 19.5 m.

Versus the 1.658 kg sim, the recommended case is +0.2 m/s (2.1%) and +2.0 m / +0.35 s. The earlier “3–4% faster, ~10 m/s” estimate was a little high; full-battery stick-back liftoff speed is unchanged at 10.1 m/s, just a longer run.
