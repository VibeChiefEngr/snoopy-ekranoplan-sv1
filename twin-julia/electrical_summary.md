**What this is.** A battery, power-bus, propulsion and servo model coupled to the Julia flight twin, plus a hobby-COTS + ARK parts selection. The study flies a 10.5 min longitudinal mission: EDF-assist takeoff, cruise over ±10 mm waves with gusts, figure-8s (drag proxy), low and fast at 18 m/s, and a EDF-assist-cushioned landing.

**Chosen parts.**
- **Avionics:** ARK FPV flight controller (n/a), ARK 4IN1 ESC driving 2 bow EDFs and the tail motor (n/a), ARK 12S PAB power module (n/a), ARK CANnode at the tail for the elevator and rudder servos (n/a), ARK SAM GPS MINI (n/a).
- **Height sensing:** vision-first (lidar dropped). MaxBotix MB7040 ultrasonic (n/a) on the fin top as a height safety floor; cameras and airspeed are in the Phase 4 add-on tiers.
- **Links and servo power:** Holybro SiK V3 telemetry (n/a), RadioMaster RP1 ELRS receiver (n/a), Holybro UBEC 12A at 7.2 V (n/a).
- **Servos:** 2 Savox SV-1250MGP on the elevator halves (n/a each) and 7 KST X10 Mini V8 for the rudder, flaps, ailerons and outlets (n/a each).
- **Propulsion:** 2 XFly 50 mm 4S EDFs (n/a each); SunnySky X2216 880 KV with an APC 9x6E prop for cruise (n/a + n/a).
- **Battery:** CNHL 4S 3300 mAh 40C (n/a).
- **Totals:** core BOM about n/a of which ARK is n/a. Camera, airspeed and perception tiers are priced separately (Phase 4).

**Power and endurance.**
- Cruise draws about 70 W at the battery: the tail motor takes 64 W, at 7 A and 6,900 rpm.
- Figure-8s draw 87 W and the 18 m/s dash 105 W.
- EDF-assist takeoff draws about 1.2 kW, peaking at 101 A (31C), and the bus sags to 13.8 V (3.45 V/cell). Static thrust is 30 N, so T/W is about 1.0, against an estimated hump drag of W/5 = 5.9 N.
- **Endurance is about 30 min of cruise to 20% SOC**; the 10.5 min mission uses 17.7 Wh, 35% of the pack.

**Servos.**
- Hinge moments come from thin-airfoil theory (conservative) with a 2x safety factor.
- The worst case is the flaps under the EDF-assist cushion: 4.7 kgf.cm needed against 6.6 available, a 1.4x margin on top of the 2x. The rudder has 1.7x and everything else is 3x or more.
- The twin asks the elevator for at most 30 deg/s, against 500 deg/s or more available.
- Closed-loop damping barely depends on servo lag: zeta is 0.30 at a 0.02 s servo time constant and 0.25 at 0.15 s. Servo bandwidth is not a constraint.
- BEC load is tiny, 0.27 A peak. Even with all 9 servos stalled (13.4 A), the load is inside the UBEC's 24 A burst rating.

**Mass.**
- The electrical system weighs 1.20 kg and the airframe estimate is 1.34 kg, for 2.54 kg against the 3.0 kg target.
- That leaves about 0.46 kg for CG ballast or a 5000 mAh pack (about 45 min).

**Coupling.**
- The electrical model sets the twin's thrust limit: 9.95 N at 15 m/s on the loaded bus, down from the twin's earlier 12 N assumption.
- Thrust headroom is checked at every sample; the 18 m/s dash just fits.
- Gusts over waves are the height-loop design case: a 1 m/s gust over ±10 mm waves cut local clearance to about 5 mm.

**Key assumptions.**
- Control-surface geometry and the fin are estimates.
- Takeoff and landing are prescribed, because there is no hydrodynamic model.
- The battery uses a generic LiPo OCV curve with no temperature effect.
- The KST stall current is estimated.
- Airframe masses are estimates.
- Details and sources are in README.md, Phase 3.
