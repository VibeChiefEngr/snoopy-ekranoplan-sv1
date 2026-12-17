# Orlyonok 1:30: ground-effect VLM summary (2026-12-02)
Model: 1:30 A-90 with span 1.05 m, S = 0.338 m², AR 3.26, MAC 327 mm, 15° sweep, tip-float endplates, T-tail (V_H ≈ 1.05). The method is a linear vortex-lattice with a ground-image plane, validated against AeroSandbox (within 0.2 % in free air) and Wieselsberger (within 2–5 % in ground effect).

- **Cruise height:** h_TE ≈ 0.15 MAC ≈ **50 mm** (40–65 mm). Floor about 20 mm. Below 33 mm the L/D gain in linear theory is small (+4–6 %), and the risk from waves and the height sensor is large.
- **L/D (complete model, C_x0 ≈ 0.037, CL 0.6–0.8):** about 9 in free air; **13–16** at h = 0.1–0.2 with floats. The wing alone (C_x0 0.012) reaches about 30.
- **Stability:** the wing alone is Irodov-unstable at every h (SSM ≈ −0.08 MAC), and no CG can fix it. **With the T-tail, SSM ≈ +0.30 MAC** (about 100 mm) over h = 0.04–0.3, and C_y^h < 0. The CG for trim is 0.44–0.47 MAC, between X_h ≈ 0.42 and X_θ ≈ 0.74, so the configuration is **stable**. The margin fades out of GE (h ≥ 1).
- **Floats/endplates:** μ at h = 0.1 is 3.3 without them, rising to 4.9–5.2 with a gap of 0.025–0.015 MAC (+7–9 % L/D).
- **Versus the book:**
  - eq. 9.30 μ matches at h = 0.1 (3.31 vs 3.32). The book theory is steeper (∝ 1/h) than the VLM (about h^−0.5).
  - Fig 9.5 and 9.4 trends agree in sign, but the VLM gap and height sensitivity is weaker (Fig 9.4 gives 35 → 15, the VLM gives 26.5 → 22.7). The VLM is linear and thin, with no channel or gap-jet nonlinearity.
  - Our notes' "40 vs 30" for Fig 9.5 are the dashed curves; the solid curves are 31 vs 23.
- Plots: `plots/2_LD_vs_h.png` (best), `1_mu_vs_h.png`, `3_aero_centres_vs_h.png`, `4_endplate_gap.png`, `5_geometry_3d.png`.
