# Adaptive cruise height + speed-height mixing: V&V traceability (SV1, public-safe)

Run 20261216-202512 (after) vs 20261216-190713 (before), suite flight_regression_burstcap_2026-12-14.

| requirement | verification | gate | SV1 |
|---|---|---|---|
| GEA-REQ-001 | T10 (height command never below the low-cruise height) | T10.sea_floor | False PASS |
| GEA-REQ-001 | T10 (+/-G_MIN longitudinal gust at low cruise (sensors): float clearance kept = M_CLR) | T10.lowgust_adm | 39.37 PASS |
| GEA-REQ-001 | T10 (changing sea state (calm/10/25 mm/calm, sensors): min float clearance (= T5.waves gate)) | T10.sea_gap | 35.30 PASS |
| GEA-REQ-002 | T10 (returns to low cruise once the sea calms) | T10.sea_reentry | False PASS |
| GEA-REQ-002 | T10 (test validity: low cruise active when the 25 mm waves arrive) | T10.sea_valid | False PASS |
| GEA-REQ-002 | T10 (test validity: low cruise active when each sensor fault is injected) | T10.fault_valid | False PASS |
| GEA-REQ-003 | T10 (25 mm waves arrive -> command back at nominal) | T10.sea_exit | 0.52 PASS |
| GEA-REQ-004 | T10 (changing sea state (calm/10/25 mm/calm, sensors): min float clearance (= T5.waves gate)) | T10.sea_gap | 35.30 PASS |
| GEA-REQ-005 | T10 (ToF dropout / ToF +40 mm bias / pitot dropout at low cruise -> fail-safe to nominal) | T10.fault_exit | 0.50 PASS |
| GEA-REQ-005 | T10 (sensor faults at low cruise: min float clearance (= T7.glint_gap / T7.tofloss_gap)) | T10.fault_gap | 26.68 PASS |
| GEA-REQ-005 | T10 (no re-entry to low cruise within the fault lock-out) | T10.fault_lockout | False PASS |
| GEA-REQ-006 | T10 (+/-G_MIN longitudinal gust at low cruise (sensors): float clearance kept = M_CLR) | T10.lowgust_adm | 39.37 PASS |
| GEA-REQ-006 | T10 (unwarned +/-1.5 m/s design gust at low cruise (sensors): no float strike (= T3.clear)) | T10.lowgust_design | 14.97 PASS |
| GEA-REQ-007 | T10 (+/-10 % airspeed command step at 110 and 85 mm: max height excursion) | T10.speedstep | 15.83 PASS |
| GEA-REQ-007 | T10 (+/-10 % speed steps: min float clearance) | T10.speedstep_gap | 38.40 PASS |
| GEA-REQ-008 | T10 (closed-loop height damping from 10 mm steps at 85 and 110 mm (= T3.zeta)) | T10.zeta | 0.60 PASS |
| GEA-REQ-009 | T10 (calm water: adaptive vs fixed 110 mm propulsive energy per km (range gain >= 0)) | T10.range_calm | 3.94 PASS |
| GEA-REQ-010 | inspection | - | see note |
| GEA-REQ-010 | GEA_ATTR_hrmoff | - | see note |
| GEA-REQ-011 | T10 (25 mm waves arrive -> command back at nominal) | T10.sea_exit | 0.52 PASS |
| GEA-REQ-011 | T10 (ToF dropout / ToF +40 mm bias / pitot dropout at low cruise -> fail-safe to nominal) | T10.fault_exit | 0.50 PASS |
| GEA-REQ-012 | T10 (ToF dropout / ToF +40 mm bias / pitot dropout at low cruise -> fail-safe to nominal) | T10.fault_exit | 0.50 PASS |
| GEA-REQ-012 | T10 (sensor faults at low cruise: min float clearance (= T7.glint_gap / T7.tofloss_gap)) | T10.fault_gap | 26.68 PASS |
| GEA-REQ-013 | T10 (25 mm waves arrive -> command back at nominal) | T10.sea_exit | 0.52 PASS |
| GEA-REQ-013 | T10 (returns to low cruise once the sea calms) | T10.sea_reentry | False PASS |
| GEA-REQ-013 | T10 (INFO: calm 60 s run, fraction of time lowered) | T10.lowfrac_calm | 1.00 INFO |

## Key T10 metrics

| metric | SV1 |
|---|---|
| low-cruise fraction, changing-sea run | 0.62 |
| entry after cruise start (s) | 3.4 |
| exit latency at 25 mm waves (s) | 0.52 |
| re-entry after calm returns (s) | 9.2 |
| mean command calm / 25 mm / 8 mm (mm) | 85.1 / 109.9 / 96.2 |
| min clearance changing sea (mm) | 35.3 |
| fault exit ToF drop / ToF bias / pitot (s) | 0.50 / 0.10 / 0.20 |
| min clearance with faults (mm) | 26.7 |
| gust at low cruise G_MIN / 1.5 m/s design (mm clearance) | 39.4 / 15.0 |
| speed step +/-10 % at 110 mm / H_LOW, after (mm) | 15.8 / 13.7 |
| same, legacy mixing (mm) | 38.0 / 29.4 |
| controls-fixed trim shift per +1 % speed at 110 mm (mm) | 22.9 |
| closed-loop zeta H_LOW / 110 mm | 0.60 / 0.72 |
| propulsive energy calm adaptive / fixed (Wh/km) | 0.517 / 0.537 |
| range gain calm / rough (%) | 3.9 / 0.0 |
| open-loop max real part 85 / 110 mm (1/s, info) | -0.28 / -0.31 |

## Regression before / after (all gates)

| vehicle | before (20261216-190713) | after (20261216-202512) |
|---|---|---|
| SV1 | PASS {'PASS': 102, 'INFO': 12} | PASS {'PASS': 117, 'INFO': 17} |

No existing gate changed thresholds. Gates that moved > 5 % (all still PASS): T5.vgust SV1 65.1 -> 57.4 mm (the manager lowers the cruise after the gust; min clearance over the 7 s run).

