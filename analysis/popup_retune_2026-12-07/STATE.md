# Large-signal banked pop-up retune (2026-12-07, started 03:19 ET)
Steps: [ ] plant port (src/plant.py, from x_overnight mc/popup_mc.py, lua-faithful: no target slew, hdot = inertial)
[ ] validate plant ranking: it7 vs dyad vs julia nominal turn mode
[ ] sweep on the compute node (src/opt.py) -> out/opt_*.json
[ ] top-3 MC check -> out/top3.json
[ ] SITL on the compute node (tsc1_lazy, tsc5_pop45, tsc2_g5) for top 2-3 + it7
[ ] figures, commit, Dyad v6.4b prompt

## 03:40 ET findings
- plant.py: port done; G dict via GC=; hold/step modes; vbias (airspeed-estimate bias) = -0.6 m/s calibrates plant to SITL
  (SITL ACCEL exits at true V 14.7 when estimate hits 13.7; TURN true V 14.2). With vbias -0.6 nominal: it7 turn survives (peak 946, gap 15 mm),
  dyad + julia strike in TURN -> same ranking as SITL tsc5.
- ROOT CAUSE: Lua clamps q_cmd to +/-20 deg/s but a coordinated 45 deg turn at 14 m/s needs body q = g tan(phi)/V sin(phi) ~ 29.5 deg/s.
  In TURN q_cmd sits on the clamp, the attitude/height loop has no authority; the rate-loop integrator (PTCH_RATE_I) winds nose-down against
  the unreachable demand -> Dyad (I 1.6) / Julia (I 1.95) dive; it7 (I 0.10) survives. Lua fix candidate: clamp only feedback, add q_ff after.
- (first sweep attempt, failed: macOS spawn pickling) on the compute node ~/snoopy/popup_retune (out/gains then out/qfix), logs out_*.log
- NOTE: earlier times in this file are off; box clock is ET. Sweep (re)started 03:26 ET on the compute node (fork pool). ~35 s per 56-candidate batch.
- 03:27 ET SITL it7 reference (tsc1_lazy:75, tsc5_pop45:40, tsc2_g5:90) started on the compute node via src/fly_sitl.sh -> sitl/it7/
- stages.py: new SNOOPY_SITL_GAINS=file:/abs/sets.txt source
- ~03:36 ET gains sweep done (best s2r7_42 cost 109 vs it7 3173). Candidates A=s2r7_42 B=s2r7_41 C=s2r7_6 in out/cands_gains.json; validate.py (100 turn/40 hop/30 hold fresh seeds) chained after qfix sweep on the compute node -> val_gains.json
- 03:38 ET fly_all.sh queued A,B,C SITL after it7 (sitl/progress.txt)
- CORRECTION 03:41 ET (box clock): the first it7 SITL launch (03:27) died silently. SITL A started 03:38 on the compute node (fly_all.sh: A,B,C), then src/fly_it7_after.sh flies it7. ~5 min per set expected.
- ~03:47 ET validation done (out/val_gains.json): pop-up touch frac it7 .42, A .07, B .09, C .10, dyad .99, julia 1.0; it7+qfix .35 -> Lua q-clamp fix not decisive; qfix sweep best 102.6 vs 109 (marginal). SITL A done 03:43: tsc5 turn gap 253, reentry 61 mm, tsc1 84.2+-4.6
- 03:59 ET SITL all done; carry A; REPORT.md written; inputs gains_popup_A/C files
- 06:46 ET started task: full medium+heavy rerun w/ set A on the compute node. Added gust_sweep stage (SITL 1-cos gusts, chop), hold scenario + SNOOPY_GUST in snoopy_physics_geom.py, SNOOPY_HEAVY_HOSTS pin. Before-gates in before_gates/.
- 06:49 ET launched: run.py heavy --force --no-commit (run id 20261207_setA_full, hosts pinned the compute node), log /tmp/full_heavy.log
- 06:56 ET medium tier done (ran). first heavy pass reused stale sitl/gust outputs -> forgot those 2 stages, relaunched heavy (log /tmp/full_heavy2.log); expect ~35 min SITL
- 07:01 ET medium gate FAILs on pre-existing dutch_zeta (0.059, was 0.071) so doit blocked heavy; relaunched with --override (recorded in report; no gate loosened). log /tmp/full_heavy3.log
- 07:15 ET the compute node busy: a Blender render (anim_scene3.py v2a_popA, frames 241-368, started 07:03 by another worker) is running; my sitl_turns waits for it (SNOOPY_QUEUE_WAIT_S=3600). Not preempting.
- 07:23 ET NOTE: stale SNOOPY_SITL_RUNS=tsc1_lazy:75,tsc2_g5:60 in my shell truncated sitl_turns (only tsc1/2 at 75/60 s); unset it. gust_sweep (full 16 cases) running now; sitl_turns to be forgotten + rerun full afterwards.
