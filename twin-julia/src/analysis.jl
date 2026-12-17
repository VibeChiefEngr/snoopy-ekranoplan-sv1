# analysis.jl - trim, linearisation, simulation helpers, replay + refit (included by scripts)
using ModelingToolkit, OrdinaryDiffEq, LinearAlgebra, CSV, DataFrames, Random, Printf
using SymbolicIndexingInterface: setp, getu, parameter_values, variable_index
const C_ = OrlyonokTwin.CONST

"""trim(cfg; V, h_te, m, Cx0, X_cg, CLde, Cmde, Tmax) -> NamedTuple
Level flight (gamma = 0, alpha = theta). cfg 1 (wing alone, no elevator) trims with the CG
position as the unknown; cfg 2/3 trim with the elevator. Same formulas as GEAero."""
function trim(cfg; V = 15.0, h_te = 0.05, m = 3.161, Cx0 = 0.043, X_cg = 0.520, CLde = 0.744, Cmde = -1.88,
              Tmax = 12.0, kge = 1.0, dz = 0.301, d_te = 0.1645)
    c, S, ρ, g = C_.MAC, C_.S, C_.rho, C_.g
    qS = 0.5ρ * V^2 * S
    function F(v)
        θ, de, T = v
        α = θ
        X = cfg == 1 ? de : X_cg                     # cfg 1: 2nd unknown is the CG position
        dele = cfg == 1 ? 0.0 : de
        hb = h_te / c
        CLw = ge_lookup(cfg, 1, hb, α, kge)
        CL = CLw + (cfg == 1 ? 0.0 : CLde) * dele
        CD = Cx0 + ge_lookup(cfg, 2, hb, α, kge)
        Cm = ge_lookup(cfg, 3, hb, α, kge) + X * CLw + (cfg == 1 ? 0.0 : Cmde) * dele - T * dz / (qS * c)   # thrust line above the CG
        L, Dr = qS * CL, qS * CD
        [T - Dr * cos(α) + L * sin(α) - m * g * sin(θ),
         L * cos(α) + Dr * sin(α) - m * g * cos(θ),
         Cm]
    end
    v = [0.08, cfg == 1 ? 0.3 : 0.0, 2.5]
    for it in 1:60                                    # Newton with FD Jacobian
        f = F(v); J = zeros(3, 3)
        for k in 1:3
            dv = zeros(3); dv[k] = 1e-6; J[:, k] = (F(v .+ dv) .- f) ./ 1e-6
        end
        v = v .- J \ f
        norm(f) < 1e-11 && break
    end
    θ, x2, T = v
    hb = h_te / c
    CL = ge_lookup(cfg, 1, hb, θ, kge) + (cfg == 1 ? 0.0 : CLde * x2)
    CD = Cx0 + ge_lookup(cfg, 2, hb, θ, kge)
    (theta = θ, de = cfg == 1 ? 0.0 : x2, X_cg = cfg == 1 ? x2 : X_cg, T = T, thr = T / Tmax,
     CL = CL, CD = CD, LD = CL / CD, z = h_te + d_te * sin(θ), V = V, resid = norm(F(v)))
end

"Irodov centres from the tables at (h, alpha): X aft of MAC LE in MAC; SSM = X_th - X_h (>0 stable)."
function irodov_from_tables(cfg, hb, α; X_cg = 0.0)
    dh = 0.05hb; da = deg2rad(0.25)
    CLh = (ge_lookup(cfg, 1, hb + dh, α, 1.0) - ge_lookup(cfg, 1, hb - dh, α, 1.0)) / 2dh
    Cmh = (ge_lookup(cfg, 3, hb + dh, α, 1.0) - ge_lookup(cfg, 3, hb - dh, α, 1.0)) / 2dh
    CLa = (ge_lookup(cfg, 1, hb, α + da, 1.0) - ge_lookup(cfg, 1, hb, α - da, 1.0)) / 2da
    Cma = (ge_lookup(cfg, 3, hb, α + da, 1.0) - ge_lookup(cfg, 3, hb, α - da, 1.0)) / 2da
    Xth, Xh = -Cma / CLa, -Cmh / CLh
    (X_th = Xth, X_h = Xh, SSM = Xth - Xh, CL_h = CLh, CL_a = CLa)
end

"Set up an ODEProblem from a trim point. Extra parameter pairs in `pars`."
function make_problem(sys, tr; tspan = (0.0, 10.0), openloop = false, pars = Pair[], dz = 0.0, cfg = 2)
    th = tr.theta
    u0 = [sys.body.x => 0.0, sys.body.z => tr.z + dz, sys.body.theta => th,
          sys.body.u => tr.V * cos(th), sys.body.w => -tr.V * sin(th), sys.body.q => 0.0,
          sys.prop.T => tr.T, sys.elev.de => tr.de,
          sys.ctrl.Ih => 0.0, sys.ctrl.Ith => 0.0, sys.ctrl.Iv => 0.0]
    p = [sys.aero.cfg => cfg, sys.aero.X_cg => tr.X_cg,
         sys.ctrl.th_trim => th, sys.ctrl.de_trim => tr.de, sys.ctrl.thr_trim => tr.thr,
         sys.ctrl.h_cmd0 => 0.05, sys.ctrl.V_ref => tr.V, sys.ctrl.openloop => (openloop ? 1.0 : 0.0)]
    if cfg == 1   # wing alone: no tail -> no elevator power, small wing-only pitch damping
        append!(p, [sys.aero.CLde => 0.0, sys.aero.Cmde => 0.0, sys.aero.Cmq => -1.0])
    end
    d = Dict{Any,Any}()
    for (k, v) in vcat(u0, p, pars); d[k] = v; end      # later entries override
    ODEProblem(sys, collect(d), tspan)
end

"""Grid-search the height-hold gains for closed-loop damping (all Re<0, min zeta >= zmin),
then pick the fastest slowest-pole. Returns (gains::Vector{Pair}, table)."""
function tune_gains(sys, tr; zmin = 0.25)
    prob = make_problem(sys, tr)
    names = [sys.ctrl.Kp_h, sys.ctrl.Kd_h, sys.ctrl.Ki_h, sys.ctrl.Kp_th, sys.ctrl.Kd_th, sys.ctrl.Ki_th]
    set! = setp(prob, names)
    best = nothing; bestscore = -Inf; n = 0
    # (region found by a wider exploratory search: the GE pitch-heave mode needs strong pitch-rate damping)
    for Kp_h in (0.6, 1.0, 1.5), Kd_h in (0.1, 0.2), Ki_h in (0.15, 0.3),
        Kp_th in (0.2, 0.5), Kd_th in (0.8, 1.2, 1.6), Ki_th in (0.3,)
        g = [Kp_h, Kd_h, Ki_h, Kp_th, Kd_th, Ki_th]
        set!(prob, g); ev, _ = eigs_at(prob); n += 1
        ev = filter(x -> abs(x) > 1e-6, ev)
        maximum(real, ev) < 0 || continue
        osc = filter(x -> abs(imag(x)) > 1e-6, ev)
        zm = isempty(osc) ? 1.0 : minimum(x -> -real(x) / abs(x), osc)
        zm >= zmin || continue
        slow = minimum(x -> -real(x), ev)          # slowest decay rate [1/s]
        score = min(slow, 1.5) + 0.5zm             # cap: don't chase speed past ~0.7 s time constant
        if score > bestscore; bestscore = score; best = (g, zm, slow); end
    end
    best === nothing && error("no gain set met the damping target")
    g, zm, slow = best
    (Pair.(names, g), zm, slow, n)
end

"Numerical Jacobian of the compiled ODE RHS at the initial state -> eigenvalues."
function eigs_at(prob)
    f = prob.f; u = copy(prob.u0); p = prob.p; n = length(u)
    du0 = similar(u); f(du0, u, p, 0.0)
    J = zeros(n, n)
    for k in 1:n
        h = 1e-6 * max(1.0, abs(u[k])); up = copy(u); up[k] += h; um = copy(u); um[k] -= h
        d1 = similar(u); d2 = similar(u); f(d1, up, p, 0.0); f(d2, um, p, 0.0)
        J[:, k] = (d1 - d2) / 2h
    end
    eigvals(J), du0
end

function modes_table(ev)
    out = String[]
    for λ in sort(ev, by = x -> (real(x), abs(imag(x))), rev = true)
        abs(λ) < 1e-6 && (push!(out, @sprintf("  %9.4f%+9.4fi   (neutral: track position x / unused integrator)", real(λ), imag(λ))); continue)
        imag(λ) < -1e-9 && continue
        if abs(imag(λ)) > 1e-9
            ωn = abs(λ); ζ = -real(λ) / ωn
            push!(out, @sprintf("  %9.3f%+9.3fi   wn=%6.2f rad/s (%.2f Hz)  zeta=%6.3f", real(λ), imag(λ), ωn, ωn / 2pi, ζ))
        else
            push!(out, @sprintf("  %9.3f            tau=%7.3f s %s", real(λ), -1 / real(λ), real(λ) > 0 ? "<-- UNSTABLE (divergent)" : ""))
        end
    end
    out
end

"Record a 'flight log' from a solution (what the autopilot would log)."
function make_log(sol, sys; dt = 0.02, noise = (h = 0.002, th = deg2rad(0.3), V = 0.2), rng = MersenneTwister(1))
    tt = collect(sol.t[1]:dt:sol.t[end])
    h = sol(tt, idxs = sys.ctrl.h_meas).u; th = sol(tt, idxs = sys.body.theta).u
    V = sol(tt, idxs = sys.aero.V).u; thr = sol(tt, idxs = sys.prop.thr.u).u
    de = sol(tt, idxs = sys.elev.cmd.u).u
    DataFrame(time = tt, h_rangefinder = h .+ noise.h .* randn(rng, length(tt)),
              pitch = th .+ noise.th .* randn(rng, length(tt)),
              airspeed = V .+ noise.V .* randn(rng, length(tt)), throttle = thr, elevator = de)
end

"Run the model open-loop on logged inputs; return solution and residuals vs the log."
function replay(sys, tr, log::DataFrame; pars = Pair[], cfg = 2)
    OrlyonokTwin.set_replay!(log.time, log.elevator, log.throttle)
    prob = make_problem(sys, tr; tspan = (log.time[1], log.time[end]), openloop = true, pars = pars, cfg = cfg)
    sol = solve(prob, Tsit5(); saveat = log.time, reltol = 1e-7, abstol = 1e-9)
    h = sol[sys.ctrl.h_meas]; th = sol[sys.body.theta]; V = sol[sys.aero.V]
    res = (h = h .- log.h_rangefinder, th = th .- log.pitch, V = V .- log.airspeed)
    sol, res, prob
end

"Weighted residual cost: normalised by the sensor noise levels."
cost(res; s = (h = 0.002, th = deg2rad(0.3), V = 0.2)) =
    sum(abs2, res.h ./ s.h) + sum(abs2, res.th ./ s.th) + sum(abs2, res.V ./ s.V)
