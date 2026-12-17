# Project Snoopy: gentle-turn mode + turn scenarios (SITL) + Blender videos

Date: 2026-12-06. Everything here was flown by the real ArduPlane 4.5 SITL running `lua/snoopy_popup.lua` against the 6-DoF
model (OpenFOAM tables, float/hull water contact, rangefinders). 180° turns, speed target 12.5 m/s (flown ~13 m/s), launched from the rail, switch edge at t = 8 s.
Metric units. Nothing was posted or sent anywhere.

## 1. What was added to `snoopy_popup.lua`
**Gentle turn mode (`SGG_ON=1`)**: one switch edge -> small rise to `SGG_H`, bank limited by the float-clearance rule with 30 mm extra margin,
roll-in -> turn 180° -> roll-out -> settle back to the 85 mm cruise height.

* `phi_max(h) = asin((h + 0.041 - SGG_MARG)/0.544) - 10.8°`, `SGG_MARG = 0.030` (applied only in CLIMB/TURN). Examples: 0° at 85 mm, 5.3° at 140 mm, 9.8° at 180 mm, 20.3° at 270 mm.
  Without the margin (scenario 1) the cruise-height limit is 2.6°.
* Bank is commanded only as far as the *measured* height allows. With no valid rangefinder no added bank is commanded (unchanged); the float-gap abort is kept (`SGG_ABTCLR` 10 mm in gentle mode).
* Rudder to tighten the turn: `SGG_RSK` (deg/s of extra yaw rate on top of the coordinated rate). The extra skid rolls the airplane (the earlier flat skid rolled 5-6° and touched a float), so the script adds
  opposite aileron `SGG_AIL` (0.3 x skid) and throttle `SGG_THR` (0.6 %/(deg/s)) for the sideslip drag.
* Slant-range tilt correction `h = range*cos(roll)*cos(pitch)` (minus the sensor lever arm) was already in `update_height()`.
* **Wave-adaptive turn height stub** (`SGG_WAVE=1`, default 0 = off): ring buffer of the rangefinder height, `Hs ~ 4 x RMS` over `SGG_WAVE_T` s, target height = `SGG_H + SGG_WAVEK * Hs` (k ~ 2).
  Unvalidated: the RMS also contains our own heave and sensor noise; calibrate over real water before turning it on.
* Parameters live in a second table (key 73, prefix `SGG_`, 20 notches) because the first table (`SGT_`, key 72) is full. Script-created params must be set over MAVLink after the "loaded" message (fly_sitl.py does this).

### Why the rudder "did not respond" (root cause found)
In ArduPlane 4.5 `vehicle:nav_scripting_enable()` never sets `nav_scripting.run_yaw_rate_controller` (it is only set to true on timeout/done), so the stock yaw-rate loop stays off:
PIDY = 0 and the rudder sat at 1500 us while the script ran. Fix: call `vehicle:set_rudder_offset(0, true)` every loop (`SGG_RUDFIX=1`, default). Also required on the real FC: `YAW_RATE_ENABLE=1`, `ACRO_YAW_RATE=60`
and yaw-rate gains (SITL: `YAW_RATE_FF 1.0`, `YAW_RATE_P 0.3`, `YAW_RATE_I 0.1`, see `params/snoopy_sitl.parm`). Verified: rudder PWM now follows the script (max |rudder| 0.08 -> 0.34).
**Consequence:** the old 45° pop-up (it7) was tuned with a dead rudder. With the rudder alive and unchanged script (scenario 5b) it drifts wide, sideslips 15° and touches the water; it7 needs a re-tune before it is flown with `SGG_RUDFIX=1`
(for now `SGG_RUDFIX=0` keeps the it7 behaviour).

### Operating rules (decided 2026-12-06)
* **Pop-up mode = bank-only.** The rudder is used only to coordinate the turn (sideslip ~0). No rudder skid assist (`SGG_RSK=0`) and never full rudder assist in the pop-up: scenario 5b (it7 script + live yaw-rate loop) sideslipped 15° and struck at -3 mm float gap. Until the pop-up is re-tuned for coordination-only rudder, fly it with `SGG_RUDFIX=0` (the it7 behaviour, scenario 5).
* **Recommended everyday turn: gentle 20° at ~270 mm** (`SGG_ON=1 SGG_H=0.27 SGG_BANK=20`): 91 m wide, 12 s per 180°, 1.11 g, min float gap 52 mm, no rudder assist needed.
* Rudder skid assist (`SGG_RSK`) is an optional small-angle tool for the 5-10° turns only (<= 3 deg/s extra yaw rate).

## 2. Results (SITL, 180°, `figures/fig_turn_scenarios.png`, `figures/turn_metrics.json`)
| # | scenario | bank (max) | peak height | width of 180° | time for 180° | min float gap | peak load | thr mean/max | max sideslip |
|---|---|---|---|---|---|---|---|---|---|
| 1 | lazy 2.6 deg @ 85 mm | 2.6° | 132 mm | 854 m | 113.2 s | 30 mm | 1.01 g | 58/60 % | 0.3° |
| 2 | gentle 5 deg @ 140 mm | 5.2° | 201 mm | 420 m | 50.9 s | 61 mm | 1.06 g | 59/60 % | 1.1° |
| 3 | gentle 10 deg @ 180 mm + rudder assist | 9.9° | 224 mm | 185 m | 22.2 s | 58 mm | 1.07 g | 60/61 % | 3.7° |
| 4 | gentle 20 deg @ 270 mm | 20.2° | 286 mm | 91 m | 12.1 s | 52 mm | 1.11 g | 62/63 % | 4.8° |
| 5 | pop-up 45 deg @ 0.8 m (it7) | 46.5° | 957 mm | 44 m | 8.6 s | 63 mm | 1.50 g | 72/89 % | 5.7° |
| 3b | gentle 10 deg, no rudder assist | 9.7° | 231 mm | 215 m | 26.4 s | 59 mm | 1.06 g | 60/60 % | 2.0° |
| 5b | pop-up 45 deg + working rudder | 48.9° | 859 mm | 346 m | n/a s | -3 mm | 1.55 g | 59/90 % | 15.3° |

Width = lateral extent of the track from the initial line to the apex of the half-circle. Min float gap = lowest tip-float to water clearance during the turn (the 85 mm cruise hold itself sits at ~30-40 mm gap; GE hold in SITL is ~106 mm wing height at release).
Peak height is the highest wing-bottom height (includes the initial climb transient).

![scenarios](figures/fig_turn_scenarios.png)

Take-aways
* Width of a 180° turn scales ~1/bank: 2.6° -> 854 m, 5° -> 420 m, 10° -> 185 m, 20° -> 91 m, 45° pop-up -> 44 m. All flown without a float strike (min gap >= 30 mm, the design margin).
* Gentle turns cost very little load (1.01-1.11 g) and about 2-5 % throttle; the 45° pop-up costs 1.5 g and 89 % peak throttle.
* The height loop sags 15-20 mm below target during gentle turns, so the height-based bank rule trims the bank (10° target flew ~9.7-9.9°, but the 10° turn was wider than the ideal-circle prediction of ~170 m; 185 m with rudder assist, 215 m without).
  Rudder assist (3 deg/s extra) makes the 10° turn 14 % narrower and 4 s faster at the cost of 3.7° peak sideslip, roll disturbance cancelled by aileron.
* The lazy cruise-height turn works but needs 113 s and 850 m of room (pond scaled x5.5 for the video).

## 3. Videos (`video/` and `videos/`)
Per scenario: scenario title card -> chase view (time-lapsed where the real turn is long, tag shows xN) -> four 3 s REAL-TIME close-up replays (tail cam: elevators + rudder; wing-L cam: aileron + flap; prop cam: rudder + props; wing-R cam),
with a telemetry bar (height above water, speed, bank, pitch, load g, throttle, float gap, control-surface deflections in degrees, EDF %), mini ground-track map, stage timeline (CLIMB / BANK / TURN / ROLL-OUT / SETTLE), attitude indicator, T+ clock.
Only the @VibeChiefEngr tag appears; the environment is the anonymous generic pond with woods (no real location). 1080p30 H.264.

* Control surfaces (ailerons, elevators, rudder) are rotated about hinge lines from the logged normalized servo outputs of the SITL physics log (the same values the flight controller wrote to SERVO1/2/4), with the physics model's scales (20° / 25° / 25° per unit). In the gentle turns the deflections are only a few degrees, so they are subtle but true to scale; exact degrees are in the readout. Flaps are not commanded by the script (neutral).
* Props spin from their stock animation; the bow EDF channels are single meshes without a visible rotor, so the EDF state is shown as a % in the readout (EDFs are off in these scenarios).
* Pond/shore/trees/ripple textures are scaled by K (1 to 5.5) so the long turns stay inside the pond. The trajectory is the SITL one, not scaled.
* Pipeline: `run/` (SITL, metrics) -> `video/prep_scene.py` (scene CSV/JSON) -> `video/anim_scene.py` (Blender Eevee, minis only) -> `video/overlay.py` (Pillow overlay + title card) -> `video/compose2.py` (Blender VSE -> H.264) and `video/compose_montage.py` (montage).

**Beauty-shot reel** (`videos/s4_reel.mp4`, recommended 20° turn, 12 s real time, no restart of the main renders): low side pacing shot at model height, head-on shot with the camera backing off as the craft approaches, high-angle shot over the wake. Built from `video/prep_reel.py` + the `reel` mode of `anim_scene.py`.
Shot ideas taken from real A-90 footage; not yet applied to the five main videos (next render pass): add the pacing/head-on/high-angle shots to each scenario, slower close-ups, and a real spray/wake trail (only the existing wake-shader gate is in the water material now). Videos are silent (no music).

### Rate badge, scale notes and score (added later)
* Every frame carries a playback-rate badge next to the SIM TIME clock: green `REAL TIME 1.0x`, amber `TIME-LAPSE N.Nx`, blue `SLOW-MO 0.xx x`, computed as sim seconds per video second from the scene CSV `t_sim` (chase views are 1.5-11.6x, close-ups and the reel are 1.0x). The T+ clock is true sim time since the switch edge. The title card shows the real 180° turn duration; when the pond scenery is scaled (K > 1) a small `scenery xK` note appears in the bar and on the card.
* **Soundtrack: original synthesized dark-synth score** (`audio/synth_score.py`, numpy/scipy only, no samples, no downloaded or third-party audio): 120 BPM A-minor 16th-note bass arpeggio (Am-F-C-G), low drone, title swell, riser + impact at the turn start and at bank-in, soft pad under the real-time close-ups, pings on cuts, fade-out; mixed to -16 LUFS, peak <= -1.2 dBFS (`audio/loudnorm.sh`). Credit line `Music: original synth score` on the title card and in the last 3 s. `*_score.mp4` = video + AAC 192k; the silent masters (`s*.mp4`) are kept. Nothing from any film score is used.
* Reel and montage: `s4_reel*.mp4` (13.6 s), `montage_all_scenarios*.mp4` (43.5 s, cut with ffmpeg from the masters).

## 4. Reproduce
```
# on the SITL mini, from ~/snoopy/turn_scen
run/run_scenarios.sh                    # 7 SITL runs, ~10 min each; then  run/fetch.sh RUN ; run/turn_metrics.py figures
# on a render mini, from ~/snoopy_video/ts (scene csv/json from video/prep_scene.py RUN NAME "TITLE" "SUB")
./run_scene.sh s3_g10r                  # render (~3.4 s/frame at 16 samples) + overlay + mp4
```
Single scenario example: `SGG_ON=1 SGG_H=0.18 SGG_BANK=10 SGG_RSK=3` on top of `params/snoopy_sitl.parm`.

## 5. Real-airplane checklist
`YAW_RATE_ENABLE=1`, `ACRO_YAW_RATE=60`, `YAW_RATE_FF/P/I` tuned, `SGG_RUDFIX=1`, `SGG_ON=1`, `SGG_H` (0.14-0.27 m), `SGG_BANK` (<= phi_max shown above), start with `SGG_RSK=0`, test over open water with a safety pilot on the LOW switch position.
Check that the rangefinder is valid in the turn (the script adds no bank without it) and that the wave stub stays off until validated.

## 6. Assumptions and limits
* Rail launch; first the GE hold settles at ~106 mm, not 85 mm, in SITL.
* Height loop sags 15-20 mm in turns; flaps neutral; calm water (no waves, no wind) in SITL; the wave stub is untested.
* Pop-up scenario 5 is the it7 script with a dead rudder (for comparison); with a working rudder it needs a re-tune (5b).
* Speed flown ~13 m/s against the 12.5 target.
