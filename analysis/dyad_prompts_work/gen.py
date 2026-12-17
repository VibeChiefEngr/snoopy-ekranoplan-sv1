COMMON = """Context: extend the existing Dyad project SnoopySystems (Project Snoopy, a 1:40 all-printed A-90 Orlyonok RC ekranoplan). First read dyad/snoopy.dyad (SnoopyLongitudinal: reuse its ground-effect, tail and hull formulas, do not start over), agent_resources/docs and agent_resources/skills/multibody/SKILL.md. Rules: SI units only. Every number is a named parameter with a one-line comment ending in a tag: [CAD], [DATASHEET], [STUDY], [DERIVED] (say how) or [ASSUMED] (say why). Use the values given here exactly; if you think one is wrong, keep it and flag it in summary.md. New models go in new dyad/*.dyad files; never edit generated/ or delete existing components. Save every result as CSV and PNG (labelled axes with units) in the outputs/ folder named below, plus a summary.md there with the key numbers, each check below with its value and PASS/FAIL, the assumptions you added, and anything that failed to compile or converge. If a library feature is missing, use the simplest equivalent and say so."""

P = {}
P[1] = """STAGE 1 of 6: electrical power train (file dyad/snoopy_propulsion.dyad, outputs in outputs/s1_electrical/).

Build: SnoopyBattery, SnoopyEscChannel, SnoopyBldcMotor, SnoopyPropRotor, SnoopyContraRotor, SnoopyEDF and SnoopyPowerTrain. Topology: one 3S LiPo -> one 4-in-1 ESC (4 independent channels: EDF-L, EDF-R, contra front rotor, contra rear rotor) -> loads; plus a 5 V UBEC for servos and avionics.

Data:
- Battery CNHL Black 3S 1300 mAh 100C [CAD BOM, mass 118 g is a class estimate]. 3 cells, 1.3 Ah, 100C rating (marketing), OCV per cell vs state of charge: 1.0:4.20, 0.9:4.10, 0.8:4.03, 0.7:3.97, 0.6:3.92, 0.5:3.87, 0.4:3.83, 0.3:3.79, 0.2:3.73, 0.1:3.65, 0.05:3.55, 0.0:3.30 [ASSUMED generic LiPo]. Pack internal resistance 0.025 ohm [ASSUMED, ~8 mohm/cell]. Pack lead 14 AWG round trip 0.0025 ohm [DERIVED 0.0083 ohm/m x 0.3 m]. Make the pack a parameter set so a CNHL MiniStar 3S 1000 mAh 98 g can be swapped in.
- ESC: 4-in-1 BLHeli_S, 35 A per channel [CAD BOM class, rating ASSUMED], max duty 0.97 [STUDY], efficiency 0.95 [STUDY] (model as conduction loss 0.005 ohm per channel plus switching loss), throttle to duty linear.
- Contra: Himax CR2805-1430 = two HC2805-1430 motors: Kv 1430 rpm/V, Rm 0.245 ohm, I0 0.6 A, 11 A max for 15 s, 27 g each [DATASHEET Himax]. Phase leads 20 AWG 0.75 m: add 0.050 ohm line-line per motor [DERIVED 2 x 0.75 m x 0.0333 ohm/m]. Rotor plus prop inertia 7e-6 kg*m2 each [ASSUMED]. Props APC 6x4E (front) and 6x4EP (rear), D = 0.1524 m; use the 6x4E table for both (6x4EP table not on hand). Rear rotor sees front slipstream: V_rear = V + K*v_i with v_i = (-V + sqrt(V^2 + 2T/(rho*A)))/2 and K = 1 [STUDY].
- APC 6x4E at 15000 rpm, J: Ct, Cp: 0:0.1193,0.0497; 0.0847:0.1142,0.0518; 0.1695:0.1076,0.0534; 0.2542:0.0991,0.0540; 0.3390:0.0885,0.0531; 0.4237:0.0756,0.0501; 0.5084:0.0608,0.0449; 0.5932:0.0446,0.0378; 0.6779:0.0277,0.0288; 0.7626:0.0108,0.0184. T = Ct*rho*n^2*D^4, P = Cp*rho*n^3*D^5, rho 1.225, n in rev/s.
- EDF: AEO RC Power-X 30 mm, 11 blades, 25.8 g each [DATASHEET turbines-rc]. Datasheet points (volts, amps, thrust gf): 7.4:8.1:85; 8.4:9.7:103; 11.1:15.2:197; 12.6:17.6:211. Fit T(V) and I(V) through them (do NOT use T proportional to V^2). Fan area 7.07e-4 m2; airspeed lapse T = T0*(1 - V/Vj), Vj = sqrt(T0/(rho*A)). Spin-up time constant 0.15 s [ASSUMED]. EDF leads 18 AWG, 0.25 m [ASSUMED]: 0.0105 ohm.
- Loads: avionics 2.5 W [STUDY] on the 5 V bus; servo load comes from stage 2 (use 3 W placeholder).

Analyses (all with SOC 100% and 30%):
a) Static (V=0) throttle sweep 0-100% for the contra, one EDF, and all-on: thrust, rpm, per-motor current, battery current, bus voltage with sag, electrical and shaft power, efficiency.
b) Thrust vs airspeed 0-16 m/s at throttle 25, 50, 75, 100% for the contra (both rotors) and one EDF; save as thrust_vs_airspeed.csv (columns: V, throttle, T_contra, I_contra, T_edf, I_edf). Stage 3 will use this as the thrust lapse table.
c) Throttle step 20% to 80% and a small-signal chirp (50% +/-10%): thrust rise time, -3 dB bandwidth and phase lag at 1, 2, 5, 10 Hz, for contra and EDF.
d) Worst case: all four channels at full throttle, V=0.

Checks (expected values come from our independent Python model at a loaded 10.7 V bus; accept +/-15%, otherwise explain):
1. Contra at 0.97 duty, V=0: about 6.4 N total, 12.4 A total (6.4 A per rotor), 136 W, 12,800 rpm. Per-rotor current must stay below 11 A.
2. One EDF at 10.7 V: about 1.8 N, 14 A.
3. All-on full throttle: about 10 N and 41 A battery current (about 31 C on 1.3 Ah). Report each ESC channel current vs 35 A, battery C-rate vs 100C and vs 0.8 x 100C, minimum bus voltage, and static thrust-to-weight for 1.534 kg and 1.369 kg (design rule: at least 0.70).
4. Report the thrust and current at which the contra alone holds 1.26 N (cruise drag [STUDY]) and the resulting cruise battery current and power (study value about 40 W including avionics).
Finish with a short list of which numbers disagree with the datasheet points and by how much."""

P[2] = """STAGE 2 of 6: servo actuators and control linkages (file dyad/snoopy_actuators.dyad, outputs in outputs/s2_actuators/).

Build SnoopyServo (EMAX ES08MA II) and SnoopyControlChannel (servo + linkage + hinge load), instantiated four times: aileron (one servo drives BOTH ailerons through a bellcrank and two torque rods), flap (one servo, both flaps), elevator (one servo in the upper fin pocket, pushrod to the elevator horn, both elevators on one spine), rudder (one servo in the lower fin pocket).

Servo data [DATASHEET]: EMAX ES08MA II analog metal-gear, 12.9 g with lead, 4.8-6.0 V. At 4.8 V: stall torque 1.6 kgf*cm, 0.12 s/60 deg no load. At 6.0 V: 2.0 kgf*cm, 0.10 s/60 deg. Linearly interpolate with supply voltage; supply = 5 V UBEC [CAD BOM], parameter. Typical operating current 200 mA [DATASHEET]; stall current 0.7 A [ASSUMED]. Deadband 2 us, about 0.2 deg [ASSUMED]. Servo model: DC motor + gearbox with linear torque-speed line, proportional position loop, rate limit equal to the no-load speed, torque limit equal to stall torque, electrical current estimate. Command comes at 50 Hz zero-order hold [ASSUMED analog PWM frame] plus 5 ms latency [ASSUMED].

Linkage [CAD unless tagged]: horn arm 0.013 m (pushrod hole 13 mm from the shaft); servo arm 0.012 m [ASSUMED standard arm]; surface angle = servo angle x (servo arm / horn arm). Aileron bellcrank differential 1.66:1 up:down [STUDY 1:60 value, confirm for 1:40]. Printed-horn and Z-bend slop +/-0.5 deg at the surface [ASSUMED]. Hinge friction 0.002 N*m per surface [ASSUMED grease-packed bushings]. Torsional stiffness k = G*J/L for the torque member of each channel:
 - aileron: steel rod 2 mm x 0.506 m per side, G = 79 GPa [DERIVED k = 0.245 N*m/rad]
 - flap: carbon tube OD 4 / ID 3 mm x 0.260 m per side, G = 4.5 GPa [ASSUMED] (k about 0.30)
 - elevator: carbon spine 2 mm x 0.374 m per side, G = 4.5 GPa [ASSUMED] (k about 0.019, very soft; the outboard elevator hangs on this spine)
 - rudder: carbon rod 3 mm x 0.140 m, G = 4.5 GPa [ASSUMED] (k about 0.255)
Surface data: constant flap/aileron chord 0.03795 m. Aileron per side: span 0.246 m (y 0.27375-0.51975), mass 8.9 g. Flap per side: span 0.12525 m (y 0.1485-0.27375), 5.9 g. Elevator per side: E1 5.5 g + E2 6.8 g, hinge at 70% chord, area = 0.30 x tail area 0.09846 m2 split between sides [DERIVED]. Rudder: 9.8 g, hinge at 70% chord, area 0.30 x fin area 0.03230 m2 [DERIVED]. Surface moment of inertia about the hinge = m*c^2/3 using the mean chord [ASSUMED].
Hinge moment per surface: H = q*S_f*c_f*(Ch_alpha*alpha_local + Ch_delta*delta), Ch_alpha = -0.2 /rad, Ch_delta = -0.55 /rad [ASSUMED plain flap, no balance]. Design dynamic pressure from 1.4 x 11.4 m/s = 16 m/s [STUDY], q = 157 Pa; also q at 10 m/s. Maximum deflections: aileron +/-25 deg, flap 0-30 deg, elevator +/-25 deg, rudder +/-30 deg [ASSUMED]; show the servo travel needed.

Analyses per channel: (a) step responses 2, 5 and 15 deg at q = 61 Pa (10 m/s) and 157 Pa; (b) Bode (gain and phase) 0.1-20 Hz with small amplitude (rate limit not active) and the maximum amplitude vs frequency allowed by the rate limit, A_max(f) = rate_limit/(2*pi*f); (c) -3 dB bandwidth, frequency at 45 deg phase lag, phase lag at 1, 2, 5, 10 Hz; (d) torque margin: servo stall torque at the horn divided by the hinge moment at full deflection and q = 157 Pa (for the aileron, the sum of both sides); the project design rule is a safety factor of at least 3.0 and our earlier study found 1.4 for the shared aileron servo, so check that; (e) torsional wind-up angle between servo-side and outboard end of the elevator and aileron at 157 Pa and its first torsional natural frequency; (f) peak and mean current of the four servos, sum vs the 5 A UBEC.
Pass/fail: report the surface-level bandwidth, which channel is the slowest, which loads exceed the stall torque, and whether the elevator spine twist is above 2 deg at full hinge load."""

P[3] = """STAGE 3 of 6: 6-DOF airframe with aerodynamics, thrust lines and hull water contact (file dyad/snoopy_airframe.dyad, outputs in outputs/s3_airframe/).

Build SnoopyAirframe6DOF, a rigid body with 6 degrees of freedom (earth position x, y and CG height h; roll, pitch, yaw; body velocities u, v, w; rates p, q, r). Use MultibodyComponents (World, free body, external force and torque) if it supports applying aero/thrust/water forces at body points; otherwise write Newton-Euler equations with quaternion or Euler states in Dyad/ModelingToolkit and tell me. Body axes: x forward, y port (left), z up, origin at the CG; earth h is up. Replace the mass, inertia, and tail values of SnoopyLongitudinal with the values below (the old tail was undersized); keep its ground-effect, downwash and hull formulas. Provide two parameter sets: build_v4 (default) and design_lw.

Mass [CAD]: build_v4 m = 1.534 kg, CG 0.6365 m from the bow = 0.476 MAC; design_lw m = 1.369 kg, CG 0.642 m = 0.50 MAC. CG height z_cg = 0.087 m above the wing flat-bottom plane, y = 0. Inertia about the CG in body axes [DERIVED from the CAD mass table and STL meshes; kg*m2]: build_v4 Ixx 0.0520, Iyy 0.1620, Izz 0.1876, tensor Ixz +0.0259 (Ixy = Iyz = 0); design_lw Ixx 0.0513, Iyy 0.1456, Izz 0.1715, Ixz +0.0257.

Wing [CAD]: span 1.0395 m, area 0.24896 m2, MAC 0.24305 m, root/tip chord 0.290/0.189 m, LE sweep 15 deg, Clark Y 14%, wing AC at 0.25 MAC = 0.5815 m from the bow, so the wing is 0.0865 m below the CG at its flat bottom; use the wing aerodynamic centre 0.067 m below the CG [ASSUMED]. Keep the existing a0, alpha0, incidence, Cm0, CD0, e_w. Lift slope out of ground effect 4.02 /rad [CAD stability report]. Evaluate ground effect on at least 6 spanwise strips per half wing, each with its own local height (h_wing - y*sin(roll)), so roll stiffness in ground effect appears. Stall limiter: smoothly saturate the lift coefficient at CL_max 1.2 for the wing (flaps up) and 0.9 for the tail [ASSUMED, from the Dyad review], add a post-stall drag rise. Flaps: dCL/d(delta_f) = 0.45 /rad [DERIVED a_w x tau 0.42 x flap area fraction 0.27], CL_max +0.2 at full flap, dCm = -0.2 x dCL, dCD = 0.15 x delta_f^2 [ASSUMED]. Ailerons: roll moment by strip theory over y 0.27375-0.51975 m with tau_a = 0.42 [ASSUMED], chord 0.03795 m.
Tailplane [CAD]: span 0.74898 m, area 0.09846 m2, root/tip chord 0.20606/0.05686 m, LE sweep 45 deg, NACA 0010, incidence -4 deg [CAD datum is the wing flat bottom; flag if inconsistent with the existing model], AC 0.6925 m aft of the wing AC, 0.185 m above the CG, lift slope 3.47 /rad [CAD stability report], elevator effectiveness tau_e 0.5 [existing]. Elevator 30% of tail chord.
Fin [CAD]: area 0.03230 m2, height 0.1485 m, AC about 0.384 m aft of the CG and 0.110 m above it, NACA 0010, lift slope 1.5 /rad [ASSUMED Helmbold with T-tail end-plate AR_eff 1.0], rudder effectiveness 0.5 [ASSUMED]. Hull and floats weathercock: Cn_beta_hull -0.02 /rad [ASSUMED].
Floats [CAD]: y = +/-0.526 m, x 0.479-0.768 m from the bow (centre 0.013 m ahead of the CG), width 13.5 mm, bottom 0.02175 m below the wing flat bottom, top 0.029 m above it; roll clearance: floats touch water at 1.6 deg bank at wing height 0.15 MAC, 5.6 deg at 0.30 MAC, 10.7 deg at 0.50 MAC [CAD stability report]; report this as a flag, not a force, in flight.
Propulsion [CAD], using stage 1 thrust tables (thrust_vs_airspeed.csv):
 - Contra: axis horizontal along body x, y = 0, prop plane 0.288 m aft of the CG, thrust line z_T = +0.224 m above the CG. Net rotor torque = front minus rear (asymmetry flag). The prop is 0.16 m ahead of the tail root; propeller slipstream on the tail is NOT modelled (list as a limitation).
 - EDFs: outlet exit points 0.4045 m ahead of the CG, y = +/-0.056 m, 0.024 m below the CG. Each jet leaves 36 deg outward and 11 deg down (from channel points 182,19,75 to 232,56,63 mm [DERIVED from build40.py]), so each EDF force on the airframe is T x channel efficiency x (0.79 forward, +/-0.585 lateral outward-reaction cancelling in the pair, +0.19 up). Channel efficiency 0.85 [ASSUMED two bends]. Left/right throttles are independent inputs.
Hull water contact [CAD/existing]: generalise the existing two-point contact to four points (forebody, afterbody at the step 0.33 m aft of the CG, and the two floats) using the existing hump/planing drag; keel 0.103 m below the CG (the existing 0.035 m assumes the CG on the wing plane); float waterplane 0.0039 m2 each [ASSUMED rectangle]. Keep the existing V_hump 4.0 m/s but expose it; our study used 2.6 m/s [STUDY], so run both.
Wind: add a wind input (earth-frame vector); aerodynamics use air-relative velocity. Water is calm.

Tests and outputs:
1. Rest equilibrium afloat: draft vs CAD hydrostatics (study: about 22 mm at 1.369 kg, so about 25 mm at 1.534 kg), roll and pitch at rest.
2. Trim in free flight (hull off) at 8-14 m/s and wing height / MAC = 0.15, 0.30, 0.50: elevator, thrust, pitch, flap 0. Note stall speed (study: 9.0 m/s at 1.369 kg, 9.7 m/s at 1.594 kg in ground effect) and flag trims below 1.1 x stall.
3. Linearised modes at 10 m/s and 11.4 m/s, h/c about 0.4, in and out of ground effect: short-period, phugoid, height mode, roll subsidence, Dutch roll, spiral (frequency, damping, time constant). Cross-check the neutral point against the CAD stability report (free 0.709 m = 77.6% MAC, in ground effect 0.741 m = 90.7% MAC) and report the difference.
4. Open-loop time responses: elevator doublet, aileron step, rudder step, 5 s each, with plots.
5. Takeoff from rest at all-on full thrust (contra plus both EDFs) and contra-only: time and distance to liftoff, hump drag margin (thrust minus drag at the hump), peak battery current. Compare with the existing SnoopyTakeoff (about 1.8 s, 10.6 m at 0.82 T/W).
Keep the model fast enough for 60 s runs."""

P[4] = """STAGE 4 of 6: stabilisation and pilot loops (file dyad/snoopy_control.dyad, outputs in outputs/s4_control/).

Using SnoopyAirframe6DOF (stage 3), the four SnoopyControlChannel servo models (stage 2) and the stage 1 power train, build SnoopyAutopilot and a closed-loop test bench. Linearise the airframe at trim for 10 m/s and 11.4 m/s, wing height / MAC 0.4, build_v4, flaps 0 (use Dyad linear analysis if available, otherwise ModelingToolkit linearize plus ControlSystems), and design the loops from the linear model, then verify them nonlinearly.

Loops (cascaded, all gains as named parameters):
- Pitch: pitch-rate PID inside, pitch-angle P outside, to the elevator.
- Height hold in ground effect: wing height outer loop (radar altimeter, 5 mm RMS noise, 20 Hz [ASSUMED sensor]) commanding pitch angle; the existing model had an unstable height mode in some conditions, so report open-loop and closed-loop height-mode pole.
- Speed hold: airspeed (0.1 m/s noise, 20 Hz [ASSUMED]) to contra throttle with feed-forward from the stage 1 table; EDFs follow a takeoff schedule (full during the water run, off above 7 m/s [ASSUMED]).
- Roll: roll-rate PID inside, roll-angle P outside, to the ailerons; bank limit 5 deg because the floats touch water at 5.6 deg at 0.30 MAC [CAD]; heading hold outside that; rudder yaw damper plus turn coordination.
- Flap schedule: 0.26 rad for takeoff, 0.52 rad for landing, 0 for cruise [ASSUMED].
Sensors and computer: control loop 250 Hz [ASSUMED], gyro noise 0.5 deg/s RMS and attitude noise 0.3 deg RMS [ASSUMED], 4 ms total computation and output latency [ASSUMED], then the servo models (50 Hz frame, rate and torque limits, slop).

Design targets [ASSUMED, change only if you explain]: inner-loop crossover at most one third of the servo -3 dB bandwidth you measured in stage 2; gain margin at least 6 dB and phase margin at least 45 deg, evaluated with servo, latency and linkage included; no actuator rate saturation for a 1 deg pitch step.

Outputs:
1. Table of gains with the crossover frequency, gain margin and phase margin of each loop (open-loop Bode PNGs).
2. Closed-loop step responses: 1 deg pitch, 5 mm height, 5 deg bank, 10 deg heading, 1 m/s speed. Settling time and overshoot.
3. Bandwidth comparison table: servo bandwidth per channel, loop crossover, airframe short-period and Dutch-roll frequency and damping, ratio of each, and whether the loop crossover is above the short-period or Dutch-roll frequency.
4. Servo duty during the step tests: peak deflection, percent of time on the rate limit, percent of time at the position limit, peak servo current.
5. Sensitivity: repeat the pitch and roll margins with servo speed 20% lower and latency doubled, and with the aileron/elevator slop doubled; report which loop loses stability first.
Everything must be reusable by stage 5 as a component with a wind input."""

P[5] = """STAGE 5 of 6: full mission with wind and gust cases (file dyad/snoopy_mission.dyad, outputs in outputs/s5_mission/).

Using the stage 1-4 components (power train, servos, SnoopyAirframe6DOF, SnoopyAutopilot) build SnoopyMission and an analysis that runs a case list and saves one CSV row and one set of time histories per case. Mission, build_v4 mass, calm water: (1) water takeoff, all-on thrust, flap 0.26 rad; (2) climb to wing height / MAC 0.40 (hold 0.30-0.50) in ground effect; (3) cruise 40 s at commanded airspeed V_cmd (10 m/s and a second set at 11.4 m/s, because 10 m/s is only about 1.05 x stall at this mass [STUDY]); (4) a 90 degree turn with bank limit 5 deg (radius about 100 m at 10 m/s; floats touch water at 5.6 deg at 0.30 MAC [CAD]); (5) 20 s cruise, (6) descent and flare to touchdown with flap 0.52 rad, then rollout. Wind input is in the earth frame; define wind direction as the bearing the wind comes from, relative to the takeoff heading: 0 deg = headwind, 180 deg = tailwind, 45 deg = from front-right, 90 deg = from the right (crosswind).

Case list (use named parameters, loop over them):
A. Calm baseline.
B. Steady wind 3 m/s for the whole mission from 0, 180, 45 and 90 deg (4 runs).
C. 1-cosine discrete gust during the straight cruise, calm air otherwise: amplitude 1, 2 and 3 m/s in four directions: head-on (airspeed up), tail-on (airspeed down), vertical up, lateral from the right (12 runs). Gust u_g = (U/2)(1 - cos(pi*s/H)) for 0 <= s <= 2H with s = V*t from the start and H = 2.0 m (about 8 MAC) [ASSUMED standard critical gradient length]; also store a second set with H = 4.0 m.
D. Dryden turbulence, scale length 3 m [ASSUMED], sigma_u = sigma_v = sigma_w = 0.33, 0.67 and 1.0 m/s (peaks about 1, 2, 3 m/s), one fixed seed, run the whole mission (3 runs).
E. Combined: steady 3 m/s from 45 deg plus the 2 m/s vertical 1-cosine gust, and steady 3 m/s from 90 deg plus the 2 m/s lateral gust (2 runs).
F. Contra-only takeoff (EDFs failed off) and takeoff with one EDF failing at 1 s (2 runs).

Metrics per case (one CSV row each, plus time histories):
- Propulsion: peak and mean current of each rotor (limit 11 A for 15 s) and each EDF, peak and mean battery current and C-rate (rating 100C, design rule 80%), minimum bus and cell voltage, peak electrical power, energy used, resulting flight time for 80% usable capacity [STUDY endurance rule], static and hump thrust margin: thrust divided by hull+aero drag at the hump (design rules: at least 2.0 all motors, at least 1.1 contra-only [STUDY]), cruise thrust margin (at least 2.0 [STUDY]).
- Servos: percent of mission time at the position limit and on the rate limit for each of the four channels, peak hinge torque vs servo torque, peak servo current and the UBEC current.
- Flight: airspeed min and max with stall margin (flag any time CL is at its limit), peak bank, pitch and heading error, cross-track error, height min/max as wing height / MAC, float-strike flag (bank above the clearance angle for that height: 1.6 deg at 0.15 MAC, 5.6 deg at 0.30, 10.7 deg at 0.50), hull-touch flag in cruise, touchdown sink rate and speed, liftoff time and distance.
- Gust cases: attitude and height excursions (peak change from the pre-gust value) and time to recover to within 20% of the peak.
- Bandwidth: from stages 2 and 4, servo and loop bandwidth vs short-period and Dutch-roll (copy into the summary, no re-computation).
Save PNGs: mission overview for the baseline (speed, wing height, bank, heading, throttles, battery current and voltage, servo deflections), a bar chart of peak current per case, a bar chart of attitude/height excursion per gust case, and a wind-rose style plot of steady-wind results. Cases that do not converge must be listed, not dropped."""

P[6] = """STAGE 6 of 6: summary and sizing verdict (outputs in outputs/s6_summary/; no new physics; read the CSVs in outputs/s1_electrical to outputs/s5_mission).

1. Build summary_cases.csv with one row per stage 5 case and columns: case, wind_from_deg, wind_mps, gust_type, gust_mps, peak_rotor_A, peak_edf_A, peak_battery_A, peak_C, min_bus_V, peak_power_W, flight_time_min, hump_margin_all, hump_margin_contra_only, cruise_thrust_margin, aileron/flap/elevator/rudder percent at position limit, same for rate limit, peak_bank_deg, peak_pitch_deg, min_and_max_wing_h_over_MAC, min_airspeed_over_stall, float_strike_flag, stall_flag, converged.
2. Build summary_design.csv with the design checks and their limits, value, margin and PASS/FAIL. Limits: static T/W at least 0.70 [STUDY]; hump margin at least 2.0 (all motors) and 1.1 (contra only) [STUDY]; cruise thrust margin at least 2.0 [STUDY]; endurance at least 12 min [STUDY]; peak battery current at most 0.8 x 100 x 1.3 A [STUDY]; each contra rotor at most 11 A (Himax 15 s rating); each ESC channel at most 0.8 x 35 A [ASSUMED derating]; servo torque safety factor at least 3.0 [STUDY]; servo position-limit time at most 5% and rate-limit time at most 10% in gust cases [ASSUMED]; servo bandwidth at least 3 x loop crossover [ASSUMED]; loop crossover above short-period and Dutch-roll frequency by at least 2x [ASSUMED]; no float strike and no stall flags in B-E cases.
3. Write sizing_verdict.md (one page), with a plain-language verdict for each of: contra motor and props (undersized / OK / oversized, with the current and thrust margin numbers), EDFs, ESC, battery (also compare 3S 1000 mAh vs 3S 1300 mAh, using stage 1's swap parameters), the four servos (which channel is the weakest and what upgrade or linkage change would fix it, e.g. larger horn ratio, stiffer elevator spine, a faster servo), control bandwidth, and the worst gust/wind case with its numbers. Rank the top five risks and the top five changes to the airframe, propulsion or controls, each with the number that motivates it.
4. Plots: a heat map of peak current and of height excursion vs case; Bode overlay of the four servos against the short-period and Dutch-roll frequencies; a one-page dashboard PNG.
5. List every [ASSUMED] parameter used across all stages ranked by how much the verdict depends on it (re-run one-at-a-time +/-30% on the ten most influential and tabulate the change in peak current, hump margin, and height excursion)."""

import textwrap
out=["# Dyad agent prompts: Snoopy electrical, actuator, multibody flight simulation (2026-12-05)\n",
"Paste these one at a time into the Dyad AI agent chat (Dyad Studio 3.5.1, project `$HOME/snoopy/SnoopySystems`). Wait for each stage to finish and check its `outputs/<stage>/summary.md` before sending the next. Stage 3 assumes the tail-geometry fix prompt was already run, but restates the geometry anyway.\n"]
for i in range(1,7):
    out.append(f"\n## Prompt {i}\n\n```\n{COMMON}\n\n{P[i]}\n```\n")
open('<repo>/analysis/dyad_prompts_multibody_2026-12-05.md','w').write("\n".join(out))
for i in range(1,7): print(i, len((COMMON+P[i]).split()))

app = """
## Key data and sources (all pulled from the project; tags as in the prompts)

| Item | Value | Source |
|---|---|---|
| Wing | b 1.0395 m, S 0.24896 m2, MAC 0.24305 m, root/tip chord 0.290/0.189 m, LE sweep 15 deg, a_w 4.02 /rad | `cad/snoopy_1to40_printed/reports/snoopy_1to40_printed_semi_stability.json`, `src/geom40.py` |
| Tail | b 0.74898 m, S 0.09846 m2, chords 0.20606/0.05686 m, sweep 45 deg, incidence -4 deg, a_t 3.47 /rad, arm 0.6925 m, z 0.185 m above CG | same + Dyad review numbers from the parent |
| Fin | S 0.03230 m2, h 0.1485 m, V_V 0.055 | stability json, `geom40.py` |
| Flap / aileron | chord 0.03795 m; flap y 0.1485-0.27375 m; aileron y 0.27375-0.51975 m | `geom40.py` |
| Mass | v4 1.5343 kg, CG 0.6365 m (47.6% MAC); design LW 1.369 kg (CG 50% MAC) | `reports/hull_fix_2026-12-05.md`, `reports/snoopy_1to40_semi_printed_perf.json` |
| Inertia | v4 Ixx 0.0520, Iyy 0.1620, Izz 0.1876, Ixz +0.0259 kg*m2; design Ixx 0.0513, Iyy 0.1456, Izz 0.1715, Ixz +0.0257 | computed here: mass-table point masses + STL mesh own inertia (`analysis/dyad_prompts_work/inertia.py`); the v4 case scales the official hull-part masses by 461.6/292.4 and adds 2.3 g of pins |
| Contra | Himax CR2805-1430: Kv 1430, Rm 0.245 ohm, I0 0.6 A, 11 A / 15 s, 27 g per motor, APC 6x4E / 6x4EP, 73 g assembly | `analysis/scale-study/src/catalog.py` (Himax manual), APC PER3 table `analysis/scale-study/data/PER3_6x4E.dat` |
| EDF | 2 x AEO RC Power-X 30 mm 11-blade: 85 g/8.1 A @7.4 V, 103 g/9.7 A @8.4 V, 197 g/15.2 A @11.1 V, 211 g/17.6 A @12.6 V, 25.8 g | turbines-rc listing (fetched today) |
| Battery | CNHL Black 3S 1300 mAh 100C (118 g est.), alt MiniStar 3S 1000 mAh 98 g | `src/mass40.py`, catalog |
| ESC / avionics | 4-in-1 BLHeli_S 35 A class 9 g; wing FC 22 g; 5 V 5 A UBEC 10 g; ELRS RX; GPS | mass CSV (`reports/snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv`) |
| Servos | 4 x EMAX ES08MA II: 1.6 kgf*cm @4.8 V, 2.0 @6 V, 0.12/0.10 s per 60 deg, 12.9 g | scaleflying / funduino datasheet (fetched today) |
| Linkage hardware | aileron rod steel 2 mm x 506 mm; flap tube carbon 4/3 x 260 mm; elevator spine 2 mm x 374 mm per side; rudder rod 3 mm x 140 mm; horn arm 13 mm | mass CSV and `src/build40.py` |
| Thrust geometry | contra axis z 311.25 mm, prop plane x ~924 mm; EDF fan x 140-182 mm, outlet exit (232, +/-56, 63) mm, i.e. 36 deg outward and 11 deg down | `src/geom40.py`, `src/build40.py::edf_ducts` |
| Floats / roll clearance | y +/-0.526 m, bank to touch 1.6/5.6/10.7 deg at h = 0.15/0.30/0.50 MAC | stability json |
| Design rules | T/W >= 0.70, hump >= 2.0 (1.1 contra-only), cruise margin >= 2.0, endurance >= 12 min, peak current <= 80% C, servo SF >= 3 | `analysis/scale-study/src/study.py` (REQ) |
| Reference results to compare | contra full static 6.36 N, 12.4 A, 136 W at 10.7 V; EDF 1.8 N, 14 A each; all-on ~10 N, ~41 A; shared aileron servo SF 1.41 | independent Python model (`physics.py`), `snoopy_1to40_semi_printed_perf.json` |

## Data gaps for the owner to confirm

1. **EDF model.** The listing title says 8000 Kv but its description says 10600 Kv; the combo is a 2S motor, and the 3S numbers (197 g / 15.2 A) are the vendor's, not a bench test. Sizing is only as good as that row. Confirm what you actually ordered or weigh/bench one.
2. **EDF outlet direction.** The CAD channel goes from the fan to an exit 36 deg outward and 11 deg down (the CAD comment says "12 deg down"), so each jet gives only ~0.79 of its thrust forward. The earlier study assumed outlets aft or 30 deg down with no outward cant. Confirm the outlet design, since this changes hump margin by ~20% and EDF channel losses are unknown (0.85 assumed).
3. **Hump speed and drag.** The existing Dyad model uses 4.0 m/s, 18% of weight (assumed); the earlier study used 2.6 m/s, 20%. Neither is measured. A tow-test or the first water run would settle it.
4. **Mass.** The v4 1534.4 g is the LW-PLA (0.62 g/cm3) mass with the new 1.0-1.2 mm hull skin, not a Hyper-PLA build: the Hyper fit hull alone is 923 g, about 460 g heavier. Which build should the simulation use for the fit prints? Also the CAD v4 CG is 636.5 mm; my own roll-up of the mass table with scaled hull masses gives 633.7 mm.
5. **Battery pack.** Internal resistance (0.025 ohm), real mass (118 g est.) and C rating of the pack are assumed; the pack is not bought yet. ESC 35 A rating per channel is a class guess; no ESC datasheet in the project.
6. **Servo details.** Stall current, arm length (0.012 m), travel limits, bellcrank differential (1.66 from 1:60), and linkage slop are assumed. Elevator spine (2 mm carbon, k ~0.019 N*m/rad) is soft: expect noticeable wind-up. Confirm on the real print.
7. **Tail incidence.** CAD says -4 deg relative to the wing flat bottom; the existing Dyad model used 0 and a 5 deg wing incidence relative to the hull. Confirm the datum before trusting trim.
8. **Slipstream.** The contra prop is 0.16 m ahead of the tail root, so it blows over the fin and tailplane; not modelled (it would raise tail authority at low speed).
9. **Cruise speed.** 10 m/s is only ~1.05 x stall at 1.534 kg (stall in ground effect ~9.5 m/s), so expect stall flags with 3 m/s tailwind or gusts; stage 5 also runs 11.4 m/s.
10. **Sensors and rates.** Radar altimeter noise, FC loop rate (250 Hz), latency and gyro noise are assumptions; the actual flight controller firmware (ArduPilot/INAV) is not decided.
11. **6x4EP rear prop.** Only the 6x4E APC table was available; the rear (pusher-direction) prop uses the same coefficients.
12. **Float and hull waterplane areas** for the 4-point water contact are rough (rectangles); no CAD hydrostatics at the new mass.
"""
open('<repo>/analysis/dyad_prompts_multibody_2026-12-05.md','a').write(app)
