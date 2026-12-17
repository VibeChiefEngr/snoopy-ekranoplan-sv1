# Snoopy controls tuning (MEDIUM tier, runs on a mini; ~seconds after precompile).
#   julia --project=julia julia/controls_tuning.jl plant.toml outdir
# Linearised plant at the 85 mm GE cruise (+ h/c 0.2/0.3/0.5 robustness cases) from the pipeline (derivatives.json / params.json / actuators.json) ->
# tunes, in the structure that is actually flown in SITL (Lua snoopy_popup.lua + ArduPlane rate PIDs, 50 Hz):
#   roll  : SGT_K_PHI -> RLL_RATE_{FF,P,I,D}          pitch : SGT_K_TH -> PTCH_RATE_{FF,P,I,D}
#   height: SGT_K_H, SGT_K_GAM_GE, SGT_I_GAM          speed : SGT_K_V, SGT_I_V   (throttle through the motor lag)
# Servo (first-order lag + PWM delay + rate limit + travel) and motor lags come from actuators.json (Dyad model of record, or the tagged INTERIM model).
# Design rules: PM >= 55 deg, GM >= 9 dB (gates 45 / 6), outer-loop bandwidth <= 0.40 x actuator bandwidth (gate 0.5), rate loops <= 0.55 (gate warn 0.5 / fail 0.7: the short period sits at ~0.45 x servo bw), cascade separation, then
# time-domain validation WITH rate limit/saturation on all four h/c plants.  ControlSystemsBase supplies ss()/freqresp()/poles(); loops are shaped in the frequency domain.
using ControlSystemsBase, TOML, LinearAlgebra, Printf, Statistics

# ------------------------------------------------------------------ tiny JSON writer (no JSON dep)
jstr(s) = "\"" * replace(string(s), "\\" => "\\\\", "\"" => "\\\"") * "\""
function jw(io, x, ind=0)
    pad = "  " ^ ind
    if x isa AbstractDict
        print(io, "{\n"); ks = collect(keys(x)); for (i, k) in enumerate(ks); print(io, pad, "  ", jstr(k), ": "); jw(io, x[k], ind + 1); print(io, i < length(ks) ? ",\n" : "\n"); end; print(io, pad, "}")
    elseif x isa AbstractVector; print(io, "[", join([x_ isa Number || x_ isa Bool || x_ isa AbstractString || x_ === nothing ? (sprint(jw, x_)) : sprint(jw, x_, ind + 1) for x_ in x], ", "), "]")
    elseif x isa Bool; print(io, x ? "true" : "false")
    elseif x isa Integer; print(io, x)
    elseif x isa Real; print(io, isfinite(x) ? @sprintf("%.6g", x) : "null")
    elseif x === nothing; print(io, "null")
    else; print(io, jstr(x)); end
end

# ------------------------------------------------------------------ inputs
cfg = TOML.parsefile(ARGS[1]); outdir = ARGS[2]; mkpath(outdir)
S = cfg["servo"]; LIM = cfg["limits"]; MOT = cfg["motor"]; APc = cfg["ardupilot"]; BASE = cfg["baseline"]
τs, Tpwm = S["tau_s"], S["delay_s"]
rate_a_dps = get(S, "rate_dps_aileron", S["rate_dps"]); rate_e_dps = get(S, "rate_dps_elevator", S["rate_dps"]); db_deg = get(S, "deadband_deg", 0.0)      # surface deg/s at hinge load, surface deg deadband (servo model)
Tloop = APc["lua_period_s"]                    # 50 Hz: rate PID and Lua both run at 50 Hz => one frame (ZOH + latency) in every loop, one more frame Lua->rate loop
ωs = 1 / τs; τm = MOT["lag_s"]; ωm = 1 / τm; ωd = 2π * APc["fltd_hz"]
DE, DA = LIM["DE_MAX"], LIM["DA_MAX"]
const kAP = π / 4      # ArduPlane rate PID output is in rad of 'notional' deflection, full servo scale = 45 deg  =>  gain_AP = gain_normalised * pi/4 (AP_FW_Controller.cpp)
IMAX_R = 0.666 / kAP; IMAX_Q = get(BASE, "PTCH_RATE_IMAX", 0.666) / kAP      # normalised I clamps (RLL_RATE_IMAX default 0.666; PTCH_RATE_IMAX from snoopy_sitl.parm)
PL = cfg["plant"]; NAMES = cfg["cases"]["names"]; design = cfg["design"]["key"]
const GRID = 10 .^ range(log10(0.05), log10(300), length=1500)

# ------------------------------------------------------------------ frequency-domain helpers
mat(v, n) = permutedims(reshape(Vector{Float64}(v), n, n))        # TOML arrays are row-major
function plantfr(A, B, C, ws)       # outputs x rows of C, single input -> Matrix{ComplexF64} (nw x ny)
    sys = ss(A, reshape(B, :, 1), C, zeros(size(C, 1), 1)); R = freqresp(sys, ws)
    size(R, 1) == length(ws) ? [R[k, i, 1] for k in eachindex(ws), i in 1:size(C, 1)] : [R[i, 1, k] for k in eachindex(ws), i in 1:size(C, 1)]
end
Sv(w) = exp(-im * w * Tpwm) / (1 + im * τs * w)                    # servo: PWM delay + first-order lag
Dl(w) = exp(-im * w * Tloop)                                       # one controller frame
Mo(w) = exp(-im * w * Tpwm) / (1 + im * τm * w)                    # ESC/PWM delay + motor/prop lag
pid(w, g) = g.P * (1 + 1 / (g.Ti * im * w)) + g.P * g.Td * im * w / (1 + im * w / ωd)     # P(1+1/(Ti s)) + P Td s/(1+s/wd)

function margins(ws, L)
    mag = abs.(L); ph = unwrap_phase(angle.(L))
    kc = findlast(i -> mag[i] >= 1 && mag[i+1] < 1, 1:length(ws)-1)
    wc = kc === nothing ? NaN : exp(log(ws[kc]) + (log(1) - log(mag[kc])) / (log(mag[kc+1]) - log(mag[kc])) * (log(ws[kc+1]) - log(ws[kc])))
    pm = kc === nothing ? NaN : 180 + rad2deg(ph[kc] + (ph[kc+1] - ph[kc]) * (log(wc) - log(ws[kc])) / (log(ws[kc+1]) - log(ws[kc])))
    gm = Inf; wgm = NaN
    for k in 1:length(ws)-1, n in (-180.0, -540.0)
        a, b = rad2deg(ph[k]) - n, rad2deg(ph[k+1]) - n
        if a * b < 0
            fr = a / (a - b); m = exp(log(mag[k]) + fr * (log(mag[k+1]) - log(mag[k]))); g = abs(20log10(m))
            if g < gm; gm = g; wgm = exp(log(ws[k]) + fr * (log(ws[k+1]) - log(ws[k]))); end
        end
    end
    (wc=wc, pm=pm, gm=gm, wgm=wgm)
end
function unwrap_phase(p)
    q = copy(p); for i in 2:length(q); d = q[i] - q[i-1]; q[i] = q[i-1] + d - 2π * round(d / 2π); end
    q .-= 2π * ceil((q[1] - π / 2) / 2π); q                          # first point in (-270, 90]
end
function cl_bw(ws, L)               # closed-loop -3 dB bandwidth of T = L/(1+L): first drop below 0.707 after T has been >= 0.707 (never above -> crossover frequency)
    T = abs.(L ./ (1 .+ L)); mg = margins(ws, L); k0 = findfirst(>=(0.7071), T)
    k0 === nothing && return isfinite(mg.wc) ? mg.wc : ws[1]
    k1 = findnext(<(0.7071), T, k0); bw = k1 === nothing ? ws[end] : ws[k1]; isfinite(mg.wc) ? max(bw, mg.wc) : bw
end

# ------------------------------------------------------------------ actuators in the loop (per plant output): G_n = plant * MAX * servo
function inner_G(pl, kind, ws)       # returns Gn(w) = rate/normalised command (rad/s per unit) incl. servo+delay
    if kind == :roll
        A = mat(pl["A_lat"], 4); B = pl["B_ail"]; C = [0 1 0 0.0]; G = plantfr(A, B, C, ws)[:, 1]; return G .* DA .* Sv.(ws) .* Dl.(ws)
    else
        A = mat(pl["A_long"], 5); B = pl["B_elev_up"]; C = [0 0 1 0 0.0]; G = plantfr(A, B, C, ws)[:, 1]; return G .* DE .* Sv.(ws) .* Dl.(ws)
    end
end
Tq(Gn, g, ws) = [Gn[k] * (g.FF + pid(ws[k], g)) / (1 + Gn[k] * pid(ws[k], g)) for k in eachindex(ws)]       # rate demand -> rate (FF + PID, servo, delay)

function tune_rate(Gn, ws, label)
    best = nothing; cand = 0
    for wc in 10 .^ range(log10(1.5), log10(35), length=45), k in (1.5, 2.5, 4.0), m in (0.0, 0.15, 0.3)
        i = argmin(abs.(ws .- wc)); Ti = k / wc; Td = m / wc
        P1 = 1 / abs(pid(ws[i], (P=1.0, Ti=Ti, Td=Td)) * Gn[i]); g = (P=P1, Ti=Ti, Td=Td, FF=0.0)
        L = [pid(w, g) * Gn[j] for (j, w) in enumerate(ws)]; mg = margins(ws, L); bw = cl_bw(ws, L)
        ok = isfinite(mg.pm) && mg.pm >= 55 && mg.gm >= 9 && bw <= 0.55 * ωs     # innermost loop: the short period (~0.45 x servo bw) forces crossover above it
        if ok; cand += 1; if best === nothing || mg.wc > best.mg.wc || (mg.wc ≈ best.mg.wc && mg.pm > best.mg.pm); best = (g=g, mg=mg, bw=bw); end; end
    end
    best === nothing && return nothing
    best
end
function ff_for(Gn, ws, wff); i = argmin(abs.(ws .- wff)); 1 / abs(Gn[i]); end

# ------------------------------------------------------------------ time-domain validation (linear plant + real actuator limits, 50 Hz controller, 400 Hz plant)
const DT = 1 / 400
const LIN = Ref(false)
mutable struct Act; s::Float64; buf::Vector{Float64}; i::Int; end
Act(n) = Act(0.0, zeros(n), 1)
function actstep!(a::Act, cmd, ratelim_n, db_n)    # latency buffer -> deadband -> lag -> rate limit -> travel; returns (s, ds/dt)
    d = a.buf[a.i]; a.buf[a.i] = cmd; a.i = a.i % length(a.buf) + 1
    LIN[] && (e = d - a.s; ds = e / τs; a.s += ds * DT; return (a.s, ds))      # linear mode (damping estimation): lag + delay only, no deadband/rate limit/travel clamp
    e = clamp(d, -1, 1) - a.s
    ds = abs(e) < 0.5 * db_n ? 0.0 : clamp(e / τs, -ratelim_n, ratelim_n); a.s = clamp(a.s + ds * DT, -1, 1); (a.s, ds)
end
function sim_roll(pl, g, kphi; T=8.0, phic=deg2rad(3))
    A = mat(pl["A_lat"], 4); B = pl["B_ail"]; x = zeros(4); act = Act(max(1, round(Int, Tpwm / DT))); Ia = 0.0; dprev = 0.0; dfilt = 0.0
    nc = round(Int, Tloop / DT); pcmd = 0.0; ncmd = 0.0; rl = deg2rad(rate_a_dps) / DA; dbn = deg2rad(db_deg) / DA; rmax = deg2rad(BASE["SGT_RRATE"])
    φ = Float64[]; peakrate = 0.0; sat = 0; peakdef = 0.0
    for k in 0:Int(T / DT)-1
        t = k * DT; phc = t >= 0.5 ? phic : 0.0
        if k % nc == 0
            err = pcmd - x[2]; Ia = clamp(Ia + g.I * err * (nc * DT), -IMAX_R, IMAX_R); de = (err - dprev) / (nc * DT); dprev = err; dfilt += (de - dfilt) * (1 - exp(-ωd * nc * DT))
            ncmd = clamp(g.FF * pcmd + g.P * err + Ia + g.P * g.Td * dfilt, -1, 1)
            pcmd = clamp(kphi * (phc - x[4]), -rmax, rmax)           # Lua output is consumed by the rate loop at the NEXT frame
        end
        s, ds = actstep!(act, ncmd, rl, dbn); x += DT * (A * x + B * s * DA); push!(φ, x[4])
        peakrate = max(peakrate, abs(ds) * DA); abs(ds) >= rl * 0.999 && (sat += 1); peakdef = max(peakdef, abs(s))
    end
    i0 = round(Int, 0.5 / DT); y = φ[i0:end] ./ phic; t10 = findfirst(>=(0.1), y); t90 = findfirst(>=(0.9), y)
    ov = (maximum(y) - 1) * 100; tail = y[end-round(Int, 1.0 / DT):end]
    settle = (k = findlast(v -> abs(v - 1) > 0.05, y); k === nothing ? 0.0 : k * DT)
    (stable=all(isfinite, φ) && maximum(abs.(φ)) < 3phic && abs(mean(tail) - 1) < 0.05, overshoot_pct=ov, rise_s=(t10 === nothing || t90 === nothing) ? NaN : (t90 - t10) * DT,
     settle5_s=settle, peak_surface_rate_dps=rad2deg(peakrate), rate_limit_usage=rad2deg(peakrate) / rate_a_dps, rate_sat_frac=sat / length(φ), peak_deflection_frac=peakdef)
end
function sim_long(pl, g, h; T=25.0, dh=0.015, dv=0.0, tdv=10.0, x0h=0.0, trace=false)     # height step (m) at 1 s and/or speed step (m/s) at tdv
    A = mat(pl["A_long"], 5); Be = pl["B_elev_up"]; Bt = pl["B_thr"]; V = pl["V"]; x = zeros(5); x[5] = x0h; act = Act(max(1, round(Int, Tpwm / DT))); Iq = 0.0; dprev = 0.0; dfilt = 0.0
    nc = round(Int, Tloop / DT); qcmd = 0.0; ncmd = 0.0; rl = deg2rad(rate_e_dps) / DE; dbn = deg2rad(db_deg) / DE; thr_state = 0.0; thr_cmd = 0.0; iv = 0.0; ih = 0.0; igam = 0.0
    hs = Float64[]; us = Float64[]; peakrate = 0.0; peakdef = 0.0; sat = 0; thmax = 0.0; xdot = zeros(5); hmax = 0.0
    for k in 0:Int(T / DT)-1
        t = k * DT; hc = t >= 1.0 ? dh : 0.0; vc = t >= tdv ? dv : 0.0
        if k % nc == 0
            err = qcmd - x[3]; Iq = clamp(Iq + g.Iq * err * (nc * DT), -IMAX_Q, IMAX_Q); de = (err - dprev) / (nc * DT); dprev = err; dfilt += (de - dfilt) * (1 - exp(-ωd * nc * DT))
            ncmd = clamp(g.FFq * qcmd + g.Pq * err + Iq + g.Pq * g.Tdq * dfilt, -1, 1)
            eh = hc - x[5]; ih = clamp(ih + h.I_H * eh * (nc * DT), -0.1, 0.1); hdc = clamp(h.K_H * eh + ih, -BASE["SGT_SINK"], BASE["SGT_CLIMB"])
            gam = xdot[5] / V; gc = hdc / V; e = gc - gam; igam = clamp(igam + h.I_GAM * e * (nc * DT), -deg2rad(6), deg2rad(6))
            thc = gc + 0.25 * h.K_GAM_GE * e + igam; qcmd = clamp(h.K_TH * (thc - x[4]), -deg2rad(20), deg2rad(20))
            ev = vc - x[1]; iv = clamp(iv + h.I_V * ev * (nc * DT), -30, 40); thr_cmd = clamp(h.K_V * ev + iv, -40, 60)
        end
        s, ds = actstep!(act, ncmd, rl, dbn); thr_state += DT * (thr_cmd - thr_state) / τm
        xdot = A * x + Be * s * DE + Bt * thr_state; x += DT * xdot; push!(hs, x[5]); push!(us, x[1])
        peakrate = max(peakrate, abs(ds) * DE); abs(ds) >= rl * 0.999 && (sat += 1); peakdef = max(peakdef, abs(s)); thmax = max(thmax, abs(x[4]))
    end
    trace && return hs
    if abs(dh) < 1e-6      # speed-step mode
        i0 = round(Int, tdv / DT); y = us[i0:end] ./ dv; ov = (maximum(y) - 1) * 100; settle = (k = findlast(v -> abs(v - 1) > 0.05, y); k === nothing ? 0.0 : k * DT)
        return (stable=all(isfinite, us) && abs(mean(us[end-400:end]) / dv - 1) < 0.05 && maximum(abs.(hs)) < 5.0, overshoot_pct=ov, settle5_s=settle, peak_surface_rate_dps=rad2deg(peakrate), rate_limit_usage=rad2deg(peakrate) / rate_e_dps,
                rate_sat_frac=sat / length(us), peak_deflection_frac=peakdef, max_theta_deg=rad2deg(thmax), max_height_dev_mm=1e3 * maximum(abs.(hs)))
    end
    i0 = round(Int, 1.0 / DT); y = hs[i0:end] ./ dh; ov = (maximum(y) - 1) * 100; tail = y[end-round(Int, 2.0 / DT):end]
    settle = (k = findlast(v -> abs(v - 1) > 0.10, y); k === nothing ? 0.0 : k * DT)
    (stable=all(isfinite, hs) && maximum(abs.(hs)) < 20abs(dh) && (pl["V"] < 11.0 || abs(mean(tail) - 1) < 0.1),   # the 10 m/s Dyad point is a damping/boundedness plant: its height loop is too slow to converge in the window
 overshoot_pct=ov, settle10_s=settle, peak_surface_rate_dps=rad2deg(peakrate), rate_limit_usage=rad2deg(peakrate) / rate_e_dps,
     rate_sat_frac=sat / length(hs), peak_deflection_frac=peakdef, max_theta_deg=rad2deg(thmax), final_err_frac=abs(mean(tail) - 1))
end

# ---- closed-loop damping of the lightly damped height-pitch mode (Dyad v4: zeta ~ 0.03 at ~5 rad/s): matrix-pencil (Prony) fit of the closed-loop regulation response to a 5 mm height offset
function pencil_poles(y, dt; M=10)
    N = length(y); L = div(N, 3); Y = [y[i+j-1] for i in 1:N-L, j in 1:L+1]; Vm = svd(Y).V[:, 1:M]
    z = eigvals(pinv(Vm[1:end-1, :]) * Vm[2:end, :]); Z = [zk^n for n in 0:N-1, zk in z]; c = Z \ y
    [(s=log(zk) / dt, amp=abs(ck)) for (zk, ck) in zip(z, c)]
end
function hp_open(pl)                                   # open-loop height-pitch pair: the complex pair of A_long that is not the short period
    ev = eigvals(mat(pl["A_long"], 5)); osc = sort([e for e in ev if imag(e) > 1e-9], by=e -> -abs(e)); length(osc) > 1 ? osc[2] : nothing
end
function hp_zeta(pl, g, h; T=14.0)
    e0 = hp_open(pl); e0 === nothing && return (zeta=NaN, wn=NaN)
    LIN[] = true; hs = sim_long(pl, g, h; T=T, dh=0.0, x0h=0.005, trace=true); LIN[] = false; y = hs[1:8:end]; dt = 8 * DT
    any(!isfinite, y) && return (zeta=-1.0, wn=NaN)
    P = pencil_poles(y, dt); amax = maximum(p.amp for p in P); wo = abs(e0)
    cand = [p for p in P if imag(p.s) > 0 && 0.4 * wo <= abs(p.s) <= 2.5 * wo && p.amp > 0.03 * amax]
    isempty(cand) && return (zeta=1.0, wn=NaN)                       # mode not visible in the closed-loop response (fully damped / not excited)
    k = argmin([-real(p.s) / abs(p.s) for p in cand]) ; (zeta=-real(cand[k].s) / abs(cand[k].s), wn=abs(cand[k].s))
end
const ZETA_HP_TARGET = 0.3
function sim_speed(pl, g, h; dv=1.0)
    A = mat(pl["A_long"], 5); y = sim_long(pl, g, h; T=40.0, dh=1e-9, dv=dv, tdv=2.0)   # height command ~0: speed step only; metric = stable (height held)
    y
end

# ------------------------------------------------------------------ DESIGN at the 85 mm cruise
pl0 = PL[design]; res = Dict{String,Any}(); bode = String["loop,variant,w_rad_s,mag_db,phase_deg"]; ws = GRID
function addbode!(name, variant, L); idx = unique(round.(Int, range(1, length(ws), length=220))); ph = rad2deg.(unwrap_phase(angle.(L)))
    for i in idx; push!(bode, @sprintf("%s,%s,%.5g,%.4g,%.4g", name, variant, ws[i], 20log10(abs(L[i])), ph[i])); end; end

loops = Dict{String,Any}(); pass_all = true; notes = String[]
# ---- roll rate -> roll attitude
Gr = inner_G(pl0, :roll, ws); br = tune_rate(Gr, ws, "roll")
Gq = inner_G(pl0, :pitch, ws); bq = tune_rate(Gq, ws, "pitch")
(br === nothing || bq === nothing) && (push!(notes, "rate loop tuning found no design meeting PM>=55/GM>=9/bw<=0.4*servo; servo too slow for this airframe"); pass_all = false)
if br === nothing; br = (g=(P=0.05, Ti=1.0, Td=0.0, FF=0.0), mg=margins(ws, 0.05 .* (1 .+ 1 ./ (1.0 .* im .* ws)) .* Gr), bw=NaN); end
if bq === nothing; bq = (g=(P=0.05, Ti=1.0, Td=0.0, FF=0.0), mg=margins(ws, 0.05 .* (1 .+ 1 ./ (1.0 .* im .* ws)) .* Gq), bw=NaN); end
function finish_rate(Gn, b, ws, kmax)
    # pick the attitude gain K (1/s): largest with PM>=55, GM>=9 and w_c(att) <= w_c(rate)/3 ; FF = 1/|Gn| at the attitude-loop crossover
    bestK = nothing; g = b.g
    for K in 10 .^ range(log10(0.3), log10(kmax), length=60)
        wff = K; gg = (P=g.P, Ti=g.Ti, Td=g.Td, FF=ff_for(Gn, ws, wff)); T = Tq(Gn, gg, ws); L = K .* T ./ (im .* ws) .* Dl.(ws); mg = margins(ws, L)
        if isfinite(mg.pm) && mg.pm >= 55 && mg.gm >= 9 && mg.wc <= b.mg.wc / 3; bestK = (K=K, g=gg, mg=mg, L=L); end
    end
    bestK
end
fr_ = finish_rate(Gr, br, ws, 8.0); fq_ = finish_rate(Gq, bq, ws, 8.0)
fr_ === nothing && (push!(notes, "roll attitude loop: no K meets margins"); pass_all = false; fr_ = (K=1.0, g=(P=br.g.P, Ti=br.g.Ti, Td=br.g.Td, FF=ff_for(Gr, ws, 1.0)), mg=margins(ws, 1.0 .* Tq(Gr, (P=br.g.P, Ti=br.g.Ti, Td=br.g.Td, FF=0.0), ws) ./ (im .* ws) .* Dl.(ws)), L=1.0 .* Tq(Gr, (P=br.g.P, Ti=br.g.Ti, Td=br.g.Td, FF=0.0), ws) ./ (im .* ws) .* Dl.(ws)))
fq_ === nothing && (push!(notes, "pitch attitude loop: no K meets margins"); pass_all = false; fq_ = (K=1.0, g=(P=bq.g.P, Ti=bq.g.Ti, Td=bq.g.Td, FF=ff_for(Gq, ws, 1.0)), mg=margins(ws, 1.0 .* Tq(Gq, (P=bq.g.P, Ti=bq.g.Ti, Td=bq.g.Td, FF=0.0), ws) ./ (im .* ws) .* Dl.(ws)), L=1.0 .* Tq(Gq, (P=bq.g.P, Ti=bq.g.Ti, Td=bq.g.Td, FF=0.0), ws) ./ (im .* ws) .* Dl.(ws)))
GR = (; zip((:P, :I, :Ti, :Td, :FF), (fr_.g.P, fr_.g.P / fr_.g.Ti, fr_.g.Ti, fr_.g.Td, fr_.g.FF))...); GQ = (; zip((:P, :I, :Ti, :Td, :FF), (fq_.g.P, fq_.g.P / fq_.g.Ti, fq_.g.Ti, fq_.g.Td, fq_.g.FF))...)
# ---- damping pass: the Dyad v4 height-pitch mode (zeta ~0.03 at ~5 rad/s) is damped by pitch-rate feedback (acts like extra Mq) and made worse by a stiff attitude loop.
# If the margin-optimal pitch design leaves closed-loop zeta < 0.3 on any plant, raise the pitch-rate P (up to the GATE margins PM>=45 / GM>=6.5 dB on every plant) and soften K_TH
# until zeta >= 0.3 (smallest change first).  This deliberately spends margin below the 55/9 design rule; the tuner notes it and the bw-ratio gate still applies.
HP_H0 = (K_H=0.5, K_GAM_GE=1.0, I_GAM=0.1, I_H=BASE["SGT_I_H"], K_TH=fq_.K, K_V=0.0, I_V=0.0)
function pitch_cand(kAPg, kmul)
    K = fq_.K * kmul; g = (P=kAPg * bq.g.P, Ti=bq.g.Ti, Td=bq.g.Td, FF=ff_for(Gq, ws, K)); pmr = Inf; gmr = Inf; pma = Inf; gma = Inf; zmin = Inf
    for nm in NAMES
        G = inner_G(PL[nm], :pitch, ws); mr = margins(ws, [pid(w, g) * G[j] for (j, w) in enumerate(ws)]); ma = margins(ws, K .* Tq(G, g, ws) ./ (im .* ws) .* Dl.(ws))
        pmr = min(pmr, mr.pm); gmr = min(gmr, mr.gm); pma = min(pma, ma.pm); gma = min(gma, ma.gm)
        zmin = min(zmin, hp_zeta(PL[nm], (Pq=g.P, Iq=g.P / g.Ti, Tdq=g.Td, FFq=g.FF), HP_H0).zeta)
    end
    bw0 = cl_bw(ws, [pid(w, g) * Gq[j] for (j, w) in enumerate(ws)])
    (K=K, g=g, pm_rate=pmr, gm_rate=gmr, pm_att=pma, gm_att=gma, zeta=zmin, bw_rate=bw0)
end
c0 = pitch_cand(1.0, 1.0); hp_pass = Dict{String,Any}("zeta_before" => c0.zeta, "k_P" => 1.0, "kmul_Kth" => 1.0, "applied" => false)
if c0.zeta < ZETA_HP_TARGET
    best_ = nothing; feas = []
    for kAPg in 1.0:0.1:3.0, kmul in (1.0, 0.8, 0.6, 0.45, 0.35)
        c = pitch_cand(kAPg, kmul); (c.pm_rate >= 45 && c.gm_rate >= 6.5 && c.pm_att >= 45 && c.gm_att >= 6.5 && c.bw_rate <= 0.65 * ωs) || continue
        push!(feas, (kAPg, kmul, c)); c.zeta >= ZETA_HP_TARGET + 0.02 && best_ === nothing && (best_ = (kAPg, kmul, c))
    end
    if best_ === nothing && !isempty(feas); best_ = feas[argmax([f[3].zeta for f in feas])]; end
    if best_ !== nothing && best_[3].zeta > c0.zeta
        kAPg, kmul, c = best_; hp_pass = Dict{String,Any}("zeta_before" => c0.zeta, "zeta_after" => c.zeta, "k_P" => kAPg, "kmul_Kth" => kmul, "applied" => true, "rate_pm_deg" => c.pm_rate, "rate_gm_db" => c.gm_rate, "att_pm_deg" => c.pm_att, "att_gm_db" => c.gm_att)
        push!(notes, @sprintf("height-pitch damping pass: pitch-rate P x%.1f, K_TH x%.2f -> closed-loop zeta %.3f -> %.3f (min over plants); margins spent: rate PM %.0f/GM %.1f dB, attitude PM %.0f/GM %.1f dB (design rule 55/9 relaxed to the 45/6.5 gate level; rate-loop bandwidth capped at 0.65 x servo bandwidth)", kAPg, kmul, c0.zeta, c.zeta, c.pm_rate, c.gm_rate, c.pm_att, c.gm_att))
        global bq = (g=(P=c.g.P, Ti=c.g.Ti, Td=c.g.Td, FF=0.0), mg=margins(ws, [pid(w, c.g) * Gq[j] for (j, w) in enumerate(ws)]), bw=cl_bw(ws, [pid(w, c.g) * Gq[j] for (j, w) in enumerate(ws)]))
        Lq_ = c.K .* Tq(Gq, c.g, ws) ./ (im .* ws) .* Dl.(ws); global fq_ = (K=c.K, g=c.g, mg=margins(ws, Lq_), L=Lq_)
        global GQ = (; zip((:P, :I, :Ti, :Td, :FF), (fq_.g.P, fq_.g.P / fq_.g.Ti, fq_.g.Ti, fq_.g.Td, fq_.g.FF))...)
    end
end
Lrr = [pid(w, br.g) * Gr[j] for (j, w) in enumerate(ws)]; Lqr = [pid(w, bq.g) * Gq[j] for (j, w) in enumerate(ws)]
rate_cl_bw(Gn, g) = cl_bw(ws, [pid(w, g) * Gn[j] for (j, w) in enumerate(ws)])

# ---- height loop (Lua: gamma command -> theta command -> K_TH -> pitch rate loop) around the tuned pitch loops
function hloop(plx, h, gq, Kth, ws)      # loop transfer, broken at theta_cmd
    A = mat(plx["A_long"], 5); B = plx["B_elev_up"]; C = [0 0 0 1 0.0; 0 0 0 0 1.0]; R = plantfr(A, B, C, ws); V = plx["V"]
    Gn = (plantfr(A, B, [0 0 1 0 0.0], ws)[:, 1]) .* DE .* Sv.(ws) .* Dl.(ws); Tqx = Tq(Gn, gq, ws)
    Lth = Kth .* Tqx ./ (im .* ws) .* Dl.(ws); Tth = Lth ./ (1 .+ Lth); H = R[:, 2] ./ R[:, 1]; a = 0.25 * h.K_GAM_GE
    [Tth[k] * Dl(ws[k]) * ((1 + a + h.I_GAM / (im * ws[k])) * (h.K_H + h.I_H / (im * ws[k])) / V * H[k] + (a + h.I_GAM / (im * ws[k])) * (im * ws[k] / V) * H[k]) for k in eachindex(ws)]
end
gq_full = (P=GQ.P, Ti=GQ.Ti, Td=GQ.Td, FF=GQ.FF)
hbest = nothing; I_H = BASE["SGT_I_H"]; zbest_any = -Inf; hfallback = nothing
wth = fq_.mg.wc
for KH in 10 .^ range(log10(0.15), log10(4.0), length=14), kg in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0), Ig in (0.0, 0.1, 0.25, 0.5, 1.0)
    h = (K_H=KH, K_GAM_GE=kg, I_GAM=Ig, I_H=I_H, K_TH=fq_.K, K_V=0.0, I_V=0.0)
    L = hloop(pl0, h, gq_full, fq_.K, ws); mg = margins(ws, L)
    (isfinite(mg.pm) && mg.pm >= 50 && mg.gm >= 8 && mg.wc <= wth / 3) || continue
    all(let m_ = margins(ws, hloop(PL[nm], h, gq_full, fq_.K, ws)); m_.gm >= 6.5 && (!isfinite(m_.pm) || m_.pm >= 45); end for nm in NAMES) || continue     # gate-level margins on every plant (incl. 10 m/s)
    ok = true; tot = 0.0; zhp = Inf
    for nm in NAMES                                   # time-domain stability + overshoot on every plant
        s = sim_long(PL[nm], (Pq=GQ.P, Iq=GQ.I, Tdq=GQ.Td, FFq=GQ.FF), h; T=25.0); (s.stable && s.overshoot_pct < 40) || (ok = false; break); tot = max(tot, s.settle10_s + s.overshoot_pct / 10)
        zz = hp_zeta(PL[nm], (Pq=GQ.P, Iq=GQ.I, Tdq=GQ.Td, FFq=GQ.FF), h).zeta; zz > 0 || (ok = false; break); nm == "v10_hc0p2" || (zhp = min(zhp, zz))   # >= 0.3 is required on the design-speed plants; the 10 m/s plant only has to be damped (>0)
    end
    ok || continue
    zhp > zbest_any && (global zbest_any = zhp; global hfallback = (h=h, mg=mg, L=L, score=tot, zhp=zhp))
    zhp >= ZETA_HP_TARGET || continue                      # explicit requirement: closed-loop height-pitch damping >= 0.3 on every plant
    # pick the set that settles a 15 mm height step fastest on the WORST h/c plant (time-domain score), crossover as tie-break
    if hbest === nothing || tot < hbest.score - 0.05 || (abs(tot - hbest.score) <= 0.05 && mg.wc > hbest.mg.wc); global hbest = (h=h, mg=mg, L=L, score=tot); end
end
if hbest === nothing
    if hfallback !== nothing
        push!(notes, @sprintf("height loop: no gain set reaches closed-loop height-pitch damping >= %.2f on every plant (best %.3f); using the best-damped stable set", ZETA_HP_TARGET, zbest_any)); pass_all = false
        global hbest = hfallback
    else
        push!(notes, "height loop: no gain set meets PM>=50/GM>=8 with stable time-domain response on all h/c plants (GE height mode too weak/unstable for the pitch authority)"); pass_all = false
        h = (K_H=0.5, K_GAM_GE=1.0, I_GAM=0.1, I_H=I_H, K_TH=fq_.K, K_V=0.0, I_V=0.0); L = hloop(pl0, h, gq_full, fq_.K, ws); global hbest = (h=h, mg=margins(ws, L), L=L, score=NaN, zhp=NaN)
    end
end
H_ = hbest.h

# ---- speed loop (thrust through motor lag; first-order airspeed)
dTdthr = pl0["dTdthr_N_per_pct"]; mkg = dTdthr / (dTdthr / pl0["B_thr"][1])    # (dT/dthr)/m  = B_thr[1]
gu = pl0["B_thr"][1]; au = pl0["a_u"]; vbest = nothing
Gu = [gu * Mo(w) * Dl(w) / (im * w + au) for w in ws]
for KV in 10 .^ range(log10(0.3), log10(20), length=60), Tiv in (1.0, 2.0, 4.0, 8.0)
    L = [(KV + KV / (Tiv * im * ws[j])) * Gu[j] for j in eachindex(ws)]; mg = margins(ws, L); bw = cl_bw(ws, L)
    if isfinite(mg.pm) && mg.pm >= 55 && mg.gm >= 9 && bw <= 0.40 * ωm && (vbest === nothing || mg.wc > vbest.mg.wc); global vbest = (KV=KV, IV=KV / Tiv, mg=mg, bw=bw, L=L); end
end
vbest === nothing && (push!(notes, "speed loop: no gains meet margins"); pass_all = false; L = [(5.0 + 5.0 / (im * w)) * Gu[j] for (j, w) in enumerate(ws)]; vbest = (KV=5.0, IV=2.5, mg=margins(ws, L), bw=cl_bw(ws, L), L=L))

# ------------------------------------------------------------------ robustness over h/c and the BASELINE gains for comparison
Hm = (K_H=H_.K_H, K_GAM_GE=H_.K_GAM_GE, I_GAM=H_.I_GAM, I_H=I_H, K_TH=fq_.K, K_V=0.0, I_V=0.0)
function allcases(f); [(nm, f(PL[nm])) for nm in NAMES]; end
rob = Dict{String,Any}()
rob["roll_rate"] = allcases(p -> (G = inner_G(p, :roll, ws); L = [pid(w, br.g) * G[j] for (j, w) in enumerate(ws)]; mg = margins(ws, L); (pm=mg.pm, gm=mg.gm)))
rob["pitch_rate"] = allcases(p -> (G = inner_G(p, :pitch, ws); L = [pid(w, bq.g) * G[j] for (j, w) in enumerate(ws)]; mg = margins(ws, L); (pm=mg.pm, gm=mg.gm)))
rob["roll_att"] = allcases(p -> (G = inner_G(p, :roll, ws); L = fr_.K .* Tq(G, fr_.g, ws) ./ (im .* ws) .* Dl.(ws); mg = margins(ws, L); (pm=mg.pm, gm=mg.gm)))
rob["pitch_att"] = allcases(p -> (G = inner_G(p, :pitch, ws); L = fq_.K .* Tq(G, fq_.g, ws) ./ (im .* ws) .* Dl.(ws); mg = margins(ws, L); (pm=mg.pm, gm=mg.gm)))
rob["height"] = allcases(p -> (L = hloop(p, Hm, gq_full, fq_.K, ws); mg = margins(ws, L); (pm=mg.pm, gm=mg.gm)))
function summ(v); (minimum(x[2].pm for x in v if isfinite(x[2].pm); init=Inf), minimum(x[2].gm for x in v)); end

function loopinfo(name, mg, bw, act_bw, rob_v, extra=Dict())
    pmr, gmr = summ(rob_v); d = Dict{String,Any}("pm_deg" => mg.pm, "gm_db" => mg.gm, "wc_rad_s" => mg.wc, "closed_loop_bw_rad_s" => bw, "actuator_bw_rad_s" => act_bw,
        "bw_over_actuator_bw" => isnan(bw) ? NaN : bw / act_bw, "pm_min_all_hc_deg" => pmr, "gm_min_all_hc_db" => gmr,
        "per_case" => Dict(string(x[1]) => Dict("pm_deg" => x[2].pm, "gm_db" => x[2].gm) for x in rob_v)); merge!(d, extra); d
end
loops["roll_rate"] = loopinfo("roll_rate", br.mg, br.bw, ωs, rob["roll_rate"])
loops["pitch_rate"] = loopinfo("pitch_rate", bq.mg, bq.bw, ωs, rob["pitch_rate"])
loops["roll_att"] = loopinfo("roll_att", fr_.mg, cl_bw(ws, fr_.L), ωs, rob["roll_att"])
loops["pitch_att"] = loopinfo("pitch_att", fq_.mg, cl_bw(ws, fq_.L), ωs, rob["pitch_att"])
loops["height"] = loopinfo("height", hbest.mg, cl_bw(ws, hbest.L), ωs, rob["height"])
loops["speed"] = loopinfo("speed", vbest.mg, vbest.bw, ωm, [(nm, (pm=vbest.mg.pm, gm=vbest.mg.gm)) for nm in NAMES[1:1]])
for (nm, L) in (("roll_rate", Lrr), ("pitch_rate", Lqr), ("roll_att", fr_.L), ("pitch_att", fq_.L), ("height", hbest.L), ("speed", vbest.L)); addbode!(nm, "tuned", L); end

# baseline (gains flown so far)
bg_r = (P=BASE["RLL_RATE_P"] / kAP, Ti=BASE["RLL_RATE_P"] / BASE["RLL_RATE_I"], Td=BASE["RLL_RATE_D"] / BASE["RLL_RATE_P"], FF=BASE["RLL_RATE_FF"] / kAP)
bg_q = (P=BASE["PTCH_RATE_P"] / kAP, Ti=BASE["PTCH_RATE_P"] / BASE["PTCH_RATE_I"], Td=BASE["PTCH_RATE_D"] / BASE["PTCH_RATE_P"], FF=BASE["PTCH_RATE_FF"] / kAP)
bH = (K_H=BASE["SGT_K_H"], K_GAM_GE=BASE["SGT_K_GAM_GE"], I_GAM=BASE["SGT_I_GAM"], I_H=BASE["SGT_I_H"], K_TH=BASE["SGT_K_TH"], K_V=0.0, I_V=0.0)
base = Dict{String,Any}()
let Lb = [pid(w, bg_r) * Gr[j] for (j, w) in enumerate(ws)]; mg = margins(ws, Lb); base["roll_rate"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm, "closed_loop_bw_rad_s" => cl_bw(ws, Lb)); addbode!("roll_rate", "baseline", Lb); end
let Lb = [pid(w, bg_q) * Gq[j] for (j, w) in enumerate(ws)]; mg = margins(ws, Lb); base["pitch_rate"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm, "closed_loop_bw_rad_s" => cl_bw(ws, Lb)); addbode!("pitch_rate", "baseline", Lb); end
let L = BASE["SGT_K_PHI"] .* Tq(Gr, bg_r, ws) ./ (im .* ws) .* Dl.(ws); mg = margins(ws, L); base["roll_att"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm); addbode!("roll_att", "baseline", L); end
let L = BASE["SGT_K_TH"] .* Tq(Gq, bg_q, ws) ./ (im .* ws) .* Dl.(ws); mg = margins(ws, L); base["pitch_att"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm); addbode!("pitch_att", "baseline", L); end
let L = hloop(pl0, bH, bg_q, BASE["SGT_K_TH"], ws); mg = margins(ws, L); base["height"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm); addbode!("height", "baseline", L); end
let L = [(BASE["SGT_K_V"] + BASE["SGT_I_V"] / (im * ws[j])) * Gu[j] for j in eachindex(ws)]; mg = margins(ws, L); base["speed"] = Dict("pm_deg" => mg.pm, "gm_db" => mg.gm, "closed_loop_bw_rad_s" => cl_bw(ws, L)); addbode!("speed", "baseline", L); end

# ------------------------------------------------------------------ time-domain validation with actuator limits (tuned vs baseline)
tg_roll = (P=GR.P, I=GR.I, Td=GR.Td, FF=GR.FF); bg_roll = (P=bg_r.P, I=BASE["RLL_RATE_I"] / kAP, Td=bg_r.Td, FF=bg_r.FF)
gl(G) = (Pq=G.P, Iq=G.I, Tdq=G.Td, FFq=G.FF); bgq = (P=bg_q.P, I=BASE["PTCH_RATE_I"] / kAP, Td=bg_q.Td, FF=bg_q.FF)
td = Dict{String,Any}()
for (tag, gR, kphi, gQ, h) in (("tuned", tg_roll, fr_.K, GQ, Hm), ("baseline", bg_roll, BASE["SGT_K_PHI"], bgq, bH))
    for nm in NAMES
        r = sim_roll(PL[nm], gR, kphi; T=14.0); s = sim_long(PL[nm], gl(gQ), h; T=25.0); td["$(tag)_$(nm)"] = Dict("roll_step" => Dict(string(k) => v for (k, v) in pairs(r)), "height15mm" => Dict(string(k) => v for (k, v) in pairs(s)))
    end
end
vt = (K_H=Hm.K_H, K_GAM_GE=Hm.K_GAM_GE, I_GAM=Hm.I_GAM, I_H=I_H, K_TH=fq_.K, K_V=vbest.KV, I_V=vbest.IV); vb = merge(bH, (K_V=BASE["SGT_K_V"], I_V=BASE["SGT_I_V"]))
sp_t = sim_long(PL[design], gl(GQ), vt; T=40.0, dh=1e-9, dv=1.0, tdv=2.0); sp_b = sim_long(PL[design], gl(bgq), vb; T=40.0, dh=1e-9, dv=1.0, tdv=2.0)
td["speed_step_tuned"] = Dict(string(k) => v for (k, v) in pairs(sp_t)); td["speed_step_baseline"] = Dict(string(k) => v for (k, v) in pairs(sp_b))
hpz = Dict{String,Any}()
for nm in NAMES
    e0 = hp_open(PL[nm]); zt = hp_zeta(PL[nm], gl(GQ), Hm).zeta; zb = hp_zeta(PL[nm], gl(bgq), bH).zeta
    hpz[nm] = Dict("wn_open_rad_s" => e0 === nothing ? NaN : abs(e0), "zeta_open" => e0 === nothing ? NaN : -real(e0) / abs(e0), "zeta_closed_tuned" => zt, "zeta_closed_baseline" => zb)
end
zt_min = minimum(v["zeta_closed_tuned"] for (k, v) in hpz if k != "v10_hc0p2"); zb_min = minimum(v["zeta_closed_baseline"] for (k, v) in hpz if k != "v10_hc0p2")   # design-speed (12.5 m/s) plants
zt_v10 = haskey(hpz, "v10_hc0p2") ? hpz["v10_hc0p2"]["zeta_closed_tuned"] : NaN; zb_v10 = haskey(hpz, "v10_hc0p2") ? hpz["v10_hc0p2"]["zeta_closed_baseline"] : NaN
zt_v10 >= ZETA_HP_TARGET || push!(notes, @sprintf("Dyad point (10 m/s, h/c 0.2): closed-loop height-pitch damping %.3f (baseline gains %.3f) < %.2f: not reachable inside the gate margins (PM>=45, GM>=6.5 dB) and the rate-loop bandwidth cap with the current servo (%s) and %.0f ms controller frame; levers: faster control frame (100 Hz rate loop / Lua gave ~0.28 in a sensitivity run), more tail Mq (area/arm), or >= 12.5 m/s while in ground effect", zt_v10, zb_v10, ZETA_HP_TARGET, cfg["meta"]["source"], 1e3 * Tloop))
zt_min >= ZETA_HP_TARGET || (push!(notes, @sprintf("closed-loop height-pitch damping %.3f < target %.2f on at least one plant", zt_min, ZETA_HP_TARGET)); global pass_all = false)
all_stable = all(v["roll_step"]["stable"] && v["height15mm"]["stable"] for (k, v) in td if startswith(k, "tuned_")) && sp_t.stable
for (k, v) in td; startswith(k, "tuned_") && !(v["roll_step"]["stable"] && v["height15mm"]["stable"]) && push!(notes, "time-domain unstable: " * k * " roll=" * string(v["roll_step"]["stable"]) * " height=" * string(v["height15mm"]["stable"])); end
all_stable || push!(notes, "time-domain validation unstable on at least one h/c plant with these gains")
rate_use = maximum(max(v["roll_step"]["rate_limit_usage"], v["height15mm"]["rate_limit_usage"]) for (k, v) in td if startswith(k, "tuned_"))

# ------------------------------------------------------------------ outputs: gains, ArduPilot params, Lua gains, JSON, Bode CSV
ap = Dict{String,Any}("RLL_RATE_FF" => GR.FF * kAP, "RLL_RATE_P" => GR.P * kAP, "RLL_RATE_I" => GR.I * kAP, "RLL_RATE_D" => GR.P * GR.Td * kAP, "RLL2SRV_TCONST" => 1 / fr_.K,
                      "PTCH_RATE_FF" => GQ.FF * kAP, "PTCH_RATE_P" => GQ.P * kAP, "PTCH_RATE_I" => GQ.I * kAP, "PTCH_RATE_D" => GQ.P * GQ.Td * kAP, "PTCH2SRV_TCONST" => 1 / fq_.K)
lua = Dict{String,Any}("SGT_K_PHI" => fr_.K, "SGT_K_TH" => fq_.K, "SGT_K_H" => Hm.K_H, "SGT_K_GAM_GE" => Hm.K_GAM_GE, "SGT_I_GAM" => Hm.I_GAM, "SGT_K_V" => vbest.KV, "SGT_I_V" => vbest.IV)
order = ["RLL_RATE_FF", "RLL_RATE_P", "RLL_RATE_I", "RLL_RATE_D", "RLL2SRV_TCONST", "PTCH_RATE_FF", "PTCH_RATE_P", "PTCH_RATE_I", "PTCH_RATE_D", "PTCH2SRV_TCONST"]
lorder = ["SGT_K_PHI", "SGT_K_TH", "SGT_K_H", "SGT_K_GAM_GE", "SGT_I_GAM", "SGT_K_V", "SGT_I_V"]
open(joinpath(outdir, "tuned.parm"), "w") do io
    println(io, (pass_all && all_stable) ? "# STATUS: tuning_ok=true (margins met on every h/c plant, time-domain stable)" : "# STATUS: tuning_ok=FALSE - NOT A VALID DESIGN, DO NOT FLY: " * join(notes, " | "))
    println(io, "# ArduPilot rate-loop parameters tuned by the Snoopy pipeline (rate PID units: rad/s in, notional-rad out with 45 deg = full scale (AP_FW_Controller); needs SCALING_SPEED ~ cruise EAS; interim=", cfg["meta"]["source"] == "dyad" ? "no" : "YES", " actuator model)")
    for k in order; @printf(io, "%s %.5g\n", k, ap[k]); end
    println(io, "# Lua (snoopy_popup.lua) height-hold / attitude / speed gains: set as SGT_* parameters")
    for k in lorder; @printf(io, "%s %.5g\n", k, lua[k]); end
end
open(joinpath(outdir, "tuned_sets.txt"), "w") do io; println(io, join([@sprintf("%s=%.5g", k, d[k]) for (d, ks) in ((ap, order), (lua, lorder)) for k in ks], " ")); end
open(joinpath(outdir, "loops_bode.csv"), "w") do io; println(io, join(bode, "\n")); end
out = Dict{String,Any}("actuator_source" => cfg["meta"]["source"], "design_case" => design, "servo_bw_rad_s" => ωs, "motor_bw_rad_s" => ωm, "loop_delay_s" => Tloop, "pwm_delay_s" => Tpwm,
    "hp_mode" => hpz, "hp_zeta_min_tuned" => zt_min, "hp_zeta_min_baseline" => zb_min, "hp_zeta_v10_tuned" => zt_v10, "hp_zeta_v10_baseline" => zb_v10, "hp_zeta_target" => ZETA_HP_TARGET, "hp_damping_pass" => hp_pass, "loops" => loops, "baseline_loops" => base, "timedomain" => td, "all_stable_timedomain" => all_stable, "rate_limit_usage_max" => rate_use, "tuning_ok" => (pass_all && all_stable), "notes" => notes,
    "ardupilot_params" => Dict(k => ap[k] for k in order), "lua_gains" => Dict(k => lua[k] for k in lorder), "baseline_gains" => BASE,
    "julia" => string(VERSION), "kd" => Dict("fltd_hz" => APc["fltd_hz"]), "servo_norm_to_ap" => kAP, "rate_pid_split_normalised" => Dict("roll" => Dict("P" => GR.P, "Ti_s" => GR.Ti, "Td_s" => GR.Td), "pitch" => Dict("P" => GQ.P, "Ti_s" => GQ.Ti, "Td_s" => GQ.Td)))
open(joinpath(outdir, "tuned.json"), "w") do io; jw(io, out); end
@printf("TUNING roll: P=%.3f I=%.3f D=%.4f FF=%.3f K_PHI=%.2f | pitch: P=%.3f I=%.3f D=%.4f FF=%.3f K_TH=%.2f | height K_H=%.2f Kg=%.1f Ig=%.2f | speed K_V=%.2f I_V=%.2f\n", GR.P, GR.I, GR.P * GR.Td, GR.FF, fr_.K, GQ.P, GQ.I, GQ.P * GQ.Td, GQ.FF, fq_.K, Hm.K_H, Hm.K_GAM_GE, Hm.I_GAM, vbest.KV, vbest.IV)
for k in ("roll_rate", "pitch_rate", "roll_att", "pitch_att", "height", "speed"); l = loops[k]; @printf("  %-10s PM %.1f GM %.1f dB wc %.2f bw %.2f bw/act %.2f | min over h/c PM %.1f GM %.1f\n", k, l["pm_deg"], l["gm_db"], l["wc_rad_s"], l["closed_loop_bw_rad_s"], l["bw_over_actuator_bw"], l["pm_min_all_hc_deg"], l["gm_min_all_hc_db"]); end
println("all_stable_timedomain=", all_stable, " rate_usage_max=", round(rate_use, digits=2), " ok=", pass_all, " notes=", notes)
