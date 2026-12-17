# experiments.jl - everything after model build (included by scripts/run_all.jl)
OUT = joinpath(@__DIR__, ".."); PL = joinpath(OUT, "plots"); mkpath(PL)
R = IOBuffer(); say(s...) = (println(s...); println(R, s...))
default(size = (900, 600), dpi = 120, legend = :best, framestyle = :box)
say("unknowns after mtkcompile: ", length(unknowns(sys)), " -> ", unknowns(sys))

# ---------------- 1. trim ----------------
trWT = trim(2; V = 15.0, h_te = 0.05)
trW = trim(1; V = 15.0, h_te = 0.05)
trEP = trim(3; V = 15.0, h_te = 0.05)
for (n, tr) in (("wing+T-tail (WT)", trWT), ("wing+floats+T-tail (WEPT)", trEP), ("wing alone (W)", trW))
    say(@sprintf("TRIM %-26s V=%.1f m/s h_TE=50 mm: theta=alpha=%.2f deg  elevator=%+.2f deg  X_cg=%.3f MAC  T=%.2f N (throttle %.2f)  CL=%.3f  CD=%.4f  L/D=%.1f  z_cg=%.1f mm  resid=%.1e",
        n, tr.V, rad2deg(tr.theta), rad2deg(tr.de), tr.X_cg, tr.T, tr.thr, tr.CL, tr.CD, tr.LD, 1000tr.z, tr.resid))
end
# trim check in the MTK model: derivatives at t=0 open loop
OrlyonokTwin.set_replay!([0.0, 100.0], fill(trWT.de, 2), fill(trWT.thr, 2))
pOL = make_problem(sys, trWT; openloop = true)
evWT, du0 = eigs_at(pOL)
ix = findfirst(u -> occursin("port₊x(", string(u)) || occursin("body₊x(", string(u)), unknowns(sys))
say("MTK RHS at trim, open loop (all but dx/dt = V should be ~0): max|du| = ",
    @sprintf("%.2e", maximum(abs, du0[setdiff(1:length(du0), [ix])])), @sprintf("  (dx/dt = %.3f m/s)", du0[ix]))

# ---------------- 2. stability: tables (Irodov) vs eigenvalues ----------------
for (n, cfg, tr) in (("WT", 2, trWT), ("W", 1, trW), ("WEPT", 3, trEP))
    ir = irodov_from_tables(cfg, 0.05 / C_.MAC, tr.theta)
    say(@sprintf("IRODOV from tables %-4s h=0.153 MAC alpha=%.1f deg: X_theta=%.3f X_h=%.3f SSM=%+.3f MAC  CL_h=%.2f",
        n, rad2deg(tr.theta), ir.X_th, ir.X_h, ir.SSM, ir.CL_h))
end
say("Python ge-vlm (h=0.15, theta=4): W SSM -0.079, W+T +0.332, W+EP0.025+T +0.309")
say("OPEN-LOOP eigenvalues, wing + T-tail (fixed elevator/throttle):"); foreach(say, modes_table(evWT))
OrlyonokTwin.set_replay!([0.0, 100.0], zeros(2), fill(trW.thr, 2))
pW = make_problem(sys, trW; openloop = true, cfg = 1)
evW, duW = eigs_at(pW)
say("OPEN-LOOP eigenvalues, wing alone (CG at its trim point ", @sprintf("%.3f", trW.X_cg), " MAC):"); foreach(say, modes_table(evW))
say("CLOSED-LOOP with the HeightHold default gains (set to the tuned values below; the original hand-picked first guess was unstable, 1.83 Hz zeta -0.20):"); foreach(say, modes_table(eigs_at(make_problem(sys, trWT))[1]))
GAINS, zt, slow, ntried = tune_gains(sys, trWT)
say(@sprintf("GAIN GRID SEARCH: %d sets tried; chosen min zeta %.2f, slowest pole %.2f 1/s:", ntried, zt, slow))
foreach(gp -> say("   ", gp[1], " = ", gp[2]), GAINS)
pCL = make_problem(sys, trWT; pars = GAINS)
evCL, _ = eigs_at(pCL)
say("CLOSED-LOOP eigenvalues, wing + T-tail + height hold:"); foreach(say, modes_table(evCL))
# CG sweep: wing alone cannot be fixed by the CG (Irodov); report max real eigenvalue vs X_cg
say("Wing alone, CG sweep (max Re(eig), fixed controls, re-trimmed thrust):")
for X in (0.15, 0.22, 0.28, 0.35, 0.45)
    pp = make_problem(sys, trW; openloop = true, cfg = 1, pars = [sys.aero.X_cg => X])
    ev, _ = eigs_at(pp); say(@sprintf("   X_cg=%.2f  max Re = %+.3f 1/s", X, maximum(real, ev)))
end

# ---------------- 3. open-loop divergence demo ----------------
solWo = solve(remake(pOL; u0 = pOL.u0), Tsit5(); saveat = 0.01, tspan = (0.0, 6.0))
pOLd = make_problem(sys, trWT; openloop = true, dz = 0.005, tspan = (0.0, 6.0))
OrlyonokTwin.set_replay!([0.0, 100.0], fill(trWT.de, 2), fill(trWT.thr, 2))
s_WT = solve(pOLd, Tsit5(); saveat = 0.01)
OrlyonokTwin.set_replay!([0.0, 100.0], zeros(2), fill(trW.thr, 2))
pWd = make_problem(sys, trW; openloop = true, cfg = 1, dz = 0.005, tspan = (0.0, 6.0))
s_W = solve(pWd, Tsit5(); saveat = 0.01)
p1 = plot(s_WT.t, 1000s_WT[sys.ctrl.h_meas], lw = 2, label = "wing + T-tail", ylabel = "TE height [mm]",
          title = "Open loop, fixed controls, +5 mm height upset from trim (50 mm, 15 m/s)")
kW = something(findfirst(<(-0.005), s_W[sys.ctrl.h_meas]), length(s_W.t)); tW = s_W.t[1:kW]
plot!(p1, tW, 1000s_W[sys.ctrl.h_meas][1:kW], lw = 2, label = @sprintf("wing alone (CG at its trim point): hits water at t=%.2f s", tW[end]))
hline!(p1, [0], color = :black, label = "water"); ylims!(p1, -20, 200)
p2 = plot(s_WT.t, rad2deg.(s_WT[sys.body.theta]), lw = 2, label = "wing + T-tail", ylabel = "pitch [deg]", xlabel = "t [s]")
plot!(p2, tW, rad2deg.(s_W[sys.body.theta][1:kW]), lw = 2, label = "wing alone"); ylims!(p2, -10, 25)
savefig(plot(p1, p2, layout = (2, 1), size = (900, 700)), joinpath(PL, "1_open_loop_stability.png"))
say(@sprintf("open loop, +5 mm upset: WT after 6 s h=%.1f mm theta=%.2f deg (trim 50 mm, %.2f deg) | wing alone reaches the water (h<-5 mm) at t=%.2f s, theta there %.1f deg",
    1000s_WT[sys.ctrl.h_meas][end], rad2deg(s_WT[sys.body.theta][end]), rad2deg(trWT.theta), tW[end], rad2deg(s_W[sys.body.theta][kW])))

# ---------------- 4. closed-loop responses ----------------
function cl(pars; tspan = (0.0, 8.0))
    solve(make_problem(sys, trWT; tspan = tspan, pars = vcat(GAINS, pars)), Tsit5(); saveat = 0.005, reltol = 1e-7, abstol = 1e-9)
end
sStep = cl([sys.ctrl.h_step => 0.020, sys.ctrl.t_step => 1.0])
sGust = cl([sys.aero.gA => 1.0, sys.aero.gt0 => 1.0, sys.aero.gT => 0.4])
wavep(aero) = [sys.ctrl.sensor_wave => 1.0, sys.ctrl.wA => 0.010, sys.ctrl.wL => 6.0,
               sys.aero.wave_aero => aero, sys.aero.wA => 0.010, sys.aero.wL => 6.0]
sWave = cl(wavep(0.0)); sWave2 = cl(wavep(1.0))
function stepinfo(s, h0, h1, t0)
    h = s[sys.ctrl.h_meas]; tt = s.t
    i = findfirst(k -> tt[k] > t0 && abs(h[k] - h1) > 0.0 && (h[k] - h0) >= 0.9(h1 - h0), eachindex(tt))
    tr90 = i === nothing ? NaN : tt[i] - t0
    os = (maximum(h[tt .> t0]) - h1) / (h1 - h0) * 100
    j = findlast(k -> abs(h[k] - h1) > 0.02abs(h1 - h0), eachindex(tt)); ts = tt[j] - t0
    (tr90 = tr90, overshoot = os, tsettle = ts, umin = minimum(h))
end
si = stepinfo(sStep, 0.05, 0.07, 1.0)
say(@sprintf("HEIGHT STEP 50->70 mm: 90%% rise %.2f s, overshoot %.0f %%, 2%% settling %.2f s", si.tr90, si.overshoot, si.tsettle))
hg = sGust[sys.ctrl.h_meas]
say(@sprintf("GUST 1-cos 1.0 m/s up, 0.4 s: max h %.1f mm, min h %.1f mm, peak pitch dev %.2f deg, back within 2 mm by t=%.2f s",
    1000maximum(hg), 1000minimum(hg), rad2deg(maximum(abs, sGust[sys.body.theta] .- trWT.theta)),
    sGust.t[findlast(k -> abs(hg[k] - 0.05) > 0.002, eachindex(hg))]))
hw = sWave[sys.aero.h_te]; hw2 = sWave2[sys.aero.h_te]
say(@sprintf("WAVES +/-10 mm, 6 m (2.5 Hz encounter): sensor-only: true TE height %.1f..%.1f mm; aero also sees waves: local clearance %.1f..%.1f mm",
    1000minimum(hw[sWave.t .> 2]), 1000maximum(hw[sWave.t .> 2]), 1000minimum(hw2[sWave2.t .> 2] ), 1000maximum(hw2[sWave2.t .> 2])))

pa = plot(sStep.t, 1000sStep[sys.ctrl.h_meas], lw = 2, label = "height step 50->70 mm", ylabel = "TE height (rangefinder) [mm]",
          title = "Closed loop (height PID -> pitch, pitch PD -> elevator, airspeed PI -> throttle)")
plot!(pa, sGust.t, 1000sGust[sys.ctrl.h_meas], lw = 2, label = "1-cos gust 1.0 m/s up at t=1 s")
plot!(pa, sWave.t, 1000sWave[sys.aero.h_te], lw = 1.5, label = "true TE height over +/-10 mm waves (sensor sees waves)")
hline!(pa, [0], color = :black, label = ""); ylims!(pa, 0, 135)
pb = plot(sStep.t, rad2deg.(sStep[sys.body.theta]), lw = 2, label = "pitch, step", ylabel = "deg")
plot!(pb, sGust.t, rad2deg.(sGust[sys.body.theta]), lw = 2, label = "pitch, gust")
plot!(pb, sStep.t, rad2deg.(sStep[sys.elev.de]), lw = 1, ls = :dash, label = "elevator, step")
plot!(pb, sGust.t, rad2deg.(sGust[sys.elev.de]), lw = 1, ls = :dash, label = "elevator, gust")
pc = plot(sStep.t, sStep[sys.aero.V], lw = 2, label = "airspeed, step", ylabel = "m/s"); ylims!(pc, 14.7, 15.3)
plot!(pc, sGust.t, sGust[sys.aero.V], lw = 2, label = "airspeed, gust")
pd = plot(sStep.t, 100 .* sStep[sys.prop.thr.u], lw = 2, label = "throttle, step", ylabel = "throttle [%]", xlabel = "t [s]")
plot!(pd, sGust.t, 100 .* sGust[sys.prop.thr.u], lw = 2, label = "throttle, gust")
savefig(plot(pa, pb, pc, pd, layout = (4, 1), size = (950, 1150)), joinpath(PL, "2_closed_loop_step_gust_wave.png"))
pw = plot(sWave.t, 1000sWave[sys.ctrl.h_meas], label = "rangefinder (sees waves)", ylabel = "mm", xlabel = "t [s]",
          title = "Wavy surface +/-10 mm, 6 m wavelength at 15 m/s")
plot!(pw, sWave.t, 1000sWave[sys.aero.h_te], lw = 2, label = "true TE height above mean water")
plot!(pw, sWave2.t, 1000sWave2[sys.aero.h_te], lw = 2, label = "local clearance when aero also sees the waves")
hline!(pw, [0], color = :black, label = ""); savefig(pw, joinpath(PL, "3_wave_surface.png"))

# ---------------- 5. digital twin: synthetic flight, replay, refit ----------------
truth = [sys.aero.kge => 0.80, sys.aero.Cx0 => 0.045]
flight(extra) = solve(make_problem(sys, trWT; tspan = (0.0, 12.0),
        pars = vcat(GAINS, truth, [sys.ctrl.h_step => 0.015, sys.ctrl.t_step => 2.0], extra)), Tsit5(); reltol = 1e-8, abstol = 1e-10)
log = make_log(flight(Pair[]), sys)                                   # flight A: height step, calm air
logB = make_log(flight([sys.aero.gA => 1.0, sys.aero.gt0 => 6.0, sys.aero.gT => 0.4]), sys; rng = MersenneTwister(2))  # flight B: + gust
CSV.write(joinpath(OUT, "data", "synthetic_flight.csv"), log)
CSV.write(joinpath(OUT, "data", "synthetic_flight_gust.csv"), logB)
rms(v) = sqrt(sum(abs2, v) / length(v))
solN, resN, probN = replay(sys, trWT, log)
c0 = cost(resN)
say(@sprintf("REPLAY nominal (kge=1, Cx0=0.037) on synthetic flight A (truth kge=0.80, Cx0=0.045, noise 2 mm/0.3 deg/0.2 m/s): RMS h %.2f mm, pitch %.2f deg, V %.2f m/s, cost %.0f (noise floor ~%d)",
    1000rms(resN.h), rad2deg(rms(resN.th)), rms(resN.V), c0, 3nrow(log)))
setk = setp(probN, [sys.aero.kge, sys.aero.Cx0])
function obj(x, _)
    (0.3 <= x[1] <= 1.5 && 0.01 <= x[2] <= 0.08) || return 1e12   # box via penalty (Nelder-Mead is gradient-free)
    pr = remake(probN); setk(pr, x)
    s = solve(pr, Tsit5(); saveat = log.time, reltol = 1e-7, abstol = 1e-9)
    SciMLBase.successful_retcode(s) || return 1e12
    cost((h = s[sys.ctrl.h_meas] .- log.h_rangefinder, th = s[sys.body.theta] .- log.pitch, V = s[sys.aero.V] .- log.airspeed))
end
optf = OptimizationFunction(obj)
t0 = time()
optsol = solve(OptimizationProblem(optf, [1.0, 0.037], nothing), NelderMead(); maxiters = 600)
xr = optsol.u
say(@sprintf("REFIT (Nelder-Mead, %d iterations, %.1f s): kge = %.4f (truth 0.80, err %+.2f %%), Cx0 = %.5f (truth 0.045, err %+.2f %%), cost %.0f -> %.0f",
    optsol.stats.iterations, time() - t0, xr[1], 100(xr[1] / 0.8 - 1), xr[2], 100(xr[2] / 0.045 - 1), c0, optsol.objective))
solF, resF, _ = replay(sys, trWT, log; pars = [sys.aero.kge => xr[1], sys.aero.Cx0 => xr[2]])
say(@sprintf("REPLAY refit, flight A: RMS h %.2f mm, pitch %.2f deg, V %.2f m/s (= sensor noise 2 / 0.3 / 0.2)", 1000rms(resF.h), rad2deg(rms(resF.th)), rms(resF.V)))
solB, resB, _ = replay(sys, trWT, logB; pars = [sys.aero.kge => xr[1], sys.aero.Cx0 => xr[2]])
iB = argmax(abs.(resB.h))
say(@sprintf("ANOMALY demo, flight B (unlogged 1 m/s gust at t=6.0 s): refit twin residual peaks %.1f mm at t=%.2f s; RMS before gust %.2f mm",
    1000abs(resB.h[iB]), logB.time[iB], 1000rms(resB.h[logB.time .< 6.0])))
q1 = scatter(log.time, 1000log.h_rangefinder, ms = 1.5, msw = 0, color = :gray, label = "flight A log: rangefinder (truth kge 0.8, Cx0 0.045)",
             ylabel = "TE height [mm]", title = "Digital-twin replay: logged elevator + throttle -> open-loop model vs log")
plot!(q1, log.time, 1000solN[sys.ctrl.h_meas], lw = 2, label = "twin, nominal params (kge 1, Cx0 0.037)")
plot!(q1, log.time, 1000solF[sys.ctrl.h_meas], lw = 2, ls = :dash, label = @sprintf("twin, refit kge=%.3f Cx0=%.4f", xr[1], xr[2]))
q2 = scatter(log.time, log.airspeed, ms = 1.5, msw = 0, color = :gray, label = "flight A log: airspeed", ylabel = "m/s")
plot!(q2, log.time, solN[sys.aero.V], lw = 2, label = "twin nominal"); plot!(q2, log.time, solF[sys.aero.V], lw = 2, ls = :dash, label = "twin refit")
q3 = plot(logB.time, 1000resB.h, label = "flight B: h residual of the refit twin (gust not logged)", ylabel = "mm", xlabel = "t [s]", color = :red)
vline!(q3, [6.0], ls = :dot, color = :black, label = "gust")
savefig(plot(q1, q2, q3, layout = (3, 1), size = (950, 950)), joinpath(PL, "4_replay_refit.png"))

open(joinpath(OUT, "results.txt"), "w") do io; write(io, String(take!(R))); end
println("ALL DONE")
