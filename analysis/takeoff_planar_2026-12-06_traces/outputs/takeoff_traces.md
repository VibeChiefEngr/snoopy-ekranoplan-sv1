# Project Snoopy water-takeoff time traces

Julia planar model (planing + EDF-assist + slipstream). First confirms the Dec 5 1.658 kg 7×5 numbers, then reruns at v6.6 mass (7×5 1.7758 kg, 6×4 1.7669 kg), CG 45% MAC.

| id | mass | result | vs Dec 5 |
|---|---|---|---|
| old_7x5_s100_de-25 | 1.658 kg | nose-in=no liftoff(t/dist/V)=1.99s/11.6m/10.1m/s theta[0.0,20.6]deg humpV=3.8 T/D=2.99 | MATCH |
| old_7x5_s30_de-25 | 1.658 kg | nose-in=no liftoff(t/dist/V)=2.45s/13.4m/9.6m/s theta[0.0,20.1]deg humpV=3.7 T/D=2.56 | MATCH |
| old_7x5_s100_de0 | 1.658 kg | nose-in=no liftoff(t/dist/V)=3.06s/23.1m/13.3m/s theta[-1.7,8.5]deg humpV=4.3 T/D=2.40 | MATCH |
| old_7x5_s30_de0 | 1.658 kg | nose-in=no liftoff(t/dist/V)=3.71s/25.3m/12.2m/s theta[-1.6,7.6]deg humpV=4.3 T/D=2.05 | MATCH |
| old_7x5_s30_rearonly_de-25 | 1.658 kg | nose-in=no liftoff(t/dist/V)=4.13s/21.7m/9.7m/s theta[0.0,18.9]deg humpV=3.8 T/D=1.64 | MATCH |
| v66_7x5_s100_de-25 | 1.7758 kg | nose-in=no liftoff(t/dist/V)=2.21s/12.8m/10.1m/s theta[0.0,20.6]deg humpV=3.7 T/D=2.79 |  |
| v66_7x5_s30_de-25 | 1.7758 kg | nose-in=no liftoff(t/dist/V)=2.80s/15.4m/9.8m/s theta[0.0,19.4]deg humpV=3.7 T/D=2.35 |  |
| v66_7x5_s100_de0 | 1.7758 kg | nose-in=no liftoff(t/dist/V)=3.32s/24.4m/13.1m/s theta[-1.6,8.0]deg humpV=4.3 T/D=2.27 |  |
| v66_7x5_s30_de0 | 1.7758 kg | nose-in=no liftoff(t/dist/V)=4.07s/27.2m/12.1m/s theta[-1.5,7.2]deg humpV=4.3 T/D=1.94 |  |
| v66_7x5_s30_rearonly_de-25 | 1.7758 kg | nose-in=no liftoff(t/dist/V)=4.81s/25.0m/9.8m/s theta[0.0,18.5]deg humpV=3.8 T/D=1.53 |  |
| v66_6x4_s30_de-25 | 1.7669 kg | nose-in=no liftoff(t/dist/V)=3.60s/19.5m/9.8m/s theta[0.0,21.1]deg humpV=3.8 T/D=2.09 |  |

Old-mass confirmation: 5 / 5 cases matched the Dec 5 table (tol 0.05 s / 0.15 m / 0.15 m/s / 0.05 T/D).
