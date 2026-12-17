# electrical_experiments.jl - mission power/servo study (run by scripts/run_electrical.jl after build_model)
EOUT = joinpath(@__DIR__, ".."); EPL = joinpath(EOUT, "plots"); mkpath(EPL)
ER = IOBuffer(); esay(s...) = (println(s...); println(ER, s...); flush(stdout))
default(size = (900, 600), dpi = 120, legend = :best, framestyle = :box)
parts = load_parts(); SF = load_surfaces()
sfrow(name) = SF[findfirst(==(name), SF.surface), :]
SE, SRu, SFl, SAi = sfrow("elevator"), sfrow("rudder"), sfrow("flap"), sfrow("aileron")
const MASS = 3.161; const WS = MASS * 9.80665 / OrlyonokTwin.CONST.S     # wing loading [Pa]
const LT = 0.9127; const IT = deg2rad(-2.0)                            # tail arm, tail incidence

# ---------------- 0. component checks ----------------
o11 = tail_full(0.0, 11.1 / 0.97)
esay(@sprintf("CONTRA PAIR (Himax CR2816-1100, APC 8x6E + 8x6EP, APC data at 12000 rpm): static at 11.1 V (3S): %.0f gf total (front %.0f + rear %.0f), %.1f A total (%.1f + %.1f), %.0f rpm  [Himax says 6-16 A per rotor efficient, 20 A max 15 s]",
     1000o11.T / 9.80665, 1000o11.T_front / 9.80665, 1000o11.T_rear / 9.80665, o11.I, o11.I_front, o11.I_rear, 60o11.n))
o15 = tail_full(15.0, 15.2)
esay(@sprintf("CONTRA PAIR full throttle on 4S (15.2 V bus, 15 m/s): %.2f N (front %.2f + rear %.2f), %.1f A (%.1f + %.1f A per rotor, cap %.0f A), %.0f rpm, %.0f W electrical",
     o15.T, o15.T_front, o15.T_rear, o15.I, o15.I_front, o15.I_rear, MOTOR.Imax, 60o15.n, o15.Pel))
esay(@sprintf("SERVOS at %.1f V BEC: %s Ts=%.2f kgf.cm, %.3f s/60deg (%.0f deg/s), stall %.2f A, line eff %.2f | %s Ts=%.2f kgf.cm, %.3f s/60deg (%.0f deg/s), stall %.2f A (EST.)",
     V_BEC, SAVOX.name, SAVOX.Ts / KGFCM, SAVOX.t60, rad2deg(SAVOX.w0), SAVOX.Is, SAVOX.eta,
     KST.name, KST.Ts / KGFCM, KST.t60, rad2deg(KST.w0), KST.Is))

# ---------------- 1. flight-model segments (closed loop, tuned gains) ----------------
# two-way coupling: the electrical model sets the twin's thrust limit (full-throttle tail thrust at 15 m/s, loaded bus)
TAV = tail_full(15.0, 15.2).T
esay(@sprintf("COUPLING: twin Thrust.Tmax set from the motor/prop/battery model: %.2f N at 15 m/s, 15.2 V (flight-model default was 12 N)", TAV))
trWT = trim(2; V = 15.0, h_te = 0.05, Tmax = TAV)
waves = [sys.prop.Tmax => TAV, sys.ctrl.sensor_wave => 1.0, sys.ctrl.wA => 0.010, sys.ctrl.wL => 6.0,
         sys.aero.wave_aero => 1.0, sys.aero.wA => 0.010, sys.aero.wL => 6.0]
fly(pars; T = 60.0) = solve(make_problem(sys, trWT; tspan = (0.0, T), pars = vcat(waves, pars)), Tsit5();
                            saveat = 0.01, reltol = 1e-7, abstol = 1e-9)
segA = fly([sys.aero.gA => 1.0, sys.aero.gt0 => 20.0, sys.aero.gT => 0.4])                  # cruise: waves + 1 m/s gust
segB = fly([sys.aero.Cx0 => 0.043 * 1.35, sys.aero.gA => 0.7, sys.aero.gt0 => 10.0, sys.aero.gT => 0.4]; T = 40.0)  # turn drag
segC = fly([sys.ctrl.V_ref => 18.0, sys.ctrl.h_cmd0 => 0.040]; T = 40.0)                    # "lower and fast"
function segdata(s)
    t = s.t; de = s[sys.elev.de]
    dde = similar(de); dde[2:end-1] = (de[3:end] - de[1:end-2]) ./ (t[3:end] - t[1:end-2]); dde[1] = dde[2]; dde[end] = dde[end-1]
    (t = t .- t[1], V = s[sys.aero.V], T = s[sys.prop.T], de = de, dde = dde, alpha = s[sys.aero.alpha],
     q = s[sys.body.q], qbar = s[sys.aero.qbar], h = s[sys.aero.h_te])
end
dA, dB, dC = segdata(segA), segdata(segB), segdata(segC)
for (n, d) in (("A cruise+waves+1 m/s gust", dA), ("B turn drag x1.35 + 0.7 m/s gust", dB), ("C fast 18 m/s, 40 mm", dC))
    esay(@sprintf("SEG %-34s: V %.1f..%.1f m/s, thrust %.2f..%.2f N (mean %.2f), h_TE %.1f..%.1f mm, elevator %+.1f..%+.1f deg, max |rate| %.0f deg/s",
        n, extrema(d.V)..., extrema(d.T)..., mean(d.T), 1000 .* extrema(d.h)..., rad2deg.(extrema(d.de))..., rad2deg(maximum(abs, d.dde))))
end

# ---------------- 2. mission assembly (0.01 s grid) ----------------
# channels: elevator L/R (Savox), rudder, flap L/R, aileron L/R, outlet L/R (KST)
CH = ["elev_L", "elev_R", "rudder", "flap_L", "flap_R", "ail_L", "ail_R", "noz_L", "noz_R"]
SPEC = [SAVOX, SAVOX, KST, KST, KST, KST, KST, KST, KST]
mutable struct Mission
    t::Vector{Float64}; phase::Vector{String}; V::Vector{Float64}; Treq::Vector{Float64}; tailfull::Vector{Bool}
    uedf::Vector{Float64}; tau::Matrix{Float64}; w::Matrix{Float64}   # tau/w: n x 9 (N m, rad/s)
end
Mission() = Mission(Float64[], String[], Float64[], Float64[], Bool[], Float64[], zeros(0, 9), zeros(0, 9))
smooth01(x) = (y = clamp(x, 0, 1); y^2 * (3 - 2y))
"Append one segment. f(tl) -> NamedTuple(V, Treq, tailfull, uedf, defl::9-vector [rad], p_cushion, alpha, qbar, beta, Tedf)."
function addseg!(M, name, dur, f; dt = 0.01)
    t0 = isempty(M.t) ? 0.0 : M.t[end] + dt
    tl = collect(0.0:dt:dur - dt); n = length(tl)
    tau = zeros(n, 9); defl = zeros(n, 9)
    for (i, x) in enumerate(tl)
        r = f(x)
        push!(M.t, t0 + x); push!(M.phase, name); push!(M.V, r.V); push!(M.Treq, r.Treq); push!(M.tailfull, r.tailfull); push!(M.uedf, r.uedf)
        d = r.defl; defl[i, :] = d
        a_t = r.alpha_t; q = r.qbar
        tau[i, 1] = tau[i, 2] = hinge(SE, a_t, d[1], q)
        tau[i, 3] = hinge(SRu, r.beta, d[3], q)
        tau[i, 4] = tau[i, 5] = hinge(SFl, r.alpha, d[4], q; p_cushion = r.pc)
        tau[i, 6] = hinge(SAi, r.alpha, d[6], q); tau[i, 7] = hinge(SAi, r.alpha, d[7], q)
        tau[i, 8] = tau[i, 9] = outlet_torque(r.Tedf) * sign(d[8] + 1e-9) * (abs(d[8]) > 1e-3)
    end
    w = similar(defl); w[2:end-1, :] = (defl[3:end, :] - defl[1:end-2, :]) ./ (2dt); w[1, :] = w[2, :]; w[end, :] = w[end-1, :]
    M.tau = vcat(M.tau, tau); M.w = vcat(M.w, w)
    M
end
nominal_defl(de; rud = 0.0, ail = 0.0, flap = 0.0, noz = 0.0) = [de, de, rud, flap, flap, ail, -ail, noz, noz]
"Flight-model segment: elevator, alpha, q, V, thrust demand from the sim; lateral surfaces prescribed."
function flightseg!(M, name, d; rud = x -> 0.0, ail = x -> 0.0, beta = x -> 0.0)
    T = d.t[end]; ip(v, x) = lin(x, d.t, v)
    addseg!(M, name, T, x -> begin
        V = ip(d.V, x); a = ip(d.alpha, x); qb = ip(d.qbar, x)
        (V = V, Treq = ip(d.T, x), tailfull = false, uedf = 0.0, defl = nominal_defl(ip(d.de, x); rud = rud(x), ail = ail(x)),
         alpha_t = a + IT + ip(d.q, x) * LT / max(V, 1.0), alpha = a, qbar = qb, beta = beta(x), pc = 0.0, Tedf = 0.0)
    end)
end
qof(V) = 0.5 * RHO_AIR * V^2
function arm!(M; dur = 10.0)
    addseg!(M, "arm", dur, x -> (V = 0.0, Treq = 0.0, tailfull = false, uedf = 0.0, defl = zeros(9), alpha_t = 0.0, alpha = 0.0,
                                 qbar = 0.0, beta = 0.0, pc = 0.0, Tedf = 0.0))
end
"EDF-assist takeoff (prescribed - no hydrodynamics in the twin): bow EDFs + tail at full power, flaps 30 deg into the
cushion, outlets 30 deg down, speed ramps 0 -> 15 m/s in 15 s; EDFs and flaps retract over 12-15 s."
function takeoff!(M; dur = 15.0)
    addseg!(M, "EDF-assist takeoff", dur, x -> begin
        V = 15 * smooth01(x / dur); r = 1 - smooth01((x - 12) / 3)
        pc = 1.5 * WS * max(1 - (V / 15)^2, 0) * r                  # cushion pressure under the flaps
        Te = edf_point(r, 14.0, V).T
        (V = V, Treq = 0.0, tailfull = true, uedf = r, defl = nominal_defl(deg2rad(-8.0); flap = deg2rad(30) * r, noz = deg2rad(30) * r),
         alpha_t = deg2rad(8.0) + IT, alpha = deg2rad(8.0), qbar = qof(V), beta = 0.0, pc = pc, Tedf = Te)
    end)
end
"Landing: tail thrust off, decelerate 15 -> 3 m/s, EDF-assist-cushioned touchdown (EDF 40 %, flaps 30 deg)."
function landing!(M; dur = 20.0)
    addseg!(M, "landing", dur, x -> begin
        V = 3 + 12 * (1 - smooth01(x / 14)); r = smooth01((x - 2) / 2) * (1 - smooth01((x - 14) / 2))
        Te = edf_point(0.4r, 14.0, V).T
        (V = V, Treq = 0.0, tailfull = false, uedf = 0.4r, defl = nominal_defl(deg2rad(-6.0) * smooth01(x / 3); flap = deg2rad(30) * smooth01((x - 1) / 2), noz = deg2rad(30) * r),
         alpha_t = deg2rad(7.0) + IT, alpha = deg2rad(7.0), qbar = qof(V), beta = 0.0, pc = WS * (1 - (V / 15)^2) * r, Tedf = Te)
    end)
end
cruise_lat = (rud = x -> deg2rad(2.0) * sin(2pi * 0.3x), ail = x -> deg2rad(2.0) * sin(2pi * 0.5x), beta = x -> deg2rad(2.0) * sin(2pi * 0.3x))
fig8 = x -> (s = (x < 20 ? 1.0 : -1.0) * smooth01(min(x, 40 - x, abs(x - 20)) / 0.7) ; s)   # left 20 s, right 20 s
turn_lat = (rud = x -> deg2rad(10.0) * fig8(x), ail = x -> deg2rad(6.0) * fig8(x), beta = x -> deg2rad(4.0) * fig8(x))

M = Mission(); arm!(M); takeoff!(M)
for k in 1:5; flightseg!(M, "cruise (waves+gust)", dA; cruise_lat...); end
for k in 1:3; flightseg!(M, "figure-8 turns", dB; turn_lat...); end
flightseg!(M, "low & fast 18 m/s", dC; cruise_lat...)
for k in 1:2; flightseg!(M, "cruise (waves+gust)", dA; cruise_lat...); end
landing!(M); arm!(M; dur = 5.0)
esay(@sprintf("MISSION: %.0f s (%.1f min), %d samples; phases: arm 10 s, EDF-assist takeoff 15 s, cruise 5x60 s, figure-8 3x40 s, low&fast 40 s, cruise 2x60 s, landing 20 s, idle 5 s",
    M.t[end], M.t[end] / 60, length(M.t)))

# ---------------- 3. electrical simulation (pack + bus + loads) ----------------
"Per-sample loads at bus voltage Vb: returns P_batt and the breakdown."
function loads(M, k, Vb)
    V = M.V[k]
    tl = M.tailfull[k] ? tail_full(V, Vb) : tail_for_thrust(M.Treq[k], V)
    Ptail = tl.Pel / ETA_ESC
    e = edf_point(M.uedf[k], Vb, V); Pedf = 2e.P / ETA_ESC
    Isrv = 0.0
    for j in 1:9; Isrv += servo_current(SPEC[j], M.tau[k, j], M.w[k, j])[1]; end
    Psrv = V_BEC * Isrv / ETA_BEC
    Pav = avionics_power()
    (P = Ptail + Pedf + Psrv + Pav, Ptail = Ptail, Pedf = Pedf, Psrv = Psrv, Pav = Pav, Ibec = Isrv, Itail = tl.I, Vm = tl.Vm, Ttail = tl.T, Tedf = 2e.T)
end
bus = simulate_bus(M.t, (k, Vb) -> loads(M, k, Vb).P)
L = [loads(M, k, bus.Vbus[k]) for k in eachindex(M.t)]
for f in (:Ptail, :Pedf, :Psrv, :Pav, :Ibec, :Itail, :Vm, :Ttail, :Tedf); bus[!, f] = getfield.(L, f); end
bus.phase = M.phase; bus.V = M.V; bus.Treq = M.Treq
# thrust headroom (two-way coupling check): full-throttle tail thrust at the sagged bus voltage vs demand
bus.Tavail = [tail_full(M.V[k], bus.Vbus[k]).T for k in eachindex(M.t)]
CSV.write(joinpath(EOUT, "data", "mission_electrical.csv"), bus[1:10:end, :])

esay("POWER BUDGET by phase (battery-side average W | energy Wh | peak battery A | min Vbus):")
phases = unique(M.phase); pb = DataFrame(phase = String[], dur_s = Float64[], tail_W = Float64[], edf_W = Float64[], servo_W = Float64[], avionics_W = Float64[],
                                         total_W = Float64[], energy_Wh = Float64[], peak_A = Float64[], min_Vbus = Float64[])
for p in phases
    m = bus.phase .== p; dur = count(m) * 0.01
    push!(pb, (p, dur, mean(bus.Ptail[m]), mean(bus.Pedf[m]), mean(bus.Psrv[m]), mean(bus.Pav[m]), mean(bus.P[m]),
               sum(bus.P[m]) * 0.01 / 3600, maximum(bus.I[m]), minimum(bus.Vbus[m])))
end
CSV.write(joinpath(EOUT, "data", "power_budget.csv"), pb)
for r in eachrow(pb)
    esay(@sprintf("   %-22s %5.0f s: tail %6.1f  EDFs %7.1f  servos %4.2f  avionics %4.2f  = %7.1f W | %5.2f Wh | %5.1f A (%4.1fC) | %5.2f V",
        r.phase, r.dur_s, r.tail_W, r.edf_W, r.servo_W, r.avionics_W, r.total_W, r.energy_Wh, r.peak_A, r.peak_A / BATT.Ah, r.min_Vbus))
end
Ewh = sum(bus.P) * 0.01 / 3600
esay(@sprintf("MISSION ENERGY %.2f Wh of %.1f Wh nominal; SOC %.0f%% -> %.0f%%; min Vbus %.2f V (%.2f V/cell) at peak %.0f A",
    Ewh, BATT.ns * 3.7 * BATT.Ah, 100bus.soc[1], 100bus.soc[end], minimum(bus.Vbus), minimum(bus.Vbus) / 4, maximum(bus.I)))
mt = .!(bus.phase .∈ Ref(["arm", "EDF-assist takeoff", "landing"]))
esay(@sprintf("THRUST HEADROOM (tail, at sagged Vbus): min Tavail/Tdemand = %.1f (demand max %.2f N, available >= %.2f N); motor terminal V max %.1f V of %.1f V bus",
    minimum(bus.Tavail[mt] ./ max.(bus.Treq[mt], 1e-3)), maximum(bus.Treq[mt]), minimum(bus.Tavail[mt]), maximum(bus.Vm[mt]), minimum(bus.Vbus[mt])))
mto = bus.phase .== "EDF-assist takeoff"
k0 = findfirst(mto)
esay(@sprintf("TAKEOFF: static thrust at start %.1f N (2 EDF %.1f + tail %.1f) at Vbus %.2f V -> T/W %.2f (nominal 14.8 V would give %.1f N); hump drag estimate W/5 = %.1f N",
    bus.Tedf[k0] + bus.Ttail[k0], bus.Tedf[k0], bus.Ttail[k0], bus.Vbus[k0], (bus.Tedf[k0] + bus.Ttail[k0]) / (MASS * 9.80665),
    2EDF.T0 + tail_full(0.0, 14.8).T, MASS * 9.80665 / 5))

# endurance: takeoff then repeated cruise segment A until SOC = 20 %
E = Mission(); arm!(E); takeoff!(E); for k in 1:45; flightseg!(E, "cruise (waves+gust)", dA; cruise_lat...); end
busE = simulate_bus(E.t, (k, Vb) -> loads(E, k, Vb).P)
k20 = findfirst(<(0.20), busE.soc); kc = findfirst(==("cruise (waves+gust)"), E.phase)
t20 = k20 === nothing ? NaN : (E.t[k20] - E.t[kc]) / 60
k3v = findfirst(<(3.5 * 4), busE.Vbus[kc:end])
Pcr = mean(busE.P[kc:kc+6000])
esay(@sprintf("ENDURANCE (takeoff + cruise with waves/gusts, %.1f W avg): %.1f min of cruise to 20%% SOC; loaded bus reaches 3.5 V/cell after %s min",
    Pcr, t20, k3v === nothing ? ">45" : @sprintf("%.1f", (E.t[kc+k3v-1] - E.t[kc]) / 60)))
# perception tiers: re-run the endurance mission with the extra 5 V loads (vision-first build, no lidar)
tier_rows = NamedTuple[]
for (nm, Ix) in AV_TIERS
    AV_EXTRA[] = Ix
    bT = simulate_bus(E.t, (k, Vb) -> loads(E, k, Vb).P)
    kT = findfirst(<(0.20), bT.soc); tT = kT === nothing ? NaN : (E.t[kT] - E.t[kc]) / 60
    PT = mean(bT.P[kc:kc+6000]); PavT = avionics_power()
    push!(tier_rows, (tier = nm, extra_5V_A = Ix, avionics_W = PavT, cruise_W = PT, endurance_min = tT))
    esay(@sprintf("   TIER %-34s avionics %5.1f W, cruise %5.1f W battery-side, %.1f min cruise to 20%% SOC (3300 mAh)", nm, PavT, PT, tT))
end
AV_EXTRA[] = 0.0
CSV.write(joinpath(EOUT, "data", "tier_power.csv"), DataFrame(tier_rows))
for (nm, Ah, m) in (("4S 2200 mAh 40C (~250 g, est.)", 2.2, 250), ("CNHL 4S 3300 mAh 40C (369 g)", 3.3, 369), ("CNHL 4S 5000 mAh 40C (~540 g, est.)", 5.0, 540))
    esay(@sprintf("   battery trade: %-36s %5.1f Wh, ~%4.1f min cruise to 20%% SOC (scaled from the 3300 sim), takeoff burst %.0f A = %.0fC, mass %+4.0f g vs chosen",
        nm, 4 * 3.7 * Ah, t20 * Ah / 3.3, maximum(bus.I), maximum(bus.I) / Ah, m - 369))
end

# ---------------- 4. servos: torque, rate, current, bandwidth ----------------
esay("SERVO DEMAND (mission max |hinge torque|; design = 2x safety factor; max-deflection case at V = 20 m/s, |alpha| = 8 deg):")
qmax = qof(20.0); amax = deg2rad(8.0)
st = DataFrame(surface = String[], servo = String[], mission_max_Ncm = Float64[], maxdefl_Ncm = Float64[], design_kgfcm = Float64[],
               avail_kgfcm = Float64[], margin = Float64[], max_rate_dps = Float64[], avail_rate_at_load_dps = Float64[])
for (j, nm, sf) in ((1, "elevator (each half)", SE), (3, "rudder", SRu), (4, "flap (each)", SFl), (6, "aileron (each)", SAi), (8, "bow outlet (each)", nothing))
    tm = maximum(abs, M.tau[:, j])
    tdef = sf === nothing ? outlet_torque(2 * EDF.T0 / 2) :
           max(abs(sf.Ch_alpha * amax) + abs(sf.Ch_delta * deg2rad(sf.dmax_deg)), 0) * qmax * sf.Sf_m2 * sf.cf_m
    tdes = 2 * max(tm, tdef); s = SPEC[j]
    wmax = maximum(abs, M.w[:, j]); wav = s.w0 * (1 - min(tdes / 2 / s.Ts, 1))
    push!(st, (nm, s.name, 100tm, 100tdef, tdes / KGFCM, s.Ts / KGFCM, s.Ts / tdes, rad2deg(wmax), rad2deg(wav)))
end
CSV.write(joinpath(EOUT, "data", "servo_sizing.csv"), st)
for r in eachrow(st)
    esay(@sprintf("   %-22s %-17s mission %5.1f N.cm | max-defl %5.1f N.cm | design %4.2f kgf.cm vs %4.2f avail -> margin %4.1fx | max rate %5.0f deg/s vs %4.0f avail at load",
        r.surface, r.servo, r.mission_max_Ncm, r.maxdefl_Ncm, r.design_kgfcm, r.avail_kgfcm, r.margin, r.max_rate_dps, r.avail_rate_at_load_dps))
end
inc = bus.phase .!= "arm"
esay(@sprintf("BEC (7.2 V, %d servos): mission peak %.2f A, RMS %.2f A, mean %.2f A; all-servo stall worst case %.1f A (UBEC 12 A cont / 24 A burst)",
    9, maximum(bus.Ibec), sqrt(mean(bus.Ibec[inc] .^ 2)), mean(bus.Ibec[inc]), 2SAVOX.Is + 7KST.Is))
mvA = dA.dde
esay(@sprintf("ELEVATOR duty in cruise seg A: RMS rate %.1f deg/s, max %.0f deg/s, moving >10 deg/s %.1f %% of time, RMS hinge torque %.2f N.cm",
    rad2deg(sqrt(mean(mvA .^ 2))), rad2deg(maximum(abs, mvA)), 100mean(abs.(mvA) .> deg2rad(10)), 100sqrt(mean(M.tau[M.phase .== "cruise (waves+gust)", 1] .^ 2))))
# bandwidth: closed-loop damping vs servo lag
esay("SERVO BANDWIDTH: closed-loop least-damped mode vs elevator servo time constant (model default 0.04 s):")
for tau in (0.02, 0.04, 0.06, 0.08, 0.10, 0.15)
    ev = eigs_at(make_problem(sys, trWT; pars = [sys.elev.tau => tau, sys.prop.Tmax => TAV]))[1]
    osc = filter(e -> imag(e) > 0.5, ev)
    zmin, i = findmin(e -> -real(e) / abs(e), osc)
    esay(@sprintf("   tau %.2f s (-3 dB %.1f Hz): min zeta %.3f at %.2f Hz; max Re %.3f", tau, 1 / (2pi * tau), zmin, abs(osc[i]) / 2pi, maximum(real, ev)))
end
esay(@sprintf("   Savox no-load slew %.0f deg/s: a 5 deg step takes %.0f ms + 3 ms frame (333 Hz) -> small-signal tau ~0.02-0.03 s; KST %.0f deg/s -> ~0.03 s",
    rad2deg(SAVOX.w0), 1000 * deg2rad(5) / SAVOX.w0, rad2deg(KST.w0)))

# ---------------- 5. mass + cost budget ----------------
# rev 2.1: airframe mass is the CAD mass_estimate (cad/cad_out_rev2/mass_estimate.md), no longer a guess
AIRFRAME = [("CAD airframe rev 2.1: LW-PLA hull+nacelle, cradle, tub, balsa wing/tail, film, hardware, bag", 1.821)]
parts.mass_g = parts.qty .* parts.unit_mass_g; parts.cost_usd = parts.qty .* parts.unit_price_usd
core = parts[parts.status .== "core", :]
msub = combine(groupby(core, :subsystem), :mass_g => sum => :mass_g)
m_el = sum(core.mass_g) / 1000; m_af = sum(last, AIRFRAME)
esay(@sprintf("MASS: electrical/propulsion (core BOM) %.2f kg + airframe ESTIMATE %.2f kg = %.2f kg vs 3.0 kg target -> %.2f kg for ballast/CG/margin (negative = over target)",
    m_el, m_af, m_el + m_af, 3.0 - m_el - m_af))
for r in eachrow(msub); esay(@sprintf("   %-11s %6.0f g", r.subsystem, r.mass_g)); end
for (n, m) in AIRFRAME; esay(@sprintf("   airframe: %-38s %4.0f g (estimate)", n, 1000m)); end
esay(@sprintf("COST: core BOM \$%.0f (ARK boards \$%.0f)", sum(core.cost_usd),
    sum(core.cost_usd[startswith.(core.id, Ref("fc")) .| (core.id .∈ Ref(["esc4", "pab", "cannode", "gps"]))])))
for st in ("crawl", "walk", "run")
    d = parts[parts.status .== st, :]
    esay(@sprintf("   tier %-5s adds %5.0f g, \$%4.0f  (%s)", st, sum(d.mass_g), sum(d.cost_usd), join(d.id, ", ")))
end
CSV.write(joinpath(EOUT, "data", "bom.csv"), select(parts, :part, :qty, :unit_mass_g, :mass_g, :unit_price_usd, :cost_usd, :status, :subsystem, :url, :spec_source_notes))

# ---------------- 6. plots ----------------
# 5: power budget
"Stacked bar chart (no StatsPlots dependency)."
function stackbar(cats, mat, labs; kw...)
    p = plot(; kw...); x = collect(1:length(cats)); base = zeros(length(cats))
    for j in 1:size(mat, 2)
        bar!(p, x, base .+ mat[:, j], fillrange = copy(base), label = labs[j], bar_width = 0.6); base .+= mat[:, j]
    end
    plot!(p, xticks = (x, cats)); p
end
cruiseph = ["cruise (waves+gust)", "figure-8 turns", "low & fast 18 m/s"]
pbc = pb[in.(pb.phase, Ref(cruiseph)), :]
comp = ["tail motor", "servos (BEC)", "avionics"]
mat = hcat(pbc.tail_W, pbc.servo_W, pbc.avionics_W)
pa = stackbar(pbc.phase, mat, comp; ylabel = "battery power [W]",
                title = "Cruise-phase power budget (battery side)", legend = :topleft)
for (i, r) in enumerate(eachrow(pbc)); annotate!(pa, i, r.total_W + 4, text(@sprintf("%.0f W", r.total_W), 9)); end
ph2 = pb.phase; mat2 = hcat(pb.tail_W, pb.edf_W, pb.servo_W, pb.avionics_W) .* pb.dur_s ./ 3600
pb2 = stackbar(ph2, mat2, ["tail motor", "bow EDFs", "servos", "avionics"]; ylabel = "energy [Wh]",
                 title = @sprintf("Energy per mission phase (total %.1f Wh of %.1f Wh pack)", Ewh, 4 * 3.7 * BATT.Ah), xrotation = 15, legend = :topright)
savefig(plot(pa, pb2, layout = (2, 1), size = (950, 900), left_margin = 5Plots.mm, bottom_margin = 6Plots.mm), joinpath(EPL, "5_power_budget.png"))

# 6: mission time history
tm = bus.t ./ 60; ix = 1:5:length(tm)
function shade!(p)
    cols = Dict("EDF-assist takeoff" => :orange, "figure-8 turns" => :lightblue, "low & fast 18 m/s" => :pink, "landing" => :gray)
    for (ph, c) in cols
        m = findall(==(ph), bus.phase); isempty(m) && continue
        br = [1; findall(diff(m) .> 1) .+ 1]; en = [br[2:end] .- 1; length(m)]
        for (a, b) in zip(br, en); vspan!(p, [tm[m[a]], tm[m[b]]], color = c, alpha = 0.25, label = ""); end
    end
    p
end
q1 = shade!(plot(tm[ix], bus.Vbus[ix], lw = 1.5, label = "bus voltage", ylabel = "V", title = "Mission: 4S 3300 mAh, EDF-assist takeoff (orange), cruise, figure-8 (blue), low & fast (pink), landing (gray)", titlefontsize = 9))
plot!(q1, tm[ix], 4 .* ocv_cell.(bus.soc[ix]), ls = :dash, label = "open-circuit")
q2 = shade!(plot(tm[ix], bus.I[ix], lw = 1, label = "battery current", ylabel = "A", yscale = :log10, ylims = (1, 200)))
plot!(q2, tm[ix], max.(bus.Ibec[ix] .* 10, 1), lw = 1, label = "BEC servo current x10")
q3 = shade!(plot(tm[ix], 100bus.soc[ix], lw = 2, label = "SOC", ylabel = "%", ylims = (0, 100)))
hline!(q3, [20], ls = :dot, color = :red, label = "20 % reserve")
q4 = shade!(plot(tm[ix], bus.Ttail[ix], lw = 1, label = "tail thrust delivered (twin throttle loop; full power at takeoff)", ylabel = "N", xlabel = "t [min]"))
plot!(q4, tm[ix], bus.Tavail[ix], lw = 1.5, label = "tail thrust available at sagged bus")
plot!(q4, tm[ix], bus.Tedf[ix], lw = 1.5, label = "bow EDF thrust (2x)")
savefig(plot(q1, q2, q3, q4, layout = (4, 1), size = (1000, 1150)), joinpath(EPL, "6_mission_electrical.png"))

# 7: servo torque/rate demand vs capability
function envelope!(p, s, lab; c)
    tq = exp10.(range(log10(0.009KGFCM), log10(s.Ts), length = 80))
    plot!(p, tq ./ KGFCM, rad2deg.(s.w0 .* (1 .- tq ./ s.Ts)), lw = 2.5, color = c, label = lab)
end
r1 = plot(xlabel = "hinge torque [kgf.cm]", ylabel = "surface rate [deg/s]", title = "Servo demand (mission, twin) and 2x design loads vs servo capability at 7.2 V", titlefontsize = 10,
          legend = :topright, xscale = :log10, xlims = (0.01, 10), ylims = (0, 700))
envelope!(r1, SAVOX, "Savox SV-1250MGP envelope (elevators)"; c = :blue)
envelope!(r1, KST, "KST X10 Mini envelope (rudder, flaps, ailerons, outlets)"; c = :green)
mk = 1:7:size(M.tau, 1)
scatter!(r1, max.(abs.(M.tau[mk, 1]) ./ KGFCM, 0.011), rad2deg.(abs.(M.w[mk, 1])), ms = 1.5, msw = 0, color = :blue, alpha = 0.4, label = "elevator, whole mission (twin)")
scatter!(r1, max.(abs.(M.tau[mk, 3]) ./ KGFCM, 0.011), rad2deg.(abs.(M.w[mk, 3])), ms = 1.5, msw = 0, color = :orange, alpha = 0.4, label = "rudder")
scatter!(r1, max.(abs.(M.tau[mk, 4]) ./ KGFCM, 0.011), rad2deg.(abs.(M.w[mk, 4])), ms = 1.5, msw = 0, color = :purple, alpha = 0.4, label = "flap")
for (r, c) in zip(eachrow(st), (:blue, :orange, :purple, :red, :brown))
    scatter!(r1, [r.design_kgfcm], [10], m = :diamond, ms = 7, color = c, label = @sprintf("design 2x: %s (%.1fx margin)", r.surface, r.margin))
end
savefig(r1, joinpath(EPL, "7_servo_demand.png"))

# 8: mass budget (each core part + airframe estimate)
short(p) = (q = split(p, " (")[1]; length(q) > 44 ? q[1:44] : q)
names_m = vcat([@sprintf("%s x%d", short(r.part), r.qty) for r in eachrow(core)], ["airframe: " * n for n in first.(AIRFRAME)])
vals = vcat(core.mass_g, 1000 .* last.(AIRFRAME)); isel = vcat(trues(nrow(core)), falses(length(AIRFRAME)))
o = sortperm(vals); nn = length(vals)
b8 = plot(yticks = (1:nn, names_m[o]), xlabel = "mass [g]", ytickfontsize = 7, legend = false, ylims = (0.4, nn + 0.6),
          xlims = (0, 1.15maximum(vals)), size = (1100, 750), left_margin = 5Plots.mm, titlefontsize = 8,
          title = @sprintf("Mass budget: electrical %.2f kg (blue) + airframe estimate %.2f kg (tan) = %.2f kg of 3.00 kg (%.2f kg spare)",
                           m_el, m_af, m_el + m_af, 3.0 - m_el - m_af))
for (j, i) in enumerate(o)
    plot!(b8, Shape([0, vals[i], vals[i], 0], [j - 0.35, j - 0.35, j + 0.35, j + 0.35]), color = isel[i] ? :steelblue : :tan, lw = 0.5)
    annotate!(b8, vals[i] + 6, j, text(@sprintf("%.0f g", vals[i]), 7, :left))
end
savefig(b8, joinpath(EPL, "8_mass_budget.png"))

open(joinpath(EOUT, "results_electrical.txt"), "w") do io; write(io, String(take!(ER))); end
println("ELECTRICAL DONE")
