# Project Snoopy v6.4: BetterSPICE power-path sanity sim (2026-12-06)

Engine: BetterSPICE 1.1.0 (`bspice ngspice`, ngspice 47 inside), run on the compute node. Box only generated netlists and plotted PNGs.
All units SI/metric (V, A, ohm, H, F, s, mm). Netlists: `netlists/*.cir` (21 cases, regenerate with `src/gen_netlists.py`, each runs in ~3 s). Metrics for all cases: `results/summary_metrics.csv`. Plots: `plots/`. Raw 40 ms waveforms (275 MB) stay on the compute node in `~/opt/bspice/snoopy/results/*.csv.gz`.

## 1. Install (the compute node, the bot account, no admin)
- Downloaded `BetterSPICE-1.1.0-macOS-arm64.app.tar.gz` from the arwidcool/BetterSPICE 1.1.0 GitHub release, SHA-256 matched `SHA256SUMS.txt`, unpacked to `~/Applications/BetterSPICE.app` (user-local, no installer, quarantine flag cleared).
- CLI wrapper `~/bin/bspice` (sets `BSPICE_NGSPICE` so libngspice is found; a plain symlink does NOT find it). Add `export PATH=$HOME/bin:$PATH`.
- MCP server: `bspice mcp`, **MCP over stdio**, 43 tools (open_circuit, simulate, run_analysis, get_waveform, measure, import_file, verify_circuit ...). Connect a client by launching `$HOME/bin/bspice mcp` as a stdio server (Claude Code: `claude mcp add bspice -- $HOME/bin/bspice mcp`; any other MCP client: command `$HOME/bin/bspice`, args `["mcp"]`). With no GUI window it runs **headless on files** (results say `mode: headless`); with the app window open it edits that circuit (app listens on 127.0.0.1:47800 with a local key). Only the desktop app has the agent tools, but the CLI/MCP headless path needs no window.
- Verified: (a) `bspice ngspice` on an RC netlist; (b) MCP initialize, tools/list, import_file, simulate tran on the same RC: V(out) final 4.966 V (analytic 5(1-e^-5) = 4.966 V). Test script: `~/opt/bspice/mcptest.py` on the mini.
- Not installed: the 160k-part vendor library (903 MB zip, or Full .pkg). None of ARK / Pololu / EMAX / RadioMaster parts are in public SPICE libraries anyway, so all parts here are behavioural models. No admin needed for anything.

## 2. Model (all assumptions)
Circuit (see `netlists/A_full_12p6V.cir`, commented):
- **Pack:** ideal source at OCV (12.6 / 11.1 / 10.8 V) + 3 x R_cell (default **15 mOhm/cell = 45 mOhm**, as instructed; CNHL publishes no IR; sensitivity 8, 25, 30 mOhm). Pack leads + XT60 + PAB pass-through + P2 lead: 4 mOhm, 0.3 uH total (0.2 uH pack to PAB, 0.1 uH PAB to ESC; wire table P1/P2 are 45/50 mm of 12 AWG, the pack's own leads assumed ~100 mm). 10 uF at PAB input. No LiPo polarisation RC (sag is instant).
- **ESC (ARK 4IN1):** 450 uF bulk (ARK spec) with **ESR 15 mOhm assumed**. Load is a pulsed current source: mean Iavg(t), duty D(t), **48 kHz, all four channels in phase (worst case)**, current while on = Iavg/D. Constant-current (not constant-power).
- **Throttle step:** 7 A to 57 A at t = 5 ms, 1 ms ramp (20 us ramp in cases G, M, N), duty 0.50 to 0.95. 57 A = wire-table burst (2 EDF at 15-18 A + 2 contra rotors at 11 A + ~3 A).
- **Cruise current (you asked me to verify the 25 A):** wire table P1/P2 "I_cruise 25 A" is not a cruise number. It is roughly the two rotors at their 11 A limit plus margin. The only Dyad figure on file is contra 6x4E at throttle ~0.60 = **3.6 A / 38 W**; 7x5 has not been reported (Dyad trim throttle 0.49-0.54). I used **7 A (assumed, about 2x the 6x4 figure)**; case H runs the 25 A figure (bus sits at 9.9 V at cruise on a nominal pack). Endurance at 80 % of 1.3 Ah: 25 A = 2.5 min, 7 A = 8.9 min, 3.6 A = 17 min, so the pack decision hinges on the real 7x5 cruise current.
- **Regulators:** averaged behavioural bucks (no switching): Vout = min(Vset, Vin - Vdo(Iout)), UVLO, line PSRR 1 % above 160 Hz (assumed, drives all 48 kHz ripple numbers), output impedance 25-30 mOhm + 0.15-0.2 uH.
  - ARK PAB 5.2 V: dropout set linearly so 10.0 V in at 6 A (spec: 10 V min at 6 A); light load dropout is **unknown**, 0.8 V + 0.667 V/A assumed. UVLO 4 V (case E: 10 V).
  - Pololu D24V50F5: 5.0 V, dropout 0.7 V + 0.16 V/A (0.7-1.5 V over 0-5 A, Pololu page), UVLO 5.7 V (assumed, Pololu gives VIN min 6 V), fed from the OUT-pad bus via P7 (20 AWG 110 mm, 7 mOhm, 0.1 uH), 22 uF in, 47 uF out (assumed).
  - ARK FPV 5.0 V rail: UVLO 5.5 V (ARK VBAT min), dropout 0.7 V + 0.5 V/A (assumed), VBAT through S1 (28 AWG 60 mm, 25 mOhm), 10 uF in, 47 uF out (assumed).
- **Loads:** FC rail 0.55 A (FC 0.5 + GPS 0.02 + LDO 0.03); RP1 0.09 A + 0.04 A at 500 Hz (assumed); RunCam 0.28 A on C2 (40 mOhm); servos 4 x 0.2 A working, stall 4 x 0.7 A (EMAX stall ASSUMED in COTS) at 14 ms with 1.5x inrush decaying over 10 ms.
- **RP1 backup:** RX pin sees the FC rail (S6, 30 mOhm) and PAB 5.2 V through D1 (SS14-type Schottky, Vf ~0.3 V) + B3 (10 mOhm). Case F removes D1.
- **Servo wiring:** BEC to tap B1 (22 AWG 420 mm: 45 mOhm, 0.4 uH), tap has the 470 uF (ESR 40 mOhm assumed), B2 to rudder + elevator (650 mm: 69 mOhm, 0.6 uH).
- **Not modelled:** 600 kHz BEC / FC switching ripple (analytic estimate with an assumed 2.2 uH inductor, 47 uF, 5 mOhm ESR: about 20 mV p-p), motor back-EMF / braking spikes, DShot / servo PWM signal coupling, thermal, regulator load-regulation beyond the stated Zout.
- **Thresholds I used (assumptions, not datasheet except where noted):** FC and RX warning 4.5 V (Pixhawk-class valid window; RP1 page only says "5 V"); ES08MA II 4.8-6 V (COTS table); ARK FPV VBAT >= 5.5 V (ARK doc); PAB 10 V @ 6 A (ARK doc); BEC VIN 6-38 V (Pololu).

## 3. Results (Vbus = ESC / bus voltage, burst = 57 A)
| Case | Vbus cruise / burst / trough (V) | FC 5 V min (V) | RX pin min (V) | Servo tap / far min (V) |
|---|---|---|---|---|
| A full 12.6 V, 15 mOhm/cell | 12.26 / 9.81 / 9.55 | 4.963 | 4.960 | 4.69 / 4.55 |
| B nominal 11.1 V | 10.76 / 8.31 / 8.05 | 4.963 | 4.960 | 4.69 / 4.55 |
| C late 10.8 V (3.6 V/cell) | 10.46 / 8.01 / 7.75 | 4.963 | 4.960 | 4.69 / 4.55 |
| D late 10.8 V, 8 mOhm/cell | 10.61 / 9.20 / 8.95 | 4.969 | 4.965 | 4.69 / 4.55 |
| T late 10.8 V, 25 mOhm/cell | 10.25 / 6.29 / 6.03 | 4.954 | 4.951 | 4.60 / 4.46 |
| U late 10.8 V, 30 mOhm/cell | 10.15 / 5.72 / 5.50 | **collapses** (UVLO) | **collapses** | **collapses** |
| H cruise at 25 A (11.1 V) | 9.90 / 8.31 / 8.05 | 4.967 | 4.963 | 4.69 / 4.55 |

Findings:
1. **FC / RX rails are not the problem.** Throttle step moves FC and RX 5 V rails by only ~18 mV (a 20 us ramp: 25 mV) and the 48 kHz ESC ripple shows up as 6-9 mV p-p there (assumes PSRR 1 %). Brownout margin to 4.5 V is ~0.45 V, and the regulators have ~1.5 V of input headroom at the worst trough (FC and BEC need ~6.2 V in vs 7.75 V trough at 15 mOhm/cell, late pack).
2. **The bus does the sagging.** 57 A x (45 + 4 mOhm) = 2.8 V, so a 3S pack drops to ~8.0-8.3 V at burst. ESC-bus ripple at full throttle is ~0.9 V p-p (ESR-limited: 60 A x 15 mOhm; worst-case in-phase channels), so troughs are 0.25 V below the mean.
3. **PAB is out of spec at burst on every pack state** (bus below 10 V in A through U; spec 10 V min at 6 A out). Case E (PAB shuts off whenever Vbus < 10 V): camera loses power during burst, FC, RX and servos are unaffected since FC 5 V and the BEC are separate. It is a non-flight-critical loss, but the 5.2 V rail is not trustworthy on 3S. Bench item already open in README: measure the PAB dropout at the real 0.4 A load.
4. **Brownout cliff is pack IR, not the passive network.** FC + BEC drop out when the burst bus falls below ~6.2 V: **R_cell about 25.6 mOhm at 10.8 V OCV, 27 mOhm at 11.1 V, 33 mOhm at 12.6 V** (fig 3). T (25 mOhm) already has only 0.1 V margin; U (30 mOhm) loses FC and servos at once. Mitigation: cap the burst (EDFs on a throttle limit when pack V < 3.6 V/cell, already in BATT_LOW_VOLT logic) and weigh/measure the real pack IR (a 130C-rated 1300 mAh LiPo is usually well under 15 mOhm/cell new, but it ages).
5. **Servo rail sags below the ES08MA II 4.8 V minimum during a 4-servo stall:** tap 4.69 V, far end 4.55 V (steady-stall ~4.79 / 4.70 V after the inrush). Drop budget: BEC set-point 5.0 V (4 % tolerance: 4.8-5.2 V), BEC Zout 30 mOhm, B1 45 mOhm, B2 69 mOhm. The 470 uF barely matters: no cap 4.63 V, 220 uF 4.687, 470 uF 4.690, 1000 uF 4.695 V (it only clips the first ~0.3 ms). Fixes (fig 2): 20 AWG on B1/B2 (+~4 g) gives 4.76 / 4.67 V; raising the BEC to 5.5 V (adjustable or 6 V-family Pololu part; check the servo's 6 V limit and the BEC's 4 % tolerance) gives 5.26 / 5.17 V. Note a 5.5 V BEC needs ~6.7 V in at 3 A, so the pack-IR cliff moves to about 22 mOhm/cell (late pack).
6. **D1 is needed.** Without D1 (case F, PAB 5.2 V straight to RP1) the PAB sits 0.2 V above the FC regulator and pushes ~1.5 A **into the FC 5 V rail** beyond its own load (ideal sink in my model; a real non-synchronous FC buck would instead see its rail pulled up to ~5.1 V). With D1, the backup path stays off (RX 4.978 V vs diode-OR anode 5.18 - Vf) and only conducts if the FC rail falls below about 4.9 V.
7. **25 A "cruise" in the wire table is not verified and looks too high** by a factor 3-7 against Dyad's 3.6 A (6x4). Replace it by the Dyad 7x5 trim current once available.

## 4. Recommended capacitor values (all optional except the servo item)
| Where | Recommendation | Evidence |
|---|---|---|
| ESC battery pads (within ~30 mm) | +330 uF 25 V low-ESR polymer/electrolytic (ESR <= 10 mOhm, ripple rating >= 6 A rms), or 2 x 150 uF | bus ripple 894 mV to 377 mV p-p, trough +0.2 V (case L). ARK's 450 uF is enough for short leads; this is cheap insurance, ~4 g |
| FC 5 V rail / RX | >= 100 uF low-ESR (polymer/tantalum, 10 V) + 10 uF ceramic at the FC GPS/RC connector or RX | 48 kHz ripple 11.7, 7.7, 5.4 mV p-p for 10, 47, 100 uF (fig 4). Not needed for margin |
| PAB 5.2 V rail (camera) | 47-100 uF, same | no failure here |
| Servo bay | **keep 470 uF** (good for the first ms and servo PWM edges); do not buy more uF. Fix the sag with 20 AWG on B1/B2 and/or a 5.5 V set-point; optional 100 uF at the rudder/elevator end (no measurable effect on the stall min) | fig 2, cases I, J, K, O, R, S |

## 5. Plots
- `plots/fig1_fc_rx_rail_throttle_step.png`: bus, FC/RX/PAB rails and 48 kHz ripple zoom through the throttle step and servo stall.
- `plots/fig2_servo_rail_stall.png`: servo tap and far end during stall, cap and wire/BEC variants vs the 4.8 V line.
- `plots/fig3_brownout_margin_vs_IR.png`: bus at burst vs pack IR for 3 pack states, against PAB / BEC / FC limits.
- `plots/fig4_cap_sweeps.png`: ripple vs added bus cap and vs FC rail cap.

## 6. Caveats
Behavioural averaged regulators; the dropout of the PAB at light load, ESC ESR, real stall current and the real 7x5 cruise current are all assumptions and drive the conclusions. Bench tests already listed in `../v6.4_2026-12-05/README.md` (BEC stalled-servo test, PAB 10.0-10.5 V in test) should be run to replace these assumptions. Nothing was ordered or changed in the CAD.
