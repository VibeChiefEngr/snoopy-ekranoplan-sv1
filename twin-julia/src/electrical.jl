# electrical.jl - battery / power-bus / propulsion / servo model for the 1:30 Orlyonok twin.
# Plain Julia (no MTK) so it can post-process any flight-model run or flight log.
# Included after OrlyonokTwin + analysis.jl. All SI units; torques N m; currents A; powers W.
using CSV, DataFrames, Printf, Statistics

const KGFCM = 0.0980665          # N m per kgf cm
const RHO_AIR = 1.225

# ------------------------------------------------------------------ parts / specs
"Read the BOM (data/parts.csv)."
load_parts(path = joinpath(@__DIR__, "..", "data", "parts.csv")) = CSV.read(path, DataFrame)

"Hobby servo spec at the BEC voltage (linear interpolation of the datasheet voltage points)."
function servo_at(name, V, pts; Is_pts, I0, Iidle = 0.008, eta_est = nothing)
    # pts: [(volt, torque kgf.cm, sec/60deg)]; Is_pts: [(volt, stall A)] or nothing
    vs = first.(pts); k = clamp(searchsortedlast(vs, V), 1, length(vs) - 1)
    f = (V - vs[k]) / (vs[k+1] - vs[k])
    Ts = KGFCM * (pts[k][2] + f * (pts[k+1][2] - pts[k][2]))
    t60 = pts[k][3] + f * (pts[k+1][3] - pts[k][3])
    w0 = (pi / 3) / t60                                  # no-load output speed [rad/s]
    if Is_pts === nothing                                # no published stall current:
        Is = Ts * w0 / (eta_est * V)                     # P_mech,max-line = eta V Is  ->  Is
    else
        is = first.(Is_pts); j = clamp(searchsortedlast(is, V), 1, length(is) - 1)
        Is = Is_pts[j][2] + (V - is[j]) / (is[j+1] - is[j]) * (Is_pts[j+1][2] - Is_pts[j][2])
    end
    (name = name, V = V, Ts = Ts, w0 = w0, t60 = t60, Is = Is, I0 = I0, Iidle = Iidle,
     eta = Ts * w0 / (V * Is))
end

const V_BEC = 7.2
# Savox SV-1250MG(P): 4.6 kgf.cm/0.11 s @6 V, 8.0/0.095 @7.4 V; stall 1.6 A @6, 2.0 A @7.4; no-load 0.12 A
SAVOX = servo_at("Savox SV-1250MGP", V_BEC, [(6.0, 4.6, 0.11), (7.4, 8.0, 0.095)];
                 Is_pts = [(6.0, 1.6), (7.4, 2.0)], I0 = 0.12, Iidle = 0.006)
# KST X10 Mini V8: 5.5/0.14 @6, 6.8/0.12 @7.4, 7.5/0.10 @8.4. Stall current not published -> from the
# Savox's measured line efficiency (same class, coreless) - ESTIMATE.
KST = servo_at("KST X10 Mini V8", V_BEC, [(6.0, 5.5, 0.14), (7.4, 6.8, 0.12), (8.4, 7.5, 0.10)];
               Is_pts = nothing, I0 = 0.10, eta_est = SAVOX.eta)

"""Servo supply current [A] at output torque tau [N m] and speed w [rad/s]: linear DC-motor
torque-speed line; the H-bridge duty d = tau/Ts + w/w0 scales the motor current to the supply.
Returns (I, feasible) - feasible = demand inside the torque-speed envelope."""
function servo_current(s, tau, w)
    a = abs(tau) / s.Ts; d = a + abs(w) / s.w0
    Im = s.I0 + (s.Is - s.I0) * min(a, 1.0)
    (s.Iidle + Im * min(d, 1.0), d <= 1.0)
end

# ------------------------------------------------------------------ battery
"""4S LiPo Thevenin model: OCV(SOC) per cell (typical LiPo curve, 25 C), series R0, one RC pair.
R0/R1 are pack totals incl. connectors (CNHL 3300 4S: ~4-5 mOhm/cell -> assumed)."""
const OCV_SOC = [0.0, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.0]
const OCV_V   = [3.30, 3.55, 3.65, 3.72, 3.76, 3.79, 3.83, 3.87, 3.93, 4.00, 4.08, 4.20]
ocv_cell(soc) = (s = clamp(soc, 0.0, 1.0); k = clamp(searchsortedlast(OCV_SOC, s), 1, length(OCV_SOC) - 1);
                 OCV_V[k] + (s - OCV_SOC[k]) / (OCV_SOC[k+1] - OCV_SOC[k]) * (OCV_V[k+1] - OCV_V[k]))
BATT = (ns = 4, Ah = 3.3, R0 = 0.022, R1 = 0.012, C1 = 1700.0, soc0 = 1.0, C_rate = 40, name = "CNHL 4S 3300 mAh 40C")

# ------------------------------------------------------------------ tail propeller + motor
"Read one RPM block (J, Ct, Cp) from an APC PER3 .dat file."
function load_apc(file; rpm = 8000)
    lines = readlines(file); i0 = findfirst(l -> occursin(Regex("PROP RPM =\\s+$rpm\\b"), l), lines)
    J = Float64[]; Ct = Float64[]; Cp = Float64[]
    for l in lines[i0+4:end]
        v = tryparse.(Float64, split(strip(l)))
        (length(v) < 6 || any(isnothing, v[1:5])) && (isempty(J) ? continue : break)
        v[4] <= 0 && break                                # stop at zero thrust
        push!(J, v[2]); push!(Ct, v[4]); push!(Cp, v[5])
    end
    (J = J, Ct = Ct, Cp = Cp)
end
lin(x, xs, ys) = (x <= xs[1] ? ys[1] : x >= xs[end] ? ys[end] :
                  (k = searchsortedlast(xs, x); ys[k] + (x - xs[k]) / (xs[k+1] - xs[k]) * (ys[k+1] - ys[k])))

PROP = let t = load_apc(joinpath(@__DIR__, "..", "data", "apc", "PER3_8x6E.dat"); rpm = 12000)
    (name = "APC 8x6E (front) / 8x6EP (rear, same performance file)", D = 8 * 0.0254, J = t.J, Ct = t.Ct, Cp = t.Cp)
end
# Himax CR2816-1100 coaxial contra-rotating pair (164 g incl. adapters): two 1100 Kv rotors, each on its own ESC channel.
# Rm is "tba" on the Himax page -> 48 mOhm per rotor ASSUMED (same-class 28 mm outrunner) + 16 AWG tail run (2 x 1.2 m x 13.2 mOhm/m = 32 mOhm);
# I0 0.6 A per rotor assumed. Himax: efficient 6-16 A per rotor, 20 A max for 15 s -> throttle is limited to Imax on 4S.
MOTOR = (name = "Himax CR2816-1100 contra (2 rotors)", Kv = 1100 * 2pi / 60, R = 0.048 + 0.032, I0 = 0.6, Imax = 20.0)
const ETA_ESC = 0.95
const CONTRA_K = 1.0     # rear-rotor inflow = V + CONTRA_K * v_i (v_i = front-rotor momentum-theory induced velocity at the disc); 2.0 = fully developed wake

prop_TQ(n, V; p = PROP) = (J = V / (n * p.D); (lin(J, p.J, p.Ct) * RHO_AIR * n^2 * p.D^4,
                                              lin(J, p.J, p.Cp) * RHO_AIR * n^3 * p.D^5 / (2pi * n)))
"One rotor: motor current and terminal voltage at prop speed n [rev/s] and inflow V."
function rotor_point(n, V; m = MOTOR)
    T, Q = prop_TQ(n, V); I = Q * m.Kv + m.I0
    (T = T, Q = Q, I = I, Vm = I * m.R + 2pi * n / m.Kv, Pel = I * (I * m.R + 2pi * n / m.Kv))
end
"Contra pair at equal rpm n [rev/s] and forward speed V: rear rotor sees V + CONTRA_K v_i from the front rotor (momentum theory). Currents and powers add."
function motor_point(n, V; m = MOTOR)
    f = rotor_point(n, V; m = m)
    A = pi * PROP.D^2 / 4; vi = (-V + sqrt(V^2 + 2f.T / (RHO_AIR * A))) / 2
    r = rotor_point(n, V + CONTRA_K * vi; m = m)
    (T = f.T + r.T, Q = f.Q + r.Q, I = f.I + r.I, Vm = max(f.Vm, r.Vm), Pel = f.Pel + r.Pel, I_front = f.I, I_rear = r.I, T_front = f.T, T_rear = r.T)
end
"Operating point that delivers thrust Treq at airspeed V (bisection on n)."
function tail_for_thrust(Treq, V)
    Treq <= 0 && return (T = 0.0, Q = 0.0, I = 0.0, Vm = 0.0, Pel = 0.0, n = 0.0, I_front = 0.0, I_rear = 0.0, T_front = 0.0, T_rear = 0.0)
    lo, hi = 1.0, 400.0
    for _ in 1:60
        n = (lo + hi) / 2; motor_point(n, V).T < Treq ? (lo = n) : (hi = n)
    end
    merge(motor_point(hi, V), (n = hi,))
end
"Full-throttle operating point at bus voltage Vbus (ESC max duty 0.97), limited to Imax per rotor (throttle cap on 4S)."
function tail_full(V, Vbus)
    lo, hi = 1.0, 400.0
    for _ in 1:60
        n = (lo + hi) / 2; mp = motor_point(n, V)
        (mp.Vm < 0.97Vbus && max(mp.I_front, mp.I_rear) < MOTOR.Imax) ? (lo = n) : (hi = n)
    end
    merge(motor_point(lo, V), (n = lo,))
end

# ------------------------------------------------------------------ bow EDFs (EDF-assist / takeoff)
"XFly 50 mm 4S EDF: 900 gf / 40 A / 592 W at 14.8 V (datasheet). Fan laws: static thrust ~ (u Vbus)^2,
power ~ (u Vbus)^3; ram drag T(V) = T0 (1 - V/Vj) with Vj the static jet speed."
EDF = (name = "XFly 50 mm 12-blade 4S", T0 = 0.900 * 9.80665, P0 = 592.0, Vref = 14.8, A = pi * 0.025^2, Imax = 40.0)
function edf_point(u, Vbus, V; e = EDF)
    r = clamp(u, 0, 1) * Vbus / e.Vref
    T0 = e.T0 * r^2; Vj = sqrt(T0 / (RHO_AIR * e.A) + 1e-9)
    (T = T0 * max(1 - V / max(Vj, 1e-6), 0.0), P = e.P0 * r^3, Vj = Vj, T0 = T0)
end

# ------------------------------------------------------------------ avionics (constant loads)
"5 V loads [A] (datasheet values; see parts.csv) and battery-side power through the regulators."
AVIONICS = [("ARK FPV FC (incl. 0.2 A IMU heater)", 0.50), ("ARK SAM GPS MINI", 0.020), ("ARK CANnode (est.)", 0.060),
            ("MB7040 sonar (height floor)", 0.0034), ("SiK V3 radio (TX)", 0.100),
            ("RP1 ELRS receiver (est.)", 0.060), ("ARK 4IN1 ESC logic (est.)", 0.100)]
const ETA_5V = 0.85
"Perception/recording tiers, added 5 V loads [A] on top of AVIONICS (crawl -> walk -> run; vision-first, no lidar). See data/parts.csv status column."
AV_TIERS = [("base", 0.0), ("crawl: +tail cam + airspeed", 0.700 + 0.005),
            ("walk: +bow cam + Pi 5 + Pi cam", 0.700 + 0.005 + 0.700 + 1.200 + 0.100),
            ("run: +OAK-D Lite + O4 FPV + DLVR", 0.700 + 0.005 + 0.700 + 1.200 + 0.100 + 0.800 + 1.200 + 0.095)]
const AV_EXTRA = Ref(0.0)    # extra 5 V amps for the tier being simulated
avionics_power() = (sum(last, AVIONICS) + AV_EXTRA[]) * 5.0 / ETA_5V
const ETA_BEC = 0.90

# ------------------------------------------------------------------ control surfaces + hinge moments
load_surfaces(path = joinpath(@__DIR__, "..", "data", "control_surfaces.csv")) = CSV.read(path, DataFrame)
"Hinge moment [N m] (signed, + = TE down) = (Ch_a alpha + Ch_d delta) q Sf cf + cushion pressure on a flap."
hinge(sf, alpha, delta, q; p_cushion = 0.0) =
    (sf.Ch_alpha * alpha + sf.Ch_delta * delta) * q * sf.Sf_m2 * sf.cf_m - p_cushion * sf.Sf_m2 * sf.cf_m / 2
"Bow outlet deflector torque: jet thrust x pivot offset (10 mm) + 20 % friction."
outlet_torque(T_edf; offset = 0.010) = 1.2 * T_edf * offset

# ------------------------------------------------------------------ power-bus simulation
"""simulate_bus(t, load) -> DataFrame. `load(k, Vbus)` returns (P_batt [W] drawn from the pack at bus
voltage Vbus, extra named outputs). Thevenin pack: Vbus = ns OCV(SOC) - V1 - R0 I, I = P/Vbus solved by
fixed-point; dSOC/dt = -I/(3600 Ah); dV1/dt = I/C1 - V1/(R1 C1). Heun integration on the given grid."""
function simulate_bus(t, load; b = BATT)
    n = length(t); soc = zeros(n); v1 = zeros(n); vb = zeros(n); I = zeros(n); P = zeros(n)
    soc[1] = b.soc0
    function bus(s, v)
        E = b.ns * ocv_cell(s) - v; Vb = E; p = 0.0
        for _ in 1:8
            p = load(k_cur[], Vb); Vb = E / 2 + sqrt(max(E^2 / 4 - b.R0 * p, 1e-6))   # Vb^2 - E Vb + R0 P = 0
        end
        (Vb, p / Vb, p)
    end
    k_cur = Ref(1)
    for k in 1:n
        k_cur[] = k
        vb[k], I[k], P[k] = bus(soc[k], v1[k])
        k == n && break
        dt = t[k+1] - t[k]
        ds1 = -I[k] / (3600b.Ah); dv1 = I[k] / b.C1 - v1[k] / (b.R1 * b.C1)
        s_p = soc[k] + dt * ds1; v_p = v1[k] + dt * dv1
        k_cur[] = k + 1; _, Ip, _ = bus(s_p, v_p)
        soc[k+1] = soc[k] + dt / 2 * (ds1 - Ip / (3600b.Ah))
        v1[k+1] = v1[k] + dt / 2 * (dv1 + Ip / b.C1 - v_p / (b.R1 * b.C1))
    end
    DataFrame(t = t, soc = soc, v1 = v1, Vbus = vb, I = I, P = P)
end
