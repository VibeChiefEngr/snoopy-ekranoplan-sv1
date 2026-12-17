# Smoothing filters for the adaptive cruise height (SV1, public-safe)

Added 2026-12-16 on request ("Can you introduce some smoothing filters?"). Same code in the Julia reference (src/gea_core.jl, src/ism/ism_rm_estimator.jl, src/facs/facs_height_ref_mgr.jl) and the ArduPilot Lua port (snoopy_gea.lua). Every constant is in config/control_tuned.toml with its derivation; nothing is hard-coded.

## (a) Height-reference shaping: acceleration-limited S-curve
- Acts on the low-cruise offset dh (the manager's decrement from the nominal height), before the height loop. A braking curve v_des = sign(e) min(v_max, sqrt(2 a |e|)) is clamped so it never overshoots.
- HRM_ACC_DN = 0.02 m/s^2: reaches HRM_RATE_DN (0.02 m/s) in 1 s. A 25 mm entry takes 2.25 s (the old ramp took 1.25 s). Peak entry command acceleration 0.144 -> 0.080 m/s^2 (SV1).
- HRM_ACC_UP = 1.0 m/s^2: a normal climb-back of 25 mm takes 0.32 s.
- Urgent climbs bypass the S-curve and keep the legacy rate-limited ramp: waves (reason 6), gusts (7), floor (8), power cut, and a rising floor. Faults still set dh = 0 at once.
- Phase margin: none lost. Reference shaping sits outside the feedback loop, ahead of the KR = 3 1/s reference model.

## (b) ToF spray / outlier filter
- A median of the last 3 accepted ToF innovations (est_tof_med_n = 3) is taken, not a median of the raw range. The innovation is referenced to its own inertial prediction, so a climb or a wave ramp adds no lag. Only single-sample spray or glint is removed.
- The innovation gate, reject counter and re-seed still act on the raw innovation. A sample the median moves by more than est_tof_spike_m = 20 mm counts as "suspect" in the reject rate.
  - 20 mm = 5 sigma of the 4 mm ToF noise, and 2.7x the 7.4 mm per-sample change of a 25 mm, 6 m wave at 14 m/s.
  - This keeps a ToF bias step tripping the fail-safe as fast as before.
- Blend with baro/IMU: the existing complementary triple-pole observer (est_omega) is kept as the low-pass / IMU blend. Only its ToF input is pre-filtered.
- Phase: the median adds at most one 50 Hz sample (20 ms) on the ToF-weighted path below the observer bandwidth: 2.5 deg at the SV1 est_omega of 2.2 rad/s. The inertial path is unchanged.
- The T3.zeta / T10.zeta damping gates are unchanged (SV1 0.60 at 85 mm / 0.72 at 110 mm). gates.toml has no separate phase-margin gate; the damping gates are the stability check, and no gate was loosened.

## (c) Sea-state and gust estimate smoothing
- Wave crest: an unbiased (symmetric) variance EWMA (est_wave_tvar_s = 0.35 s, about one encounter period) feeds crest = KPK sqrt(max(var - sigma_n^2, 0)). An envelope follows, attack 0.05 s and decay 4 s. Gust RMS uses the same structure: 0.5 s variance, 0.05 s attack, 5 s decay.
- Fast attack keeps the exit timing (the 1.5 s exit gate). Slow decay, much longer than the 0.43 s encounter period, removes entry/exit chatter.
- The old asymmetric EWMA biased the squared innovation about 1.36x high. The symmetric variance removes that bias.
- The over-read fell only modestly (crest/true about 1.92x -> 1.78x). The rest is KPK = 2 (kept for random-sea safety) times the observer's sensitivity peak near the wave encounter frequency.
- Noise floors were re-calibrated on calm water (tools/gea_noisecal.jl, 8 seeds): est_wave_tof_sigma_m 6.6 -> 3.0 mm and est_gust_vfast_sigma_mps 0.148 -> 0.091 m/s.
- Calm crest estimate P95 is 6.0 mm, below the 15 mm entry limit. 3 x gust P95 is 0.29 m/s, below 0.6.

## Results (regression run GEA_FILT vs the pre-filter runs)
| metric | SV1 before | SV1 after |
|---|---|---|
| 25 mm wave-onset exit (s, gate <= 1.5) | 0.52 | 0.52 |
| fault exits ToF drop / bias / pitot (s) | 0.50 / 0.10 / 0.20 | 0.50 / 0.10 / 0.20 |
| low-cruise fraction, changing-sea run | 0.596 | 0.624 |
| re-entry after the sea calms (s) | 11.2 | 9.2 |
| min clearance changing sea / faults (mm) | 33.9 / 27.9 | 35.3 / 26.7 |
| crest estimate mean at 25 mm waves (mm) | 48.0 | 44.6 |
| peak entry command acceleration (m/s^2) | 0.144 | 0.080 |
| T7 glint deviation / estimate error (mm) | 10.3 / 14.2 | 7.8 / 10.6 |
| closed-loop zeta low / 110 mm | 0.60 / 0.72 | 0.60 / 0.72 |
| gate status | PASS | PASS (117 PASS, 17 INFO) |

Figure: figs/sv1_filters_before_after_seastate.png: reference and measured height through the calm / 25 mm / calm / 8 mm sea-state change, before and after.
