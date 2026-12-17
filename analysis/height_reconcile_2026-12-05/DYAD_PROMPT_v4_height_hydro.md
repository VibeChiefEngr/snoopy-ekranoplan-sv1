Paste this into the Dyad agent as one message.

```
Update SnoopyLongitudinal (v3 -> v4). A mirror-image vortex-lattice study (two independent codes) showed the tail-downwash term is about right but the wing ground-effect LIFT gradient is ~2.5x too weak, which is what makes the height mode unstable in v3. Change only the items below, keep the datum (h = wing flat-bottom plane height at the CG station, CG 0.087 m above it, tail AC 0.185 m above the CG, l_t_ac = 0.6925 m), and keep all other parameters.

A) Wing lift in ground effect (replace the Wieselsberger AR_eff lift slope)
   hc_w = max(h_w, h_min)/c  (unchanged definition, h_w = wing AC height)
   CLa_free = a0/(1 + a0/(pi*AR))                       (= 3.99 /rad, out of ground effect)
   K_ge = 1 + 0.1669/(max(hc_w, 0.17) + 0.38)^2.2        (lattice lift ratio at fixed alpha: 1.53 at hc_w=0.215, 1.44 at 0.265, 1.32 at 0.365, 1.19 at 0.565, 1.04 at 1.57)
   CL_w_lin = CLa_free * K_ge * (alpha + i_w - alpha0)
   Keep sigma_ge and AR_eff ONLY in the induced drag: CD_w = CD0 + CL_w^2/(pi*e_w*AR_eff).
   The fit is valid for hc_w >= 0.17 (wing AC height >= ~41 mm); mark results below that "outside model range".

B) Wing aerodynamic centre (replace the assumed +0.083c aft shift; the lattice shows < +-0.02c)
   x_ac = x_ac0 + 0.006 - 0.027*(1 - exp(-hc_w/0.45))
   Delete dx_ac_ge and hc_ac.

C) Tail downwash and slope
   eps = CL_w * 0.095*(hc_w/(hc_w + 0.4))^1.55 * G/G_cad
   G = s^2/(s^2 + (h_t - h_wk)^2) - s^2/(s^2 + (h_t + h_wk)^2),  s = pi*b/8
   G_cad = the same G evaluated at the same state but with z_t = 0.185 and l_t_ac = 0.6925 (so G/G_cad = 1 for the CAD tail and only matters in tail-geometry sweeps).
   The ground image is KEPT (the lattice confirms it: eps/CL falls to 15% of free air at hc=0.2, 43% at 0.5; d(eps/CL)/d(h/c) = 0.076 lattice vs 0.096 v3, within 25%).
   Tail lift slope: CLa_t = 3.77 /rad (45 deg swept tail, lattice), instead of the finite-wing formula 4.65. alpha_t = alpha + i_t + tau_e*delta_e - eps + q*l_t/V as before.

D) Hydrostatics (replace the two lumped contact points). Source: CAD meshes H1-H5 + floats + wings, sealed outer envelope, fresh water.
   Three contact patches. Each patch is two points, one ahead of and one behind the patch centre by r, and each point carries half the patch buoyancy: F_pt = 0.5*rho_w*g*V_patch(depth at that point), with the existing Hunt-Crossley damping factor (zeta_w) and the existing immersion kinematics d = z_below_CG*cos(theta) - h_cg - x*sin(theta) (x positive ahead of the CG).
   - Hull (V-bottom): centre 0.030 m ahead of CG, r = 0.161 m, keel z_k = 0.103 m below CG,
     V_hull(d) = 0.3704*d^2 + 12.13*d^3  [m3], d = depth below keel [m] (valid 0..0.035 m).
   - Two tip floats (together): centre 0.014 m ahead of CG, r = 0.0785 m, float bottom 0.109 m below CG,
     V_float(d) = 0.04446*d^2 + 0.005103*d  [m3], d = depth below float bottom.
   - Wing flat bottom: centre 0.007 m ahead of CG, r = 0.0628 m, wing plane 0.087 m below CG,
     d_w = depth of the wing plane below the water [m]:  V_wing = 0.1677*d_w - 2.75e-5 for d_w >= 0.002;  V_wing = 3.12e-4*(d_w/0.002)^2 for 0 <= d_w < 0.002;  0 for d_w < 0.
     (wing planform waterplane 0.168 m2; this patch is a flat plate on the water and carries 67% of the weight at rest.)
   Replace d_static with the new rest draft of the keel (0.0224 m) in the damping scaling. The old A_fb, A_ab, x_fb, x_ab and the 0.084 m2 waterplane are wrong (they gave 2 mm wing immersion, pitch stiffness ~3x too high).
   Check values at m = 1.534 kg, fresh water, CG x = 636.4 mm: at rest the waterline is 6.3 mm ABOVE the wing flat bottom (wing bottom immersed 6.3 mm; keel 22.4 mm below the water, floats 28.1 mm), trim 0.18 deg bow-up, displacement share hull 22% / floats 12% / wing 67%, total waterplane 0.212 m2, heave stiffness 2075 N/m, pitch stiffness 16.6 N.m/rad. At 1.369 kg the wing is immersed 5.5 mm. Start-afloat initial conditions: h = -0.0063 m (h_cg = 0.0807 m), theta = 0.003 rad. Because h < 0 at rest, keep the h_min clamp inside the ground-effect formulas and apply no aerodynamic lift or drag until h_w > 0.02 m (wing is in the water, not flying).

E) Re-run and report
   1. eigen_check at CG 47.6%, 10 and 12 m/s, h = 0.05, 0.073, 0.12 m (hc = 0.2, 0.3, 0.5) in ground effect. Expected from the external lattice-based model (compare, do not force): x_h = 45 / 49 / 60 % MAC, x_NP = 74 / 76 / 78 % MAC (rotation about the CG at constant CG height), Irodov margin x_NP - x_h = +0.29 / +0.27 / +0.18, largest Re(lambda) = -0.04 / -0.11 / -0.13 /s at 10 m/s (the slow height-pitch pair is lightly damped, wn ~ 4-5 rad/s; no real positive root). Your own x_NP definition may differ from mine by ~15 points, but x_h should match within a few points.
   2. the CG x h/c sweep (40-55 % MAC, h/c 0.2-1.0) with Irodov margin, x_h, x_NP and max Re(lambda); flag hc_w < 0.17.
   3. level flight 10 s from trim at h = 0.05 m.
   4. takeoff from rest with the new patches, at RD_hump = 0.18 and 0.30; report hump speed, thrust margin at the hump, liftoff time/distance, and how much of the water load is carried by the wing patch vs hull + floats.
   5. height_mode_terms with the new wing term: if the root is still unstable, list the term breakdown and do NOT change the CAD geometry; report instead.
   Overwrite outputs/.
```
