# Julia EDF-assist + planing takeoff check (hw 1.658 kg v6.1 with vision hardware, CG 44.7% MAC, i_t -2.5 deg)

Config key: spec = v4 Dyad as run (z_T 0.224, single thrust line, no planing, hard gate h_w>0.02, no slipstream, no drag moment). Rows add physics cumulatively.

| # | case | result |
|---|---|---|
| 1 | spec (Dyad v4 as run), SOC100 all motors, full throttle | nose-in=0.24s@1.6m/s liftoff(t/dist/V)=none theta[-15.0,0.4]deg humpV=1.6 T/D=6.79 |
| 2 | spec but z_T=0, gate on (Dyad variant A) | nose-in=no liftoff(t/dist/V)=none theta[0.0,2.2]deg humpV=4.3 T/D=2.37 |
| 3 | spec but z_T=0, aero always on (Dyad variant B) | nose-in=no liftoff(t/dist/V)=1.92s/11.4m/10.3m/s theta[0.0,10.3]deg humpV=3.8 T/D=2.86 |

**Cumulative physics, 6x4 tables, 1.658 kg, z_T 0.229 (CAD v6), all motors, SOC100, elevator 0**

| # | case | result |
|---|---|---|
| 4 | + wetted-fraction aero blend, drag moment, no planing | nose-in=0.24s@1.5m/s liftoff(t/dist/V)=none theta[-15.0,0.4]deg humpV=1.5 T/D=6.57 |
| 5 | + planing lift (hull Savitsky + wing flat plate) | nose-in=0.24s@1.5m/s liftoff(t/dist/V)=none theta[-15.0,0.4]deg humpV=1.5 T/D=6.57 |
| 6 | + contra slipstream on tail (elevator 0) | nose-in=no liftoff(t/dist/V)=4.39s/39.8m/15.8m/s theta[-3.4,11.0]deg humpV=4.3 T/D=1.97 |
| 7 | + per-motor EDF thrust lines (CAD jets 0.79 fwd/0.19 up) | nose-in=no liftoff(t/dist/V)=3.48s/23.6m/12.2m/s theta[-1.5,7.6]deg humpV=4.3 T/D=2.15 |
| 8 | full model, elevator 0 deg, 6x4 | nose-in=no liftoff(t/dist/V)=3.48s/23.6m/12.2m/s theta[-1.5,7.6]deg humpV=4.3 T/D=2.15 |
| 9 | full model, elevator -15 deg, 6x4 | nose-in=no liftoff(t/dist/V)=2.54s/14.7m/10.3m/s theta[0.0,14.8]deg humpV=4.2 T/D=2.38 |
| 10 | full model, elevator -25 deg, 6x4 | nose-in=no liftoff(t/dist/V)=2.37s/13.1m/9.6m/s theta[0.0,20.7]deg humpV=3.7 T/D=2.68 |

**7x5 (contra x1.23 = 11 A/rotor cap estimate), full model**

| # | case | result |
|---|---|---|
| 11 | 7x5 SOC=s100 elevator 0 | nose-in=no liftoff(t/dist/V)=3.06s/23.1m/13.3m/s theta[-1.7,8.5]deg humpV=4.3 T/D=2.40 |
| 12 | 7x5 SOC=s30 elevator 0 | nose-in=no liftoff(t/dist/V)=3.71s/25.3m/12.2m/s theta[-1.6,7.6]deg humpV=4.3 T/D=2.05 |
| 13 | 7x5 SOC=s100 elevator -25 | nose-in=no liftoff(t/dist/V)=1.99s/11.6m/10.1m/s theta[0.0,20.6]deg humpV=3.8 T/D=2.99 |
| 14 | 7x5 SOC=s30 elevator -25 | nose-in=no liftoff(t/dist/V)=2.45s/13.4m/9.6m/s theta[0.0,20.1]deg humpV=3.7 T/D=2.56 |

**EDF-assist requirement sweep (eta_jet = extra lift / EDF thrust), full model, elevator -25, 6x4 and 7x5, SOC30 = worst**

| # | case | result |
|---|---|---|
| 15 | scale 1.0 eta_jet=0.0 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=3.03s/15.9m/9.4m/s theta[0.0,19.7]deg humpV=3.6 T/D=2.31 |
| 16 | scale 1.0 eta_jet=0.0 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=3.05s/16.0m/9.3m/s theta[0.0,19.7]deg humpV=3.6 T/D=2.24 |
| 17 | scale 1.0 eta_jet=0.25 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.97s/15.8m/9.4m/s theta[0.0,19.9]deg humpV=3.6 T/D=2.44 |
| 18 | scale 1.0 eta_jet=0.25 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=3.00s/15.9m/9.4m/s theta[0.0,20.0]deg humpV=3.6 T/D=2.39 |
| 19 | scale 1.0 eta_jet=0.5 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.94s/15.8m/9.5m/s theta[0.0,20.1]deg humpV=3.6 T/D=2.57 |
| 20 | scale 1.0 eta_jet=0.5 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.88s/15.2m/9.3m/s theta[0.0,19.3]deg humpV=3.6 T/D=2.58 |
| 21 | scale 1.0 eta_jet=1.0 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.81s/15.2m/9.5m/s theta[0.0,19.7]deg humpV=3.6 T/D=2.88 |
| 22 | scale 1.0 eta_jet=1.0 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.80s/15.2m/9.5m/s theta[0.0,19.6]deg humpV=3.6 T/D=2.89 |
| 23 | scale 1.23 eta_jet=0.0 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.45s/13.4m/9.6m/s theta[0.0,20.1]deg humpV=3.7 T/D=2.57 |
| 24 | scale 1.23 eta_jet=0.0 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.45s/13.4m/9.6m/s theta[0.0,20.1]deg humpV=3.7 T/D=2.56 |
| 25 | scale 1.23 eta_jet=0.25 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.38s/13.0m/9.5m/s theta[0.0,19.7]deg humpV=3.7 T/D=2.70 |
| 26 | scale 1.23 eta_jet=0.25 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.38s/13.0m/9.5m/s theta[0.0,19.7]deg humpV=3.7 T/D=2.70 |
| 27 | scale 1.23 eta_jet=0.5 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.31s/12.6m/9.4m/s theta[0.0,19.4]deg humpV=3.7 T/D=2.85 |
| 28 | scale 1.23 eta_jet=0.5 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.31s/12.6m/9.4m/s theta[0.0,19.4]deg humpV=3.7 T/D=2.85 |
| 29 | scale 1.23 eta_jet=1.0 k_plw=0.25 SOC30 | nose-in=no liftoff(t/dist/V)=2.26s/12.5m/9.5m/s theta[0.0,19.6]deg humpV=3.7 T/D=3.20 |
| 30 | scale 1.23 eta_jet=1.0 k_plw=0.5 SOC30 | nose-in=no liftoff(t/dist/V)=2.26s/12.5m/9.5m/s theta[0.0,19.7]deg humpV=3.7 T/D=3.20 |

**Procedure variants (7x5, SOC30, k_plw 0.5, eta_jet 0)**

| # | case | result |
|---|---|---|
| 31 | EDFs first 1.0 s, contra ramp 1.5 s from t=1, elevator -25 | nose-in=no liftoff(t/dist/V)=3.99s/15.4m/9.6m/s theta[0.0,20.1]deg humpV=3.8 T/D=2.46 |
| 32 | contra only (EDF failed), elevator -25 | nose-in=no liftoff(t/dist/V)=4.13s/21.7m/9.7m/s theta[0.0,18.9]deg humpV=3.8 T/D=1.64 |
| 33 | EDF only 2.5 s then contra ramp, elev -25 | nose-in=no liftoff(t/dist/V)=5.13s/17.2m/9.6m/s theta[-0.6,20.1]deg humpV=3.5 T/D=2.48 |
| 34 | elevator -25 until V>5 m/s then 0 (scheduled) | nose-in=no liftoff(t/dist/V)=2.45s/13.4m/9.6m/s theta[0.0,20.1]deg humpV=3.7 T/D=2.56 |

**Geometry tweaks (7x5, SOC30, elevator -25)**

| # | case | result |
|---|---|---|
| 35 | contra thrust line z_T = 0.15 m (lower nacelle by 79 mm) | nose-in=no liftoff(t/dist/V)=2.32s/12.5m/9.3m/s theta[0.0,21.1]deg humpV=3.7 T/D=2.74 |
| 36 | contra thrust line z_T = 0.229, EDF jets all-down aimed (fz=0.5 fx=0.5 not modelled: eta_jet 0.5) | nose-in=no liftoff(t/dist/V)=2.31s/12.6m/9.4m/s theta[0.0,19.4]deg humpV=3.7 T/D=2.85 |
| 37 | slipstream fraction on tail 0.5 (wider tail centre section) | nose-in=no liftoff(t/dist/V)=2.45s/13.2m/9.4m/s theta[0.0,19.4]deg humpV=3.7 T/D=2.64 |
