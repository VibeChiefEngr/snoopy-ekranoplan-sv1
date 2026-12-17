# Snoopy pop-up turn + bank-by-height limiter: ArduPilot Lua, flown in SITL (2026-12-06)

Everything here is simulation. The aircraft model is estimated (see the Assumptions section). **Don't treat any number below as a flight clearance.**

## What is in the folder
| path | what |
|---|---|
| `lua/snoopy_popup.lua` | ArduPlane 4.5/4.6 script: bank-by-height limiter, GE height hold, seagull pop-up 180° turn, aborts, bow-EDF burst/differential yaw, flat skid turn |
| `params/snoopy_sitl.parm` | SITL parameter set (FBWA, ToF + wand rangefinders, EDF outputs, rate gains) |
| `model/snoopy_physics.py` | 6-DoF physics for the SITL JSON backend: OpenFOAM CL/CD/Cm(h/c, α) tables, water plane with float/hull contacts, ToF + wand rangefinders, props + 2 bow EDFs |
| `run/` | `fly_sitl.py` (one flight), `queue.sh`, `run_all.sh`, `fetch.sh`, `plot_run.py`, `plot_compare.py` |
| `birds/` | `bird_data.json` (cited bird numbers only), `plot_birds.py` |
| `figures/` | per-run plots, iteration comparison, EDF figures, bird comparison, `run_metrics.json`, `edf_metrics.json` |
| `video/` | `snoopy_popup_turn_sitl.mp4` (Blender render of the SITL trajectory), plus `prep_traj.py`, `anim_from_sitl.py`, `compose.py` |
| `logs/` | light logs per run: physics.csv, telem.csv, run.parm (no .BIN files) |
| `ref/` | ArduPilot source excerpts used to check the scripting API |

## The script in one paragraph
A 3-position switch on `RC7_OPTION 300` controls the script. **LOW**: you fly the normal mode, and the script only rewrites `ROLL_LIMIT_DEG` in RAM (never saved), using
φ_max = asin((h+0.041)/0.544) − 10.8°. That works out to 1.2° at 73 mm, 27° at ~0.27 m and 45° at ~0.41 m.
**MID**: ground-effect height and speed hold, with heading hold.
**HIGH** (on the edge): one seagull pop-up runs as ACCEL (to 14 m/s) → CLIMB (to 0.8 m) → TURN (starts once φ_max(h) ≥ 0.6×bank; 45° bank) → ROLLOUT (≈180°) → DESCEND (target-height slew: 0.4 m/s down to 0.18 m, then 0.04 m/s) → back to MID.
Aborts level the wings, go to full throttle and climb to 0.6 m. They trigger on low speed (<11.2 m/s), rangefinder loss, a sink, or banked float clearance under 10 mm.
Moving the switch to LOW returns control to the pilot at any time.
Control runs through `vehicle:nav_scripting_enable()` + `set_target_throttle_rate_rpy()`, so ArduPilot's own rate loops do the inner loop.
The control chain is height → climb rate → flight path → pitch attitude → pitch rate, with a GE gain schedule, a height integrator and a bank feed-forward.

## Running the SITL (on a Mac mini; it was the compute node)
1. Build ArduPlane 4.5 SITL (`./waf configure --board sitl && ./waf plane`). Two macOS fixes were needed here:
   - dsdlc spawn loop: add `multiprocessing.set_start_method("fork")` in the local clone.
   - Apple ld "pointer not aligned": configure with `LINKFLAGS="-Wl,-no_fixup_chains"`.
2. Make a venv with numpy + pymavlink at `~/snoopy/sitl/venv`.
3. Run a flight: `run/run_all.sh it7_b45 SGT_H_CRUISE=0.085` (scenario `turns2`: release, hold, pop-up at 8 s and again at 34 s).
   - Other flags: `--scenario skid|turn1|abort`, `--rudfail`.
   - `SGT_*` overrides are sent over MAVLink after the script loads. Other params are appended to run.parm.
4. One SITL runs at a time (fixed ports): `run/queue.sh "NAME args" "NAME2 args"`.
5. On the coordinating box: `run/fetch.sh NAME`, then `plotenv/bin/python run/plot_run.py figures/run RUN...` and `run/plot_compare.py figures`.

Notes on the 4.5 JSON backend:
- It needs compact JSON (`"key":[`).
- It has no `rc` field. RC goes over UDP 127.0.0.1:5501 as 16×uint16.
- Script-created `SGT_*` params are ignored in `--defaults` files, so set them from the GCS once the script has loaded.

## Loading on the real flight controller
1. Use ArduPlane ≥ 4.5 with scripting. Copy `snoopy_popup.lua` to `APM/scripts/` on the SD card.
2. Set: `SCR_ENABLE 1`, `SCR_HEAP_SIZE ≥ 250000`, then reboot.
3. Switch: `RC7_OPTION 300` (any spare 3-position switch).
4. Rangefinders:
   - `RNGFND1` = downward ToF (`ORIENT 25`), 0.03–1.2 m.
   - `RNGFND2` = the wand (analog or whatever driver it uses), 0.01–0.18 m.
   - `SGT_RF_TOF` / `SGT_RF_WAND` = their 0-based instances.
   - The script corrects for bank and pitch and uses the wand below 0.17 m.
5. Bow EDFs: `SERVOx_FUNCTION 94` (port) and `95` (starboard), MIN 1000 / MAX 2000 / TRIM 1000, on ESCs with brake/idle 1000. The script forces them off when the switch is LOW or the aircraft is disarmed.
   - Alternative: use throttleLeft/Right (73/74) with `RUDD_DT_GAIN` yaw mixing. That makes them part of the main throttle, which this design doesn't want.
6. **Required:** `YAW_RATE_ENABLE 1` and `ACRO_YAW_RATE` > 0 (e.g. 60). ArduPlane clamps scripted yaw-rate targets to ±ACRO_YAW_RATE, so at the default of 0 the rudder can't move under script control.
   - Even with that set, the stock nav-scripting yaw-rate controller never ran in this 4.5 SITL. The log showed PIDY all zeros and the rudder PWM fixed at 1500.
   - So the pop-up turns here were flown on bank alone (the rudder stayed centred). The skid turn drives the rudder directly with `SRV_Channels:set_output_pwm_chan_timeout` (`SGT_RUD_CH`, `SGT_SKID_RFF`, `SGT_SKID_RP`).
   - Check rudder movement on the bench before the first flight.
7. Set `PTCH_TRIM_DEG 3.5`, `STAB_PITCH_DOWN 0`, and the rate gains from `params/snoopy_sitl.parm` as a starting point. Tune the pitch rate loop on the real airframe first (AUTOTUNE well above the water).
8. Set the `SGT_*` values from the GCS. The script defaults are the final it7 set (`SGT_H_CRUISE 0.085`, `SGT_K_GAM_GE 1.5`, `SGT_I_H 0.1`, `SGT_EDF_BST 0`, `SGT_EDF_YAW 0`, `SGT_ZOOM 0`).
9. Bench checks:
   - The switch goes LOW → MID → HIGH. Watch `SGT:` STATUSTEXT and the `SGT` dataflash message (state, height, clearance, φ_max, V, throttle, heading turned, height source).
   - Tilt the aircraft on the stand and confirm `ROLL_LIMIT_DEG` follows height.
   - First flights: MID only, then a HIGH with `SGT_BANK 30`.

## Assumptions and limits
- **Rail launch:** the water takeoff isn't modelled. The aircraft is pushed along a virtual rail at 73 mm to 12.5 m/s and released in GE.
- **Aero:** 3D OpenFOAM tables (CL/CD/Cm vs h/c and α). Lateral/directional derivatives, damping and control derivatives are estimates marked [EST] in `snoopy_physics.py`. Inertia is from the Dyad v5 model.
- **Environment:** flat calm water, no wind, no gusts. The `--chop` option exists but wasn't used for the results.
- **Sensors:** ideal ToF and wand plus noise. No spray, no surface reflections.
- **EDFs:**
  - v6.4 CAD has the EDF_L/R channels centred at y = ±19 mm, z 5.5 mm below the CG, with no vectoring outlets. The model assumes coaxial exhaust, so the yaw arm is 19 mm.
  - The `T_edf` table column is treated as **per fan** (~1.97 N static, 16 A ≈ one 30 mm EDF) [ASSUMED]. The earlier envelope study may have used it as the pair total.
  - Spool lag is 0.15 s [EST].
- **EDF-assist blowing** (EDF jet under the wing during glide-back or touchdown) is **not modelled**. There is no outlet in the v6.4 CAD and no jet-under-wing data, so any number would be invented.
- The control loops are SITL-tuned on an estimated model and must be re-tuned on the real airframe.

## Iteration log (45° pop-up 180°, two turns per flight; targets: float clearance ≥ 30 mm, CL/CLmax ≤ 0.75, width ≤ ~45 m)
"Min clearance" is the lowest float/hull gap anywhere from trigger to back in GE; "banked" is the same while |φ| > 3°.

| iter | change | width m (t1/t2) | peak h m | min clearance mm | banked min mm | CL/CLmax | n | back in GE s | strikes |
|---|---|---|---|---|---|---|---|---|---|
| it0 | first flight | - | - | - | - | - | - | - | crashed at release (pitch trim); fixed with PTCH_TRIM_DEG 3.5 + 2 s FBWA phase |
| it1 | baseline γ→q loop | 42.0 / – | 1.50 | −1.1 | 108 | 0.74 | 1.75 | 10.1 | 7 (GE re-entry); 2nd trigger missed |
| it2 | + bank FF, rangefinder-hdot blend, speed-loop accel, climb 0.8 m/s | 44 | 0.99 | – | – | – | – | – | GE oscillation, sank in after turn (crash) |
| it3a | + GE gain schedule (K_GAM_GE 1.0), K_H 1.5, I_GAM 0.5, V 12.5 | 43.8 / 45.1 | 0.97 / 1.05 | 20.8 / 7.1 | 125 / 33 | 0.70 | 1.51 | 11.8 | 2 |
| it3b | low GE gains (0.4, K_TH 2) | – | – | – | – | – | – | – | crashed, rejected |
| it4 | + target-height slew, height integrator, RF out-of-range-low = 0 | 43.7 / 45.0 | 0.96 / 1.02 | 31.5 / 26.4 | 115 / 52 | 0.71 | 1.52 | 12.0 | 0 |
| it5 | I_H 0.3→0.1, K_GAM_GE 1.5, ACCEL holds +20 mm | 43.6 / 44.9 | 0.96 / 1.02 | 32.4 / 27.2 | 147 / 31 | 0.70 | 1.50 | 12.2 | 0 |
| it6 | ACRO_YAW_RATE 60 (meant to enable the rudder path; no effect, see setup note) | 43.7 / 44.9 | 0.96 / 1.03 | 32.3 / 28.4 | 136 / 36 | 0.70 | 1.50 | 12.2 | 0 |
| **it7 (final)** | **GE cruise height 73 → 85 mm** (re-entry undershoot was ~15–20 mm) | **43.7 / 44.4** | **0.95 / 0.99** | **30.8 / 30.2** | **137 / 39** | **0.70** | **1.50** | **12.4** | **0** |
| it7 + EDF burst | SGT_EDF_BST 100 | 43.6 / 44.7 | 0.96 / 0.97 | 31.9 / 34.2 | 40 / 43 | 0.73 | 1.56 | 10.5 | 0 |
| it7, 30° bank | SGT_BANK 30 | 77.3 / 77.8 | 0.95 / 0.92 | 28.6 / 27.6 | 167 / 171 | 0.60 | 1.44 | 15.0 | 0 |
| it4 zoom | bird-style zoom (V_entry 15, trim throttle in climb) | 45.6 / 45.9 | 0.95 | 17.1 / 11.0 | 75 / 47 | 0.69 | 1.55 | 12.6 | 0 |

- **GE hold (last 15 s):** it4 mean 82 mm, std 19 mm, min clearance 31.5 mm. it7 mean 106 mm, std 14 mm, min 55 mm. The slow drift seen in it4 is gone.
- **Where the minimum is:** from it4 on, the lowest float gap comes at wings-level re-entry into GE about 13–15 s after the trigger, not in the bank. That's why raising the GE cruise height was the fix.
- **Cost of the 85 mm cruise height:** h/b goes from 0.070 to 0.082 and the bank limit at cruise goes from 1.2° to 2.6°. The GE benefit is still in the steep part of the curve (<120 mm).
- **Climb overshoot:** in every iteration the climb to 0.8 m overshoots and dips (0.5–0.95 m) before the turn. This is the heave/phugoid with a lagging hdot. The rangefinder stays valid (<1.2 m).
- **Figures:** `figures/fig_iterations.png` (height, float gap, bank and speed vs time for every iteration). `figures/run_<run>.png` for each run: top view, plus height / clearance / bank / speed vs time.
- **Metrics:** `figures/run_metrics.json`.

## Bow EDFs in the manoeuvre
- **Geometry (v6.4 CAD):** EDF_L/R channels at x 141–199 mm, centred at y = ±19 mm, 5.5 mm below the CG. No vectoring outlets.
- **ArduPilot mapping:** script outputs `SERVOx_FUNCTION 94/95`, driven by `SRV_Channels:set_output_pwm()`.
- **Physics:** per-fan thrust table [ASSUMED per fan], 0.15 s spool lag, Mz = 0.019·(T_L − T_R), plus the pitch moment from the 5.5 mm offset.

**(2) Burst during the pull-up** (`figures/fig_edf_burst.png`; time to 0.41 m, the 45° bank-limit height):

| run | time to 0.41 m | V at 0.41 m | speed loss after (Vmax − Vmin) |
|---|---|---|---|
| it7 props only | 3.44 s | 14.9 m/s | 0.76 m/s |
| it7 props + EDF 100% | **1.42 s** | 15.2 m/s | 1.36 m/s |
| it4 props only / + EDF | 3.12 / 1.48 s | 14.9 / 15.3 | 0.86 / 1.53 |

- **What the burst does:** it more than halves the time to banking height and gets back to GE about 2 s sooner (10.5 vs 12.4 s). The turn is the same width.
- **Why the speed loss is larger:** it carries more speed into the climb and lets it bleed off later. The minimum speed is the same (≈12.4 m/s).
- **Risk:** it reaches bank height lower and faster, so the banked margin is thinner (40 mm vs 137 mm).
  - In it5/it6 (same settings, run twice) one turn tripped the **float-clearance abort** at 14 mm. The abort recovered cleanly (0 strikes) and the second turn was normal.
  - So the burst is useful but marginal. Use it with `SGT_ROLLIN` ≥ 0.7, or a small burst (50%).

**(1) Differential thrust for yaw / skid turns** (`figures/fig_edf_skid.png`; flat wings-level skid in GE, 30°/s yaw-rate command, 12 s):

| case | radius | track change in 12 s | min float gap |
|---|---|---|---|
| rudder only (full rudder) | ~96 m | 75° | ~0 mm (touches) |
| rudder + differential EDF | ~81 m | 70° (45° 0.8 s sooner) | ~0 mm |
| rudder stuck, EDF only | ~1440 m | 6.5° | ~0 mm |
| rudder stuck, nothing | ~3470 m (drift) | 2.6° | 28 mm |

- **The EDF yaw aid is small.** One fan at full thrust gives ≈0.027 N·m against ≈0.67 N·m for full rudder at 12.5 m/s, about 4% [EST].
  - It tightens a rudder skid by ~15% (96 → 81 m).
  - As a rudder backup it gives only ~0.5°/s: enough to hold or trim a heading, not to turn.
- **Flat skids aren't a good way to turn in GE.** Full rudder still needs ~80–100 m. The 16° sideslip rolls the craft 5–6°, which puts the float on the water at 73–85 mm.
  - The pop-up turn (44 m) is better on every count.
- **Phase two:** worthwhile EDF yaw/roll authority needs vectoring outlets (like the A-90's swivelling EDF-assist outlets) or a much wider fan spacing.
- **Rudder path:** the stock nav-scripting yaw-rate path didn't move the rudder in this 4.5 SITL (see "Loading on the real flight controller"). So the skid runs drive the rudder directly from the script.

**(3) EDF-assist blowing under the wing for glide-back and touchdown:** not modelled, for the reasons in Assumptions.

## Birds (nondimensional comparison, `figures/fig_birds.png`)
All bird numbers come from `birds/bird_data.json`. Every value has a citation, and estimates are marked. **No crane data is used.** Cranes don't skim water in ground effect, and I found no crane over-water turn data to cite.

| species | number | source |
|---|---|---|
| Black skimmer | skims at 1–8 cm, span 0.76 m (h/b 0.01–0.1), 10.3 m/s | Withers & Timko 1977, J Exp Biol 70:13, https://doi.org/10.1242/jeb.70.1.13 |
| Brown pelican | glides at 24–45 cm (mean 33), flaps at 52 ± 10 cm, span 2.10 m | Hainsworth 1988, J Exp Biol 135:431, https://doi.org/10.1242/jeb.135.1.431 ; mass/area: Stokes & Lucas 2021, Movement Ecology, https://link.springer.com/article/10.1186/s40462-021-00247-9 |
| Wandering albatross | dynamic-soaring cycle 0–9 / 0–15 m, ~10 s, speed ~10 to ~30 m/s | Sachs et al. 2012 PLoS ONE, https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0041449 ; Sachs et al. 2013 J Exp Biol, https://journals.biologists.com/jeb/article/216/22/4222/11811 |
| Wandering albatross | turns 50–70° per cycle (median 54°), cycles over 50–150 m | Bousquet, Triantafyllou & Slotine 2017, J R Soc Interface, https://royalsocietypublishing.org/doi/10.1098/rsif.2017.0496 |
| Wandering albatross | optimal-cycle load factor 2.8–3.3 [model, not measured]; Idrac 1932: 28 m/s low turn / 14 m/s top turn | Sachs 2005, Ibis 147:1, https://doi.org/10.1111/j.1474-919x.2004.00295.x |
| Wandering albatross | span 3.0 m | **[EST]**, typical value, not from these papers |
| Manx shearwater | flap-gliding banked turns phased with pitch undulations, U0 11.1 m/s | Kempton et al. 2022 Sci Adv, https://pmc.ncbi.nlm.nih.gov/articles/PMC9159700/ |
| Gulls | spans 1.43 m (lesser black-backed), 0.967 m (black-headed) | Shamoun-Baranes et al. 2006 J Exp Biol, https://doi.org/10.1242/jeb.02385 |
| Gulls | gliding turns follow fixed-wing turn mechanics; no numeric bank or radius extracted | Young 2023 PhD thesis, Univ. Bristol, https://research-information.bris.ac.uk/en/studentTheses/flight-control-and-performance-estimation-of-wild-free-flying-bir/ |

How Snoopy compares:
- **Cruise height:** Snoopy cruises at h/b ≈ 0.07–0.08. That's inside the black skimmer's band and below the gliding pelican's (0.11–0.21).
- **Pop-up height:** the pop-up peaks at ~0.9 span heights. The albatross pulls up to 3–5 spans [span EST].
- **Load factor:** Snoopy pulls 1.5 g, against 2.8–3.3 g in the albatross model.
- **Speed swing:** Snoopy's V_max/V_min is ~1.2, against ~2–3 for the albatross.
- **Turn per pull-up:** the albatross turns only ~50–70° per pull-up, so a 180° reversal takes it ~3 cycles. Snoopy does it in one.
- **Bird-style zoom climb didn't help here.** Entering faster and trading speed for height (it4_zoom) cut the float clearance to 11–17 mm. With only ~3 m/s of speed margin there isn't enough energy to trade. The powered climb stays the default (`SGT_ZOOM 0`).
- The skimming panel in `fig_birds.png` labels Snoopy at the original 73 mm target; the final it7 cruise height is 85 mm (h/b 0.082).

## Terminology: what are the "front" engines?
On the real A-90 Orlyonok (and on Snoopy), the bow engines are the **EDF-assist engines**, for *power-augmented ram* (Russian: поддув, "blowing"; sometimes called "blowers").
They blow their exhaust under the wing to build an air cushion for takeoff and landing. On Snoopy they are the two 30 mm bow EDFs.
In this work they are used for (a) a thrust burst during the pull-up and (b) differential thrust for yaw. For other manoeuvring, see the EDF section above. Their yaw lever arm is too short to matter unless the exhaust is vectored.

## Video
`video/snoopy_popup_turn_sitl.mp4`
- **Format:** 18 s, 1920×1080, 30 fps, H.264, 28 MB.
- **Content:** the first 45° pop-up 180° turn and recovery of run it4_b45. It's keyframed from the SITL physics log at 30 fps (position, attitude, props spinning) with a smoothed chase camera.
- **Overlay:** height, bank, speed and float gap, updated every 6 frames.
- **Scene and render:** anonymous generic pond (`snoopy_v64_pond_generic.blend`), Eevee at 32 samples, rendered on the compute node.
- **Why it4 and not it7:** the render was started before it7 existed. The two flight paths are within ~0.1 m in height and 0.3 m in width for this turn.
- **To rebuild:**
  1. `prep_traj.py logs/RUN/physics.csv T_TRIGGER PRE POST out.csv`
  2. `Blender -b snoopy_v64_pond_generic.blend -P anim_from_sitl.py -- out.csv frames 32 100`
  3. `Blender -b --factory-startup -P compose.py -- frames out.csv out.mp4 "title"`
