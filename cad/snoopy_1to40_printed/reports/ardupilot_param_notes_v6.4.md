# ArduPilot parameter notes, Snoopy v6.4 (ARK FPV, Plane). DRAFT: verify names against the firmware version you flash.

Parameter semantics checked in the ArduPilot source (AP_BattMonitor_Params.cpp, ArduPlane Parameters.cpp, master, 2026-12-05). The first battery instance prefix is `BATT_` on older builds and `BATT1_` on newer ones.

## Battery monitor (ARK 12S PAB, INA238 on I2C)
| Param | Value | Why |
|---|---|---|
| BATT_MONITOR | 21 (INA2XX: INA226/228/238/231/260) | PAB carries an INA238; ESC current sensor stays unused |
| BATT_I2C_BUS / BATT_I2C_ADDR | per FC I2C bus listing; INA238 0x40 | verify the ARK FPV external bus number |
| BATT_SHUNT | 0.0001 ohm (ARK PAB spec) | |
| BATT_CAPACITY | 1300 mAh | |
| BATT_FS_VOLTSRC | 1 (sag-compensated) | raw voltage dips below the limit at each throttle burst on a 3S/130C pack |
| BATT_LOW_VOLT | 10.65 V (3.55 V/cell x 3) | requested failsafe point |
| BATT_LOW_TIMER | 10 s | ride through a full-throttle takeoff sag |
| BATT_FS_LOW_ACT | 0 (warn) for the first flights on water; 1 (RTL) once GPS/EKF is trusted | Plane values: 0 warn, 1 RTL, 2 Land, 3 Terminate |
| BATT_CRT_VOLT | 10.2 V (3.40 V/cell) | critical; protects the pack and the 5 V rail |
| BATT_FS_CRT_ACT | 2 (Land: set the throttle low and settle on the water) | |
| BATT_LOW_MAH / BATT_CRT_MAH | 400 / 200 mAh (about 30% / 15% left) | second, capacity-based trigger |
| BATT_ARM_VOLT | 11.7 V | do not arm below ~3.9 V/cell |
Pilot rule on top: land on water at the first low-battery warning. The PAB is specified for 4S-12S (10 V minimum at 6 A out), which is why the servos run from the separate BEC below, so a late-flight PAB dropout no longer browns out the servos.

## 5 V servo bus
- Pololu D24V50F5 (6-38 V in, 5 V, 5 A typ.): a 3S pack at 10-12.6 V is well above the dropout. It powers all four ES08MA II servos (budget ~2.8 A stall, ASSUMED) and has a 470 uF reservoir at the servo bay.
- The PAB 5.2 V output now only backs up the RP1 (the FC regulator is the primary). Ground the BEC to the FC through the servo signal GND twisted pairs (S2-S4).
- ArduPilot cannot see the BEC rail directly: check the servo rail voltage on the bench with a load before first flight.

## Related (already decided)
RNGFND ToF VL53L1X (type 16/28, I2C 0x29); AS5600 via a Lua script (0x36); SAM GPS mag on, FC mag off, COMPASS_MOT current compensation; DShot on CH1-4, servos on CH5-8; no pitot for the first flights (synthetic airspeed).
