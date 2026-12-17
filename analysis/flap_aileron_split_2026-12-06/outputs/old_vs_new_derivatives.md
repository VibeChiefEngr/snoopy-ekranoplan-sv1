| derivative | old (lumped) | new (geometry, h/c 0.35) | new/old | sign flip | source of new |
|---|---|---|---|---|---|
| CL_de | 0.62 | 0.7667 | 1.24 |  | VLM tail incl. downwash x ETA_D 0.8 [DER] |
| Cm_de | -1.76 | -2.2097 | 1.26 |  | VLM tail x ETA_D 0.8, about CG 630 mm [DER] |
| Cl_da | 0.2 | 0.1808 | 0.9 |  | VLM S274 aileron strip, GE h/c .35, x ETA_D 0.8 [DER] |
| Cn_da | -0.012 | -0.0198 | 1.65 |  | Etkin 2*K*CL*Cl_da, K=-0.075 (adverse) [DER/Etkin]; raw VLM +0.0064 (no profile drag) kept as --cn-da vlm |
| Cn_dr | 0.062 | 0.0462 | 0.75 |  | VLM fin x KFIN 1.45 x ETA_D 0.8, arm 0.39 m [DER; DATCOM endplate] |
| CY_dr | -0.08 | -0.1087 | 1.36 |  | VLM fin x KFIN x ETA_D [DER] |
| Cl_dr | 0.004 | -0.0206 | -5.14 | **YES** | VLM fin above CG (z-arm) [DER] |
| Cm_q | -20.0 | -22.3385 | 1.12 |  | VLM rate derivative x K_CAL 0.91 [DER; calibrated to OF CLa] |
| Cl_p | -0.45 | -0.4546 | 1.01 |  | VLM x K_CAL 0.91 [DER], GE h/c .35 |
| Cn_r | -0.12 | -0.0585 | 0.49 |  | VLM + fin KFIN [DER] |
| Cl_r | 0.1 | 0.139 | 1.39 |  | VLM [DER] |
| Cn_p | -0.03 | -0.119 | 3.97 |  | VLM [DER] |
| CY_b | -0.61 | -0.2681 | 0.44 |  | VLM fin+hull (Munk k2-k1 0.9, K_i 1.0) [DER; Etkin/DATCOM] |
| Cn_b | 0.124 | -0.0067 | -0.05 | **YES** | VLM + Munk hull + fin [DER] (range -0.05..+0.03 over K_i 0.5-1.5) |
| Cl_b | -0.05 | -0.0866 | 1.73 |  | VLM dihedral/GE [DER] |
| DA_MAX [deg] | 20 | 25 | 1.25 |  | [CAD/Dyad] +-25 deg surface (table line 42) |
| roll spring dCl/dphi @85 mm | -0.108 | -0.1 | 0.93 |  | VLM image-method banked ground plane [DER] |
| actuator | 40 ms first-order lag | ES08MA II rate/torque/ZOH/5 ms/deadband + linkage table |  |  | [DATASHEET]+[CAD]+[ASSUMED] |
| flaps | not modelled | CL_df/Cm_df/CD_df per split (VLM) |  |  | [DER] |
