# adaptive_height.jl - OFF-BY-DEFAULT wave/gust-adaptive cruise-height hook for the twin (phase "walk"/"run").
# h_cmd = clamp(max(h_floor, h_min_GE + k_w*Hs_pred + k_g*gust), h_floor, h_max), rate-limited, with hysteresis.
# Inputs (all estimates, 20 Hz): Hs from the forward camera (exp.-weighted variance of the surface elevation
# seen ahead, tau 15 s, + trend prediction 8 s ahead); gust level from the twin's residual vertical acceleration
# (measured accel minus twin prediction without gust, / lift sensitivity), decaying peak-hold tau 20 s.
using SymbolicIndexingInterface: variable_index

Base.@kwdef mutable struct HeightScheduler
    enabled::Bool = false                  # OFF by default: controller keeps h_cmd0
    h_floor::Float64 = 0.030; h_min_GE::Float64 = 0.050; h_max::Float64 = 0.100
    k_w::Float64 = 1.0                     # m of height per m of Hs
    k_g::Float64 = 0.015                   # m of height per m/s of gust level
    rate_up::Float64 = 0.010; rate_dn::Float64 = 0.004   # m/s command rate limits
    up_band::Float64 = 0.003; dn_band::Float64 = 0.008; dwell::Float64 = 10.0   # hysteresis
    tau_w::Float64 = 15.0; tau_pk::Float64 = 20.0; lead::Float64 = 8.0
    # state
    m::Float64 = 0.0; v::Float64 = 0.0; Hs::Float64 = 0.0; Hs_prev::Float64 = 0.0; sig_cam::Float64 = 0.002; trend::Float64 = 0.0
    gust::Float64 = 0.0; wlp::Float64 = 0.0; hcmd::Float64 = 0.05; t_below::Float64 = 0.0
    log::Vector{NamedTuple} = NamedTuple[]
end

"One scheduler tick (dt = 0.05 s): eta_v = surface elevation seen ahead [m], w_est = residual-derived vertical wind [m/s]."
function sched_update!(S::HeightScheduler, t, dt, eta_v, w_est)
    a = dt / S.tau_w
    S.m += a * (eta_v - S.m); S.v += a * ((eta_v - S.m)^2 - S.v); S.Hs = 4sqrt(max(S.v - S.sig_cam^2, 0.0))   # camera noise variance removed
    S.wlp += dt / 0.3 * (w_est - S.wlp)
    S.gust = max(abs(S.wlp), S.gust * exp(-dt / S.tau_pk))
    if round(Int, t / dt) % 20 == 0          # 1 Hz: trend + schedule
        S.trend += 0.1 * ((S.Hs - S.Hs_prev) - S.trend); S.Hs_prev = S.Hs
        Hp = S.Hs + max(S.trend, 0.0) * S.lead
        tgt = clamp(max(S.h_floor, S.h_min_GE + S.k_w * Hp + S.k_g * S.gust), S.h_floor, S.h_max)
        if tgt > S.hcmd + S.up_band
            S.hcmd = min(tgt, S.hcmd + S.rate_up); S.t_below = 0.0
        elseif tgt < S.hcmd - S.dn_band
            S.t_below += 1.0
            S.t_below >= S.dwell && (S.hcmd = max(tgt, S.hcmd - S.rate_dn))
        else
            S.t_below = 0.0
        end
        push!(S.log, (t = t, Hs = S.Hs, Hp = Hp, gust = S.gust, tgt = tgt, hcmd = S.hcmd))
    end
    S.hcmd
end

"""run_adaptive(sys, tr, S; wave_amp, wave_len, gust, T, Tmax) -> (sol, S)
One 1-cos gust (t0, amp [m/s], 0.4 s) over sinusoidal waves of amplitude `wave_amp` (Hs = 4*A/sqrt(2)).
The camera's forward surface elevation is the wave profile 1 m ahead + 2 mm noise; the gust estimate stands in for
the twin-residual estimator (true gust profile + 0.1 m/s noise) - replaced by the real residual on log replay.
`gust0` = turbulence level carried over from earlier legs (peak-hold state). With S.enabled=false it is the fixed-height baseline (h_cmd0 stays 50 mm)."""
function run_adaptive(sys, tr, S::HeightScheduler; gust0 = 0.0, wave_amp = 0.0, wave_len = 6.0, gust = (10.0, 1.0), T = 40.0, Tmax = 12.0, dt = 0.05)
    pars = [sys.prop.Tmax => Tmax, sys.ctrl.sensor_wave => 1.0, sys.ctrl.wA => wave_amp, sys.ctrl.wL => wave_len,
            sys.aero.wave_aero => 1.0, sys.aero.wA => wave_amp, sys.aero.wL => wave_len,
            sys.aero.gA => gust[2], sys.aero.gt0 => gust[1], sys.aero.gT => 0.4]
    prob = make_problem(sys, tr; tspan = (0.0, T), pars = pars)
    S.hcmd = 0.05; S.gust = gust0; rng = MersenneTwister(7)
    gprof(t) = (t0 = gust[1]; (t0 <= t <= t0 + 0.4) ? gust[2] * 0.5 * (1 - cos(2pi * (t - t0) / 0.4)) : 0.0)
    function tick!(integ)
        S.enabled || return
        t = integ.t; x = integ[sys.body.x]
        eta_v = wave_amp * sin(2pi * (x + 1.0) / wave_len) + 0.002 * randn(rng)
        integ.ps[sys.ctrl.h_cmd0] = sched_update!(S, t, dt, eta_v, gprof(t) + 0.1 * randn(rng))
    end
    cb = DiscreteCallback((u, t, i) -> abs(t / dt - round(t / dt)) < 1e-7, tick!; save_positions = (false, false))
    sol = solve(prob, Tsit5(); callback = cb, tstops = collect(0.0:dt:T), saveat = dt, reltol = 1e-7, abstol = 1e-9)
    sol, S
end
