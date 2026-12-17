# Snoopy V1 flight-controls regression (unclass export)

Run 20261216-194339, 2026-12-16 19:43:39 host local time (America/New_York). V1 overall: **PASS**.

## T0: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T0.sign | IBIT: surface command sign -> angular accel sign (elev/ail/rud) + sweep sign (incl. flap) | 0 / 0 count | 0 | PASS |
| T0.travel | IBIT: full-deflection sweep end-hold position / command, worst surface | 0.99 / 0.97 frac | 1 | PASS |
| T0.deadtime | IBIT: measured dead time vs DroneCAN 7.5 + servo 15 ms spec (1 tick = 2.5 ms) | 2.5 / 5.0 ms | 0 | PASS |
| T0.slew | IBIT: peak surface rate / 269.2 deg/s ES08MA II slew (must not exceed) | 1.0001 / 1.05 - | 1 | PASS |
| T0.slew_reach | IBIT: full swing reaches the slew limit (actuator model alive) | 0.95 / 0.8 - | 1 | PASS |
| T0.servo9495 | IBIT: SERVO 94/95 boot->takeoff->cruise ownership conflicts | 0 / 0 frames | 0 | PASS |
| T0.conflict_det | IBIT: 94/95 conflict detector self-test (forced double write is caught) | 0 / 0 - | False | PASS |
| T0.lru_rates | IBIT: LRU update rates IMU 400 / pitot 100 / ToF 50 / GPS 10 Hz | 1.0 / 5.0 % | 0 | PASS |
| T0.health | IBIT: all ISM health flags good, no synthetic airspeed, on healthy LRUs | 0 / 0 - | False | PASS |
| T0.fault_trip | IBIT: stale/out-of-range ToF, pitot, GPS, IMU each trip their fault flag (7 cases) | 0 / 0 count | 0 | PASS |
| T0.tof_latency | IBIT: ToF stale/out-of-range -> tof_ok = false latency (ISM T_INVALID 0.5 s) | 0.6 / 1.0 s | 0.48 | PASS |
| T0.synth | IBIT: synthetic airspeed fallback error during a pitot dropout | 0.5 / 1.0 m/s | 0 | PASS |
| T0.ibit_pass | Boot: IBIT pass + EDF armed + battery OK -> PREFLIGHT/IBIT -> TAKEOFF allowed | 0 / 0 - | False | PASS |
| T0.interlocks | Boot: TAKEOFF blocked on IBIT fail / EDF disarmed / low V / low SoC / 4S-in-3S (5 cases) | 0 / 0 count | 0 | PASS |
| T0.edf_interlock | Boot: SERVO 94/95 output held at 0 while the EDFs are disarmed | 0 / 0 - | 0 | PASS |
| T0.pitot_fb | IBIT: pitot-lost fallback mode logic (hold/synthetic blend, latch, wind-vector synthetic, baro-aided height, safe-return director phases, warning, speed floor; 10 unit cases) | 0 / 0 count | 0 | PASS |

## T1: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T1.sm_min | min static margin over CG corners | 0.05 / 0.02 MAC | 0.4026 | PASS |
| T1.sm_max | max static margin (nose-heavy / elevator power) | 0.55 / 0.7 MAC | 0.4631 | PASS |
| T1.de_trim | |cruise trim elevator| / travel, worst CG corner | 0.5 / 0.75 frac | 0.1161 | PASS |
| T1.height_stab | Irodov margin x_alpha - x_h, worst CG corner | 0.05 / 0.0 MAC | 0.2388 | PASS |
| T1.dCLdh | heave stiffness dCL/d(h/c) at cruise (must be < 0) | -0.05 / 0.0 1/(h/c) | -0.2687 | PASS |

## T10: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T10.sea_gap | changing sea state (calm/10/25 mm/calm, sensors): min float clearance (= T5.waves gate) [GEA-REQ-004] | 10.0 / 0.0 mm | 33.85 | PASS |
| T10.sea_valid | test validity: low cruise active when the 25 mm waves arrive | 0 / 0 - | False | PASS |
| T10.sea_exit | 25 mm waves arrive -> command back at nominal [GEA-REQ-003] | 1.5 / 3.0 s | 0.52 | PASS |
| T10.sea_floor | height command never below the low-cruise height [GEA-REQ-001] | 0 / 0 - | False | PASS |
| T10.sea_reentry | returns to low cruise once the sea calms [GEA-REQ-002] | 0 / 0 - | False | PASS |
| T10.sea_low_info | INFO: fraction of the changing-sea run with the command lowered | 0 / 0 - | 0.5957 | INFO |
| T10.fault_valid | test validity: low cruise active when each sensor fault is injected | 0 / 0 - | False | PASS |
| T10.fault_exit | ToF dropout / ToF +40 mm bias / pitot dropout at low cruise -> fail-safe to nominal [GEA-REQ-005] | 1.0 / 2.0 s | 0.5 | PASS |
| T10.fault_gap | sensor faults at low cruise: min float clearance (= T7.glint_gap / T7.tofloss_gap) [GEA-REQ-005] | 15.0 / 5.0 mm | 27.9 | PASS |
| T10.fault_lockout | no re-entry to low cruise within the fault lock-out [GEA-REQ-005] | 0 / 0 - | False | PASS |
| T10.lowgust_adm | +/-G_MIN longitudinal gust at low cruise (sensors): float clearance kept = M_CLR [GEA-REQ-006] | 25.0 / 10.0 mm | 39.84 | PASS |
| T10.lowgust_design | unwarned +/-1.5 m/s design gust at low cruise (sensors): no float strike (= T3.clear) [GEA-REQ-006] | 5.0 / 0.0 mm | 14.96 | PASS |
| T10.speedstep | +/-10 % airspeed command step at 110 and 85 mm: max height excursion [GEA-REQ-007] | 25.0 / 40.0 mm | 15.96 | PASS |
| T10.speedstep_gap | +/-10 % speed steps: min float clearance [GEA-REQ-007] | 25.0 / 10.0 mm | 38.4 | PASS |
| T10.speedstep_legacy | INFO: same steps with the legacy mixing (before) | 0 / 0 mm | 38 | INFO |
| T10.binding_cf | INFO: controls-fixed trim height shift per +1 % speed (plant) | 0 / 0 mm | 22.9 | INFO |
| T10.zeta | closed-loop height damping from 10 mm steps at 85 and 110 mm (= T3.zeta) [GEA-REQ-008] | 0.3 / 0.15 - | 0.6014 | PASS |
| T10.range_calm | calm water: adaptive vs fixed 110 mm propulsive energy per km (range gain >= 0) [GEA-REQ-009] | 0.0 / -1.0 % | 3.938 | PASS |
| T10.range_rough | INFO: 25 mm waves: adaptive vs fixed (expected ~0: stays at 110) | 0 / 0 % | 0 | INFO |
| T10.lowfrac_calm | INFO: calm 60 s run, fraction of time lowered | 0 / 0 - | 1 | INFO |

## T2: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T2.hump | min net forward-accel margin m*a_min before liftoff (hump or post-ramp-off), worst chain | 2.0 / 1.0 N | 4.208 | PASS |
| T2.liftoff_t | liftoff time, worst chain (planar model) | 4.0 / 6.0 s | 2.874 | PASS |
| T2.liftoff_x | liftoff distance, worst chain | 20.0 / 30.0 m | 13.86 | PASS |
| T2.water_pitch | peak planing pitch | 10.0 / 13.0 deg | 7.064 | PASS |
| T2.suction | peak jet-induced wing suction in the 40-80 mm band | -0.5 / -1.5 N | 0 | PASS |
| T2.recontact | water re-contact after liftoff | 0.0 / 0.2 s | 0 | PASS |
| T2.nosein | nose-in / porpoise dig | 0 / 0 - | False | PASS |
| T2.edf_mAh | bow-EDF charge used, worst chain | 30.0 / 50.0 mAh | 24.89 | PASS |
| T2.servo9495 | SERVO 94/95: rampoff and popup writing in the same frame (OSM arbitration) | 0 / 0 frames | 0 | PASS |
| T2.rampoff_replay | INFO: FACS ramp-off trigger replay vs plant state machine | 0 / 0 s | 0.26 | INFO |

## T3: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T3.overshoot | worst height-step overshoot | 25.0 / 40.0 % | 5.496 | PASS |
| T3.settle | worst settling time (band max(10 %, 3 mm)) | 2.0 / 3.5 s | 1.48 | PASS |
| T3.zeta | pitch-heave damping (from step overshoot) | 0.3 / 0.15 - | 0.6784 | PASS |
| T3.clear | min float/water clearance over the step sequence | 5.0 / 0.0 mm | 12.03 | PASS |
| T3.hold_rms | INFO: RMS height error in the last 1.5 s of each step | 0 / 0 mm | 1.364 | INFO |
| T3.servo_sat | servo saturation (any surface at +/-100 %), % of time | 5.0 / 15.0 % | 0 | PASS |
| T3.orig30 | INFO: min float gap if the original 30 mm step is commanded (floor 35 mm) | 0 / 0 mm | 8.631 | INFO |

## T4: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T4.tip_clear | min wingtip-float clearance, all turn classes (Large IGE, Medium 20, Tight 30) | 25.0 / 10.0 mm | 41.21 | PASS |
| T4.speed_loss | speed loss from turn entry | 2.0 / 3.5 m/s | 0.8787 | PASS |
| T4.recovery | rollout / descent start -> back in the cruise +/- 15 mm GE band (held 1 s) | 6.0 / 10.0 s | 2.38 | PASS |
| T4.alpha | peak free-air CL / CLmax (stall margin) | 0.8 / 0.9 - | 0.603 | PASS |
| T4.servo_sat | servo saturation, % of time (both turns) | 5.0 / 15.0 % | 0 | PASS |
| T4.aileron | peak aileron command / full travel (roll authority margin) | 0.9 / 1.0 frac | 0.794 | PASS |
| T4.ay_rms | lateral specific force RMS while banked (ball in centre; 0.05 g / 0.10 g) | 0.49 / 0.98 m/s2 | 0.3931 | PASS |
| T4.large_popup | Large IGE turn stays in ground effect (no pop-up) | 200.0 / 300.0 mm | 147.4 | PASS |
| T4.large_clear | Large IGE turn tip-float clearance | 25.0 / 10.0 mm | 41.21 | PASS |
| T4.large_rad | INFO: Large turn radius | 0 / 0 m | 144.2 | INFO |

## T5: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T5.vgust | +/-1.5 m/s 1-cos vertical gust (surface-blocked, H 0.5/1/2 m) | 25.0 / 0.0 mm | 57.24 | PASS |
| T5.lgust | +/-1.5 m/s 1-cos longitudinal gust (H 4 m) | 25.0 / 0.0 mm | 35.46 | PASS |
| T5.waves | +/-25 mm sinusoidal waves, lambda 1.5 and 6 m | 10.0 / 0.0 mm | 57 | PASS |
| T5.pitch | peak pitch deviation, all gusts | 5.0 / 8.0 deg | 2.513 | PASS |
| T5.recovery | gust end -> back within 10 mm of hold (held 0.5 s) | 2.0 / 4.0 s | 0.9 | PASS |
| T5.uniform_info | INFO: unblocked uniform -1.5 m/s, H 2 m (old over-conservative gate) | 0 / 0 mm | -0.1862 | INFO |
| T5.servo_sat | servo saturation, % of time (worst gust/wave case) | 5.0 / 15.0 % | 0 | PASS |
| T5.trade_h85v12p5 | INFO trade: longitudinal gust min float gap at the old 85 mm / 12.5 m/s cruise | 0 / 0 mm | 6.618 | INFO |
| T5.trade_h110v14 | INFO trade: ... at 110 mm / 14 m/s cruise | 0 / 0 mm | 35.46 | INFO |
| T5.trade_h120v14 | INFO trade: ... at 120 mm / 14 m/s cruise | 0 / 0 mm | 44.53 | INFO |

## T6a: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T6a.yaw | heading excursion after one bow EDF fails mid-hump | 10.0 / 20.0 deg | 1.983 | PASS |
| T6a.rudder | max rudder yaw moment / EDF asymmetric moment at failure | 1.5 / 1.0 - | 4.315 | PASS |
| T6a.liftoff | liftoff time continuing on one EDF | 6.0 / 8.0 s | 3.428 | PASS |
| T6a.nosein | nose-in after the failure | 0 / 0 - | False | PASS |

## T6b: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T6b.sink | touchdown sink rate, power-off flare from GE cruise | 0.3 / 0.6 m/s | 0.03374 | PASS |
| T6b.pitch | pitch at touchdown (nose-up) | 2.0 / 0.0 deg | 2.864 | PASS |
| T6b.post_pitch | min pitch in the 2 s run-out | -3.0 / -8.0 deg | -1.454 | PASS |
| T6b.nosedig | bow point under water during run-out | 0 / 0 - | False | PASS |
| T6b.bounce | CG rise after first water contact (bounce) | 10.0 / 25.0 mm | 0.1745 | PASS |
| T6b.relift | re-lift after touchdown (> 0.1 s with no water contact) | 0 / 0 - | False | PASS |
| T6b.swing | flare smoothness: largest height climb-back between power cut and touchdown | 10.0 / 25.0 mm | 5.676 | PASS |
| T6b.elev_release | elevator servo command released to centre (SERVO8_TRIM) on the water, last 1 s of run-out | 3.0 / 8.0 deg | 0 | PASS |

## T7: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T7.hold_gap | sensor-driven height steps (50-164 mm): min float clearance | 5.0 / 0.0 mm | 17.92 | PASS |
| T7.hold_rms | sensor-driven hold: RMS height error at end of each step | 6.0 / 10.0 mm | 2.842 | PASS |
| T7.hold_os | sensor-driven steps: worst overshoot (noise floor ~5 mm RMS) | 12.0 / 20.0 mm | 10.49 | PASS |
| T7.hold_settle | sensor-driven steps: settling (band max(10 %, 8 mm)) | 3.6 / 4.0 s | 2.48 | PASS |
| T7.est_h | estimator height error vs truth, RMS | 4.0 / 8.0 mm | 1.437 | PASS |
| T7.est_hd | estimator vertical-speed error vs truth, RMS | 0.03 / 0.06 m/s | 0.00494 | PASS |
| T7.turn_clear | 30 deg pop-up turn on sensors: min wingtip-float clearance | 25.0 / 10.0 mm | 71.77 | PASS |
| T7.turn_recovery | 30 deg pop-up turn on sensors: rollout -> GE band | 6.0 / 10.0 s | 2.26 | PASS |
| T7.lgust | +/-1.5 m/s longitudinal gust on sensors: min float gap | 25.0 / 0.0 mm | 34.59 | PASS |
| T7.waves | +/-25 mm waves on sensors: min float gap | 10.0 / 0.0 mm | 50.98 | PASS |
| T7.glint_gap | ToF glints (+150/-40/+100/-45 mm) + 0.4 s dropout during a descent: min float gap | 15.0 / 5.0 mm | 51.56 | PASS |
| T7.glint_dev | glint/dropout stress: max height deviation vs the fault-free sensor run | 12.0 / 25.0 mm | 10.28 | PASS |
| T7.glint_est | glint/dropout stress: max estimator height error | 15.0 / 30.0 mm | 14.16 | PASS |
| T7.pitot_gap | pitot dropout 1-4.5 s through a +/-1.5 m/s gust: min float gap | 25.0 / 0.0 mm | 27.73 | PASS |
| T7.pitot_verr | pitot dropout: max airspeed estimate error (GPS-minus-held-wind fallback) | 2.0 / 3.0 m/s | 1.461 | PASS |
| T7.servo_sat | all T7 cases: servo saturation, % of time | 5.0 / 15.0 % | 0 | PASS |
| T7.chatter_hold | elevator command RMS rate, noisy hold (limit 25 % / 37 % of the 269 deg/s servo rate) | 67.0 / 100.0 deg/s | 34.94 | PASS |
| T7.chatter_all | elevator command RMS rate, worst T7 case (gusts) | 100.0 / 150.0 deg/s | 39.17 | PASS |
| T7.tofloss_gap | 2 s ToF loss -> RECOVERY attitude hold: min float gap | 15.0 / 5.0 mm | 74.27 | PASS |
| T7.tofloss_stuck | Mode Manager returns to CRUISE after ToF recovers | 0 / 0 - | False | PASS |

## T8: PASS

| gate | description | pass / warn | value | status |
|---|---|---|---|---|
| T8.dyad_compile | Dyad SnoopySystems + snoopy_t8_power.dyad compiled & bench solved (0 ok, 1 no record, 2 failed) | 0 / 1 - | 0 | PASS |
| T8.dyad_parity | Julia T8 power chain vs compiled Dyad SnoopyT8Bench3S/4S: max error (V, I, T) | 2.0 / 5.0 % | 0.108 | PASS |
| T8.servo_rate | peak surface rate / 269.2 deg/s ES08MA II slew, worst-case sortie | 1.0001 / 1.05 - | 1 | PASS |
| T8.servo_rate_sat | time any surface runs at >= 98 % of the slew limit (rate clipping) | 5.0 / 15.0 % | 0.05492 | PASS |
| T8.servo_speed | loaded servo speed available / required (torque-speed line, 5.0 V) | 1.2 / 1.0 - | 1.293 | PASS |
| T8.servo_torque | ES08MA II stall torque @ 5 V / peak hinge+inertia torque | 2.0 / 1.2 - | 5.662 | PASS |
| T8.bec_peak | peak simultaneous servo current vs Pololu D24V50F5 5 A (pass at 50 %) | 2.5 / 5.0 A | 0.1991 | PASS |
| T8.bec_rms | RMS servo current, all segments | 1.0 / 2.5 A | 0.02761 | PASS |
| T8.bec_stall | all 4 servos stalled (0.7 A ASSUMED each) vs 5 A BEC | 5.0 / 6.0 A | 2.824 | PASS |
| T8.tail_deficit | airborne tail thrust demand the tail drive cannot deliver at its current limit | 0.16 / 0.4 N | 0.00359 | PASS |
| T8.tail_peak | tail motor current peak vs the configured tail current limit (motor datasheet maximum is higher) | 23.0 / 30.0 A | 23 | PASS |
| T8.esc_peak | ARK 4IN1 per-channel peak vs 25 A closed-bay derate (50 A with airflow) | 25.0 / 50.0 A | 23 | PASS |
| T8.edf_peak | bow EDF current per fan vs AEO M1306-8000KV 17.6 A @ 12.6 V datasheet max | 17.6 / 20.0 A | 14.78 | PASS |
| T8.pack_C | 3S 1300 pack peak C-rate (gate 40C real vs 130C marketing) | 40.0 / 65.0 C | 39.02 | PASS |
| T8.vcell_hump | min loaded cell voltage, takeoff hump at 30 % SoC (EDFs + tail full) | 3.3 / 3.0 V/cell | 3.375 | PASS |
| T8.vcell_turn | min loaded cell voltage, 30 deg pop-up turn at 20 % SoC (BATT_CRT 3.40) | 3.4 / 3.3 V/cell | 3.562 | PASS |
| T8.pack_dT | adiabatic bagged-pack temperature rise per aggressive cycle | 15.0 / 25.0 K | 1.18 | PASS |
| T8.endur_nom | nominal pond cruise 110 mm / 14 m/s endurance, 100 -> 20 % SoC | 10.0 / 6.0 min | 10.45 | PASS |
| T8.endur_wc | worst-case sortie: assisted takeoff + repeated 30 deg figure-8s/gusts/waves to 20 % SoC | 5.0 / 3.0 min | 8.121 | PASS |
| T8.energy | energy closure: OCV energy = terminal energy + I2R loss, per cycle | 1.0 / 3.0 % | 0.0004771 | PASS |
| T8.cruise_I | INFO: nominal cruise pack current (incl. avionics + servos) | 0 / 0 A | 5.678 | INFO |
| T8.info_4s_hump | INFO 4S 3300 (hw34): min cell V at the 30 % SoC hump, same thrust | 0 / 0 V/cell | 3.528 | INFO |
| T8.info_4s_nom | INFO 4S 3300 (hw34): nominal cruise endurance (+232 g NOT flown) | 0 / 0 min | 34.5 | INFO |
| T8.info_4s_wc | INFO 4S 3300 (hw34): worst-case sortie endurance (+232 g NOT flown) | 0 / 0 min | 28.51 | INFO |

