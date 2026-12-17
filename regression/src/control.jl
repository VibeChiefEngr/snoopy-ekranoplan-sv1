# Flight-control laws used by every airborne regression case.
#  LAW[] = :asflown : Julia port of snoopy_popup.lua HOLD/height->gamma->theta->q cascade + ArduPlane pitch/roll rate PIDs (tuned_gains.json, headless-Dyad "SITL-test" set)
#  LAW[] = :retuned      : retuned law (2026-12-12 design-review loop), same rate loops, new height/pitch outer loop (see config/control_tuned.toml):
#       HT reference model (first-order, rate-limited, height-scheduled descent limit, floor HMIN)
#       theta_c = theta_ff(HT) [GE trim schedule, regenerated from the CAD mass/CG each run] + K_VTH*(Va - V_REF) [speed->pitch energy coupling]
#                 + bank_ff + K_HP*(HT - h) + K_HD*(HT_dot - hdot) + I(K_HI*(HT - h))
#  The same rate loops (pitch-rate PID, roll angle->rate->aileron, rudder coordination, speed PI on throttle) are shared. 50 Hz frame, one-frame Lua->rate lag,
#  ES08MA II servo law (tau 19.3 ms, 15 ms delay, 269 deg/s). Measurements come either from truth (25 ms height latency) or from sensors.jl + estimator.
const KAP = pi / 4
const GAINSET = Ref("dyad")      # "dyad" = tuned_gains.json (default) | "it7" = SITL it7 Lua defaults + snoopy_sitl.parm
const LAW = Ref(:modular)       # :asflown | :retuned | :modular (default: modular ISM/Mode/FACS/PFCS/OSM + multi-rate scheduler, src/scheduler.jl)
const CRUISE_H = Ref(0.100); const CRUISE_V = Ref(14.0)   # cruise hold point (set per law in run_regression.jl)
const TUNE = Ref(Dict{String,Any}())
function apply_gainset!(C)
    if GAINSET[] == "it7"
        C.K_H = 1.5; C.K_TH = 3.0; C.K_GAM_GE = 1.5; C.I_GAM = 0.5; C.K_V = 10.0; C.I_V = 4.0; C.K_PHI = 3.0
        C.FFq = 0.70; C.Pq = 0.20; C.Iq = 0.10; C.Dq = 0.003
    end
    C
end
const THETA_FF = Ref(false)      # legacy candidate (as-flown law only)
const K_HT_OVERRIDE = Ref(0.0)   # legacy candidate (as-flown law only)
Base.@kwdef mutable struct Ctl
    law::Symbol = :asflown
    K_H::Float64 = 1.87495; CLIMB::Float64 = 0.8; SINK::Float64 = 0.6; K_GAM::Float64 = 4.0; K_GAM_GE::Float64 = 2.0; I_GAM::Float64 = 0.5
    K_TH::Float64 = 1.35819; TH_TRIM::Float64 = 3.5; PTCH_MAX::Float64 = 15.0; PTCH_MIN::Float64 = -6.0; GE_H::Float64 = 0.25; I_H::Float64 = 0.1
    K_V::Float64 = 20.0; I_V::Float64 = 20.0; THR_TRIM::Float64 = 50.0; K_PHI::Float64 = 4.58564; RRATE::Float64 = 60.0
    FFq::Float64 = 1.06921; Pq::Float64 = 0.496652; Iq::Float64 = 1.59513; Dq::Float64 = 0.005799
    FFp::Float64 = 0.190218; Pp::Float64 = 0.501505; Ip::Float64 = 0.889197
    K_BETA::Float64 = 2.0; K_YR::Float64 = 0.3
    de_trim::Float64 = 0.0
    Hc::Float64 = 0.085; Vc::Float64 = 12.5; phic::Float64 = 0.0; thr_force::Float64 = NaN; thc_force::Float64 = NaN
    ih::Float64 = 0.0; igam::Float64 = 0.0; iv::Float64 = 0.0; Iqs::Float64 = 0.0; Ips::Float64 = 0.0; dprev::Float64 = 0.0; dfilt::Float64 = 0.0
    qcmd::Float64 = 0.0; qn_prev::Float64 = 0.0; ncmd::Float64 = 0.0; acmd::Float64 = 0.0; rcmd_out::Float64 = 0.0; thrc::Float64 = 50.0
    thc::Float64 = 3.5
    K_HT::Float64 = K_HT_OVERRIDE[]
    ff_h::Vector{Float64} = Float64[]; ff_th::Vector{Float64} = Float64[]
    HT::Float64 = NaN; slew::Bool = true
    # ---- :retuned law
    K_HP::Float64 = 60.0; K_HD::Float64 = 15.0; K_HI::Float64 = 40.0; IMAX::Float64 = 3.0; KR::Float64 = 3.0
    DN0::Float64 = 0.05; DN1::Float64 = 1.2; DNMAX::Float64 = 0.4; UPMAX::Float64 = 0.35; HMIN::Float64 = 0.035
    K_VTH::Float64 = -0.7; V_REF::Float64 = 12.5; ihi::Float64 = 0.0; HTd::Float64 = 0.0; bypass_ref::Bool = false
    thff_off::Float64 = 0.0; th_ff_now::Float64 = 3.5
    ff_de::Vector{Float64} = Float64[]; ff_th1::Vector{Float64} = Float64[]; ff_de1::Vector{Float64} = Float64[]; DV_TAB::Float64 = 2.0; K_VSCH::Float64 = 1.0; K_VSDE::Float64 = 1.0; TVF::Float64 = 0.0; Vf::Float64 = NaN; TVS::Float64 = 0.5; Vsf::Float64 = NaN; THD::Float64 = 0.0; hdf::Float64 = NaN; THE::Float64 = 0.0; hef::Float64 = NaN; K_FFE::Float64 = 1.0; DEMAX_DEG::Float64 = 25.0; nff::Float64 = 0.0
end
const THFF_CACHE = Dict{Tuple{String,Float64,Float64},NTuple{5,Vector{Float64}}}()
const THFF_H = [0.010, 0.020, 0.030, 0.045, 0.060, 0.085, 0.100, 0.130, 0.164, 0.25]
thff_table(Vh, V0) = get!(THFF_CACHE, (Vh.name * "@" * string(round(V0; digits=2)), Vh.m, Vh.x_cg)) do
    trs = [trim_level(Vh, hh, V0) for hh in THFF_H]; tr1 = [trim_level(Vh, hh, V0 + 2.0) for hh in THFF_H]
    (THFF_H, [rad2deg(t.alpha) for t in trs], [rad2deg(t.de) for t in trs], [rad2deg(t.alpha) for t in tr1], [rad2deg(t.de) for t in tr1])
end
function setup_law!(C::Ctl, Vh, V0)
    C.law = LAW[]
    if C.law == :retuned
        g = get(TUNE[], "gains", Dict{String,Any}())
        for (k, v) in g; hasfield(Ctl, Symbol(k)) && setfield!(C, Symbol(k), Float64(v)) end
        C.ff_h, C.ff_th, C.ff_de, C.ff_th1, C.ff_de1 = thff_table(Vh, V0); C.V_REF = V0; C.DEMAX_DEG = rad2deg(Vh.DE_MAX)
    end
    C
end
"Measurement tuple M = (h, hd, Va, be, phi, th, p, q, r): h = wing height over water (m), hd = height rate (m/s)."
function ctl_step!(C::Ctl, M, dtc)
    hm, hdot, Vm = M.h, M.hd, M.Va; phi, th, p, q, r = M.phi, M.th, M.p, M.q, M.r
    isnan(C.HT) && (C.HT = hm)
    if C.law == :retuned
        # ---- HT reference model: first-order approach, rate limited (descent limit shrinks toward the water), command floor HMIN
        dn = clamp(C.DN0 + C.DN1 * (C.HT - C.HMIN), C.DN0, C.DNMAX)
        Hc = max(C.Hc, C.HMIN)
        if C.bypass_ref; C.HTd = (Hc - C.HT) / dtc; C.HT = Hc
        else C.HTd = clamp(C.KR * (Hc - C.HT), -dn, C.UPMAX); C.HT += C.HTd * dtc end
        isnan(C.hdf) && (C.hdf = hdot); isnan(C.hef) && (C.hef = hm)
        C.hdf += (hdot - C.hdf) * (C.THD <= 0 ? 1.0 : 1 - exp(-dtc / C.THD)); C.hef += (hm - C.hef) * (C.THE <= 0 ? 1.0 : 1 - exp(-dtc / C.THE))
        C.bypass_ref && (C.ihi = 0.0)
        eh = C.HT - C.hef
        near = abs(eh) < 0.02
        C.ihi = clamp(C.ihi + (near ? C.K_HI * eh * dtc : 0.0), -C.IMAX, C.IMAX)
        isnan(C.Vf) && (C.Vf = Vm); C.Vf += (Vm - C.Vf) * (C.TVF <= 0 ? 1.0 : 1 - exp(-dtc / C.TVF)); dV = clamp(C.Vf - C.V_REF, -2.5, 2.5)
        fv = C.K_VSCH * dV / C.DV_TAB; fvd = C.K_VSDE * dV / C.DV_TAB      # speed-schedule fraction between the V_REF and V_REF+2 m/s trim tables
        th0 = _lin(C.ff_h, C.ff_th, C.HT); de0 = _lin(C.ff_h, C.ff_de, C.HT)
        thff = th0 + fv * (_lin(C.ff_h, C.ff_th1, C.HT) - th0) + C.thff_off + C.K_VTH * (Vm - C.V_REF)
        C.th_ff_now = thff
        C.nff = C.K_FFE * (rad2deg(C.de_trim) - (de0 + fvd * (_lin(C.ff_h, C.ff_de1, C.HT) - de0))) / C.DEMAX_DEG
        bank_ff = thff * (1 / max(cos(phi), 0.5) - 1)
        thc = clamp(thff + bank_ff + C.K_HP * eh + C.K_HD * (C.HTd - C.hdf) + C.ihi, C.PTCH_MIN, C.PTCH_MAX)
    else
        if !C.slew || C.Hc >= C.HT; C.HT = C.Hc else C.HT = max(C.Hc, C.HT - (C.HT > 0.18 ? 0.4 : 0.04) * dtc) end
        eh = C.HT - hm
        hm < C.GE_H && (C.ih = clamp(C.ih + C.I_H * eh * dtc, -0.1, 0.1))
        hdc = clamp(C.K_H * eh + C.ih, -C.SINK, C.CLIMB)
        gm = rad2deg(asin(clamp(hdot / max(Vm, 5), -1, 1))); gc = rad2deg(asin(clamp(hdc / max(Vm, 5), -1, 1))); e = gc - gm
        C.igam = clamp(C.igam + C.I_GAM * e * dtc, -6, 6)
        bank_ff = C.TH_TRIM * (1 / max(cos(phi), 0.5) - 1)
        kg = hm < C.GE_H ? C.K_GAM_GE : C.K_GAM
        isempty(C.ff_h) || (C.TH_TRIM = _lin(C.ff_h, C.ff_th, C.HT))
        kht = hm < C.GE_H ? C.K_HT * eh : 0.0
        thc = clamp(C.TH_TRIM + bank_ff + gc + 0.25 * kg * e + C.igam + kht, C.PTCH_MIN, C.PTCH_MAX)
    end
    isnan(C.thc_force) || (thc = C.thc_force)
    C.thc = thc
    psidot = G0 * tan(phi) / max(Vm, 5); qff = psidot * sin(phi) * cos(th)
    qn = clamp(C.K_TH * (thc - rad2deg(th)) + rad2deg(qff), -20, 20)
    pd = rad2deg(th)
    pd > C.PTCH_MAX && (qn = min(qn, 2.0 * (C.PTCH_MAX - pd))); pd < C.PTCH_MIN && (qn = max(qn, 2.0 * (C.PTCH_MIN - pd)))
    C.qcmd = deg2rad(C.qn_prev); C.qn_prev = qn
    isnan(C.Vsf) && (C.Vsf = Vm); C.Vsf += (Vm - C.Vsf) * (1 - exp(-dtc / C.TVS))      # gain-scaling airspeed (ArduPlane scaling speed): heavily filtered
    scal = clamp(13.0 / max(C.Vsf, 5), 0.5, 2.0)^2
    err = C.qcmd - q; C.Iqs = clamp(C.Iqs + C.Iq / KAP * err * dtc, -0.3 / KAP, 0.3 / KAP)
    dd = (err - C.dprev) / dtc; C.dprev = err; C.dfilt += (dd - C.dfilt) * (1 - exp(-2pi * 20 * dtc))
    C.ncmd = clamp(scal * (C.FFq / KAP * C.qcmd + C.Pq / KAP * err + C.Iqs + C.Dq / KAP * C.dfilt) + (C.law == :retuned ? C.nff : 0.0), -1, 1)
    pcmd = deg2rad(clamp(C.K_PHI * (C.phic - rad2deg(phi)), -C.RRATE, C.RRATE))
    perr = pcmd - p; C.Ips = clamp(C.Ips + C.Ip / KAP * perr * dtc, -0.3 / KAP, 0.3 / KAP)
    C.acmd = clamp(scal * (C.FFp / KAP * pcmd + C.Pp / KAP * perr + C.Ips), -1, 1)
    rc = G0 / max(Vm, 5) * sin(phi)
    C.rcmd_out = clamp(C.K_BETA * M.be + C.K_YR * (rc - r), -1, 1) * 1.0
    ev = C.Vc - Vm; C.iv = clamp(C.iv + C.I_V * ev * dtc, -30, 40)
    C.thrc = clamp(C.THR_TRIM + C.K_V * ev + C.iv, 0, 100)
    isnan(C.thr_force) || (C.thrc = 100 * C.thr_force)
end

seth!(C::Ctl, h) = (C.Hc = h)
const TRNAMES = ["t", "N", "E", "h_cg", "h_w", "gap_float_min", "gap_all_min", "theta_deg", "phi_deg", "psi_deg", "V", "alpha_deg", "beta_deg",
    "de_deg", "da_deg", "dr_deg", "thr", "H_cmd", "CLf_over_CLmax", "nz", "F_water", "bow_contact", "gap_bow", "theta_cmd_deg", "phase", "h_wL", "h_wR",
    "n_el_cmd", "n_ail_cmd", "n_rud_cmd", "h_meas", "h_est", "hd_est", "hd_true", "V_est", "V_raw", "tof_raw", "est_valid", "ay"]

"Generic airborne run. sched!(C, t, s, x, aux, hm) sets commands each 50 Hz frame; sens = SensorCfg (or nothing = truth feedback with 25 ms height latency)."
function fly(Vh::Veh, env::Env, Tend; h0=CRUISE_H[], V0=CRUISE_V[], sched! = (C, t, s, x, aux, hm) -> nothing, ctl_mod! = C -> nothing, stop = (t, x, aux, s) -> false, sens=nothing)
    LAW[] == :modular && return fly_sik(Vh, env, Tend; h0=h0, V0=V0, sched! = sched!, stop = stop, sens=sens)
    dt = 1 / 400; nfr = 8; tr = trim_level(Vh, h0, V0)
    al = tr.alpha; x = [0.0, 0.0, -(h0 + Vh.ZCG * cos(al)), V0 * cos(al), 0.0, V0 * sin(al), 0.0, al, 0.0, 0.0, 0.0, 0.0]
    C = Ctl(); C.TH_TRIM = rad2deg(al); C.THR_TRIM = 100 * tr.thr; C.thrc = C.THR_TRIM; C.Hc = h0; C.Vc = V0; C.thc = C.TH_TRIM
    C.Iqs = 0.0; C.de_trim = tr.de; apply_gainset!(C); setup_law!(C, Vh, V0); ctl_mod!(C)
    if C.law == :asflown && THETA_FF[]
        C.ff_h = [0.010, 0.020, 0.030, 0.045, 0.060, 0.085, 0.100, 0.130, 0.164, 0.25]
        C.ff_th = [rad2deg(trim_level(Vh, hh, V0).alpha) for hh in C.ff_h]
    end
    SS = sens === nothing ? nothing : SensorState(sens); E = make_est()
    s = Dict{Symbol,Any}()
    nd = 6; nh = 10; bufe = fill(0.0, nd); bufa = fill(0.0, nd); bufr = fill(0.0, nd); hb = fill(h0, nh); bi = 1; hi = 1
    s_el = 0.0; s_ail = 0.0; s_rud = 0.0; thr_s = tr.thr; tau = 0.0193; rate = deg2rad(269.2) / deg2rad(25)
    rows = Vector{Vector{Float64}}(); t = 0.0; k = 0; burst_reset!()   # BURST-CAP patch
    _, aux = deriv(Vh, x, (tr.de, 0.0, 0.0, tr.T), 0.0, env)
    hdot_prev = 0.0; a_up = 0.0
    while t < Tend - 1e-9
        if k % nfr == 0
            R = rotm(x[7], x[8], x[9]); vned = R * x[4:6]; hdot = -vned[3]; a_up = (hdot - hdot_prev) / (nfr * dt); hdot_prev = hdot
            hm_true = hb[hi]
            M = nothing; rawtof = NaN; rawva = NaN; estvalid = 1.0; hmeas = NaN
            if SS === nothing
                M = (h=hm_true, hd=hdot, Va=aux.Va, be=aux.be, phi=x[7], th=x[8], p=x[10], q=x[11], r=x[12]); hmeas = hm_true
                sx, saux = x, aux
            else
                raw = sensor_read!(SS, t, (h=aux.hC, phi=x[7], th=x[8], psi=x[9], p=x[10], q=x[11], r=x[12], Va=aux.Va, Vg=hypot(vned[1], vned[2]), be=aux.be, a_up=a_up, hdot=hdot))
                Me = est_step!(E, raw, nfr * dt)
                Me === nothing && (Me = (h=h0, hd=0.0, Va=V0, be=0.0, phi=raw.phi, th=raw.th, p=raw.p, q=raw.q, r=raw.r))
                M = Me; hmeas = raw.tof; rawtof = raw.tof; rawva = raw.va; estvalid = E.valid ? 1.0 : 0.0
                sx = copy(x); sx[7] = M.phi; sx[8] = M.th; sx[9] = raw.psi; sx[10] = M.p; sx[11] = M.q; sx[12] = M.r
                saux = merge(aux, (Va=M.Va,))
            end
            sched!(C, t, s, sx, saux, M.h)
            ctl_step!(C, M, nfr * dt)
            push!(rows, [t, x[1], x[2], -x[3], aux.hC, minimum(aux.gaps[1:4]), minimum(aux.gaps), rad2deg(x[8]), rad2deg(x[7]), rad2deg(x[9]),
                         aux.Va, rad2deg(aux.al), rad2deg(aux.be), rad2deg(tr.de - s_el * Vh.DE_MAX), rad2deg(s_ail * Vh.DA_MAX), rad2deg(s_rud * Vh.DR_MAX),
                         thr_s, C.HT, aux.CLmargin, aux.nz, aux.Fw, aux.bow ? 1.0 : 0.0, aux.gaps[7], C.thc, get(s, :phase, 0.0), aux.hL, aux.hR,
                         C.ncmd, C.acmd, C.rcmd_out, hmeas, M.h, M.hd, hdot, M.Va, rawva, rawtof, estvalid, aux.ay])
        end
        ce = bufe[bi]; bufe[bi] = C.ncmd; ca = bufa[bi]; bufa[bi] = C.acmd; cr = bufr[bi]; bufr[bi] = C.rcmd_out; bi = bi % nd + 1
        s_el += clamp((clamp(ce, -1, 1) - s_el) / tau, -rate, rate) * dt
        s_ail += clamp((clamp(ca, -1, 1) - s_ail) / tau, -rate, rate) * dt
        s_rud += clamp((clamp(cr, -1, 1) - s_rud) / tau, -rate, rate) * dt
        thr_s += dt * (C.thrc / 100 - thr_s) / 0.08
        de = clamp(tr.de - s_el * Vh.DE_MAX, -Vh.DE_UP, Vh.DE_DN)
        T = thrust_burst!(Vh, aux.Va, thr_s, dt)   # BURST-CAP patch (baseline = thrust())
        x, aux = rk4(Vh, x, (de, s_ail * Vh.DA_MAX, s_rud * Vh.DR_MAX, T), t, dt, env)
        hb[hi] = aux.hC; hi = hi % nh + 1
        t += dt; k += 1
        (aux.hC > 5 || aux.Va < 2.5 || stop(t, x, aux, s)) && break
    end
    (reduce(hcat, rows)', TRNAMES, s, tr)
end
