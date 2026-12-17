#!/usr/bin/env julia
# Snoopy SV1 flight-controls regression suite (aerospace-style V-model verification cycle).
# usage:  julia run_regression.jl [--cruise h_m,v_mps (default config/control_tuned.toml [cruise] = 0.110,14.0)] [--no-mission] [--gains dyad|it7] [--theta-ff 0|1] [--k-ht 0] [--tests T0,T1,T2,T3,T4,T5,T6a,T6b,T7,T8] [--compare path/to/scorecard.json] [--out runs/<id>]
# Outputs: <out>/scorecard.json, <out>/REGRESSION_REPORT.md, <out>/traces/*.csv ; runs/latest = copy of the newest run.
const SUITE = @__DIR__
using Printf, Dates, TOML, SHA, Statistics, LinearAlgebra, DelimitedFiles
include(joinpath(SUITE, "src", "minijson.jl"))
include(joinpath(SUITE, "src", "plant6dof.jl"))
include(joinpath(SUITE, "src", "sensors.jl"))
include(joinpath(SUITE, "src", "control.jl"))
# ---- Modular architecture (LAW = :modular, default): ISM -> Mode Manager -> FACS -> PFCS -> OSM, multi-rate scheduler
include(joinpath(SUITE, "src", "buses.jl"))
include(joinpath(SUITE, "src", "gea_core.jl"))     # [2026-12-16 GEA] smoothing filters + reference shaping (Julia reference of the Lua port)
for f in ("ism/ism_sensors.jl", "ism/ism_rm_estimator.jl", "mode_manager.jl", "facs/facs_height_hold.jl", "facs/facs_turn_director.jl", "facs/facs_airspeed_hold.jl",
          "facs/facs_flare_director.jl", "facs/facs_edf_rampoff.jl", "facs/facs_height_ref_mgr.jl", "facs/facs.jl", "facs/facs_pitot_rtl.jl", "pfcs/pfcs_trim_feedforward.jl", "pfcs/pfcs_gust_alleviation.jl",
          "pfcs/pfcs_attitude_hold.jl", "pfcs/pfcs_sas.jl", "pfcs/pfcs_coordinated_turn.jl", "pfcs/pfcs.jl", "osm/osm.jl", "scheduler.jl")
    include(joinpath(SUITE, "src", f))
end
include(joinpath(SUITE, "src", "takeoff_tests.jl"))
include(joinpath(SUITE, "src", "air_tests.jl"))
include(joinpath(SUITE, "src", "fcs_tests.jl"))
include(joinpath(SUITE, "src", "ibit_tests.jl"))
include(joinpath(SUITE, "src", "mission_export.jl"))
include(joinpath(SUITE, "src", "dyad_power_tests.jl"))
include(joinpath(SUITE, "src", "gea_tests.jl"))          # [2026-12-16 GEA] T10 adaptive cruise height + speed-height mixing
include(joinpath(SUITE, "src", "report.jl"))

"Apply the [ibit]/[ardupilot] config sections to the module-level constants (also used by tools/autocode_arkfpv.jl)."
function apply_tune!()
    IBITC[] = get(TUNE[], "ibit", Dict{String,Any}()); ap = get(TUNE[], "ardupilot", Dict{String,Any}())
    SCALING_SPEED[] = Float64(get(ap, "scaling_speed", 13.0)); QCMD_MAX[] = Float64(get(ap, "qcmd_max_dps", 20.0))
end
"Load suite inputs once: (suite, gates, mass/CG json text + parsed, derivatives, vehicle configs, contra table)."
function load_inputs()
    suite = TOML.parsefile(joinpath(SUITE, "config", "suite.toml")); gates = TOML.parsefile(joinpath(SUITE, "config", "gates.toml"))["gates"]
    mpath = normpath(joinpath(SUITE, suite["mass_cg_json"])); mtxt = read(mpath, String); MJ = parsejson(mtxt)
    der = parsejson(read(joinpath(SUITE, suite["derivatives_json"]), String))
    vcfg = Dict("V1" => TOML.parsefile(joinpath(SUITE, "config", "v1.toml")))
    contra = load_contra(joinpath(SUITE, suite["contra_table"]), Float64(suite["contra_scale"]))
    (suite=suite, gates=gates, mtxt=mtxt, MJ=MJ, der=der, vcfg=vcfg, contra=contra)
end
"Vehicle (6-DOF Veh + planar mass + yaw params) from the live CAD mass/CG roll-up and the vehicle config."
function build_vehicle(vn, vc, suite, MJ, der, contra)
    sm = der["sim_model"]; mref = Float64(sm["m"])
    cg = Int(vc["cg_nominal_pct"]); bal = MJ["ballast"][string(cg)]
    m = (MJ["base"]["auw_g"] + bal["v66_g"]) / 1000; zcg = MJ["base"]["cg_z"] / 1000
    mass = (m=m, pct=cg, zcg=zcg)
    A = make_aero(der, Float64.(suite["cfd_ge_h_mm"]), Float64.(suite["cfd_ge_CL"]); x_ge=suite["x_ge_mac"], kCL=vc["cruise_CL_factor"], kCD=vc["cruise_CD_factor"], dCL0=Float64(get(vc, "dCL0", 0.0)), dCm0=Float64(get(vc, "dCm0", 0.0)), aero_overrides(vc)...)
    dz = zcg - suite["pts_zref"]; pts = [(Float64(p[1]), Float64(p[2]), Float64(p[3]) + dz) for p in suite["pts"]]
    Vh = Veh(name=vn, m=m, Ixx=sm["Ixx"] * m / mref, Iyy=sm["Iyy"] * m / mref, Izz=sm["Izz"] * m / mref, ZCG=zcg, x_cg=cg / 100, z_T=0.3113 - zcg,
             pts=pts, A=A, Vs=contra[1], Ts=contra[2], Tc=contra[3])
    ctrl = der["ctrl"]; damp = der["damp"]
    P = (Izz=Vh.Izz, y_edf=Float64(suite["edf_y"]), Cn_dr=Float64(ctrl["Cn_dr"]), Cn_r=Float64(damp["Cn_r"]))
    (Vh, mass, P, A, m, cg, zcg)
end
function set_cruise!(suite)
    cr = get(TUNE[], "cruise", Dict{String,Any}())
    CRUISE_H[], CRUISE_V[] = LAW[] == :modular ? (Float64(get(cr, "h_m", suite["cruise_h"])), Float64(get(cr, "v_mps", suite["cruise_V"]))) : (0.085, 12.5)
end
function select_vehicle!(vn)
    DRIVE_CAP_ON[] = true   # tail thrust ceiling = the tail drive's 23 A curve (SNOOPY_DRIVE_CAP=0 disables)
    ESC_RAMP_TAIL[] = 0.0; ESC_RAMP_EDF[] = 0.0; ILIM[] = TAILM.Ilim
    false
end
argval(flag, default) = (i = findfirst(==(flag), ARGS); i === nothing ? default : ARGS[i+1])
function main()
    t_start = time()
    suite = TOML.parsefile(joinpath(SUITE, "config", "suite.toml"))
    ALPHA_OFF[] = deg2rad(Float64(get(suite, "alpha_offset_deg", 0.0)))   # [2026-12-13]
    gates = TOML.parsefile(joinpath(SUITE, "config", "gates.toml"))["gates"]
    vsel = split(argval("--vehicles", "V1"), ","); tsel = split(argval("--tests", join(TORDER, ",")), ",")
    LAW[] = Symbol(argval("--law", "modular")); TUNE[] = TOML.parsefile(joinpath(SUITE, argval("--tune", "config/control_tuned.toml")))
    apply_tune!(); set_cruise!(suite)
    cz = argval("--cruise", ""); isempty(cz) || ((a, b) = parse.(Float64, split(cz, ",")); CRUISE_H[] = a; CRUISE_V[] = b)
    T5_H0[] = CRUISE_H[]; T5_V0[] = CRUISE_V[]
    for kv in split(argval("--set", ""), ","); isempty(kv) && continue; k, v = split(kv, "="); sec = haskey(get(TUNE[], "modular", Dict()), k) ? "modular" : haskey(get(TUNE[], "scheduler", Dict()), k) ? "scheduler" : haskey(get(TUNE[], "sensors", Dict()), k) ? "sensors" : "gains"; TUNE[][sec][k] = parse(Float64, v) end
    K_HT_OVERRIDE[] = parse(Float64, argval("--k-ht", "0")); GAINSET[] = argval("--gains", "dyad"); THETA_FF[] = argval("--theta-ff", "0") == "1"
    run_id = Dates.format(now(), "yyyymmdd-HHMMSS") * (K_HT_OVERRIDE[] != 0 ? "_cand_kht$(round(Int, K_HT_OVERRIDE[]))" : "") * (GAINSET[] != "dyad" ? "_gains_" * GAINSET[] : "") * (LAW[] != :modular ? "_law_" * string(LAW[]) : "") * (THETA_FF[] ? "_cand_thetaff" : "")
    outdir = argval("--out", joinpath(SUITE, "runs", run_id)); mkpath(joinpath(outdir, "traces"))
    IN = load_inputs(); mtxt, MJ, der, vcfg, contra = IN.mtxt, IN.MJ, IN.der, IN.vcfg, IN.contra
    sc = Dict{String,Any}("suite" => "snoopy_flight_regression", "suite_version" => suite["suite_version"], "run_id" => run_id, "host" => gethostname(),
        "timestamp_local" => Dates.format(now(), "yyyy-mm-dd HH:MM:SS"), "tz" => "host local time (America/New_York)", "julia_version" => string(VERSION),
        "inputs" => Dict("mass_cg_json" => suite["mass_cg_json"], "mass_cg_rev" => get(MJ, "rev", "?"), "mass_cg_sha256" => bytes2hex(sha256(mtxt)),
                         "derivatives_json" => suite["derivatives_json"], "cfd_ge_h_mm" => suite["cfd_ge_h_mm"], "cfd_ge_CL" => suite["cfd_ge_CL"]),
        "vehicles" => Dict{String,Any}(), "notes" => String[], "controller_gains" => get(TUNE[], "gains", Dict()), "control_law" => LAW[] == :modular ? "modular ISM -> Mode Manager -> FACS (FlightDirectorCmd) -> PFCS -> OSM, multi-rate 400/100/20 Hz (see ARCHITECTURE.md)" : LAW[] == :retuned ? "retuned (config/control_tuned.toml): HT reference model + theta_ff(h) schedule + K_HP/K_HD/K_HI + speed->pitch coupling" : THETA_FF[] ? "CANDIDATE: TH_TRIM scheduled from theta_trim(h_cmd) (gain set " * GAINSET[] * ")" : GAINSET[] != "dyad" ? "SENSITIVITY: gain set " * GAINSET[] : K_HT_OVERRIDE[] == 0 ? "as-flown snoopy_popup.lua + tuned_gains.json" : "CANDIDATE: + K_HT = $(K_HT_OVERRIDE[]) deg/m height->pitch in GE")
    for vn in vsel
        select_vehicle!(vn)
        vc = vcfg[vn]; Vh, mass, P, A, m, cg, zcg = build_vehicle(vn, vc, suite, MJ, der, contra)
        vres = Dict{String,Any}("label" => vc["label"], "mass" => Dict("m_kg" => m, "cg_pct" => cg, "zcg_m" => zcg, "Ixx" => Vh.Ixx, "Iyy" => Vh.Iyy, "Izz" => Vh.Izz),
                                "ge_corr" => Dict("h_mm" => 1000 .* A.corr_h, "factor" => A.corr_v), "tests" => Dict{String,Any}(), "timing_s" => Dict{String,Any}())
        T = vres["tests"]; tim = vres["timing_s"]
        tm(f, id) = (t0 = time(); r = f(); tim[id] = time() - t0; @printf("  %s %-4s %.1f s\n", vn, id, tim[id]); flush(stdout); r)
        println("== ", vn, ": m = ", round(m; digits=4), " kg, CG ", cg, " % MAC, z_cg ", 1000zcg, " mm; GE corr ", round.(A.corr_v; digits=3)); flush(stdout)
        "T0" in tsel && (T["T0"] = tm(() -> test_T0(Vh, vc, outdir), "T0"))
        "T1" in tsel && (T["T1"] = tm(() -> test_T1(Vh, Int.(vc["cg_corners_pct"]), outdir), "T1"))
        t2 = nothing
        if "T2" in tsel || "T6a" in tsel; t2 = tm(() -> test_T2(vc, mass, outdir), "T2"); "T2" in tsel && (T["T2"] = t2) end
        "T3" in tsel && (T["T3"] = tm(() -> test_T3(Vh, outdir), "T3"))
        "T4" in tsel && (T["T4"] = tm(() -> test_T4(Vh, outdir), "T4"))
        "T5" in tsel && (T["T5"] = tm(() -> test_T5(Vh, outdir), "T5"))
        "T6a" in tsel && (T["T6a"] = tm(() -> test_T6a(vc, mass, t2, P, outdir), "T6a"))
        "T6b" in tsel && (T["T6b"] = tm(() -> test_T6b(Vh, outdir), "T6b"))
        "T7" in tsel && (T["T7"] = tm(() -> test_T7(Vh, outdir), "T7"))
        "T10" in tsel && LAW[] == :modular && (T["T10"] = tm(() -> test_T10(Vh, outdir), "T10"))     # [2026-12-16 GEA]
        apply_gates!(vres, gates, vn)
        if "T9" in tsel && LAW[] == :modular && Float64(get(get(TUNE[], "modular_" * vn, Dict()), "PL_ENABLE", 0.0)) > 0.5      # T9: only where the pitot-lost director is enabled (PL_ENABLE = 1)
            T["T9"] = tm(() -> test_T9(Vh, vc, mass, outdir), "T9"); apply_gates!(vres, gates, vn)
        end
        if !("--no-mission" in ARGS) && LAW[] == :modular
            vres["mission"] = tm(() -> mission_figure8(Vh, vc, mass, outdir), "mission")
            vres["trajectories"] = vcat(export_test_trajectories(outdir, vn), [vres["mission"]["csv"]], haskey(T, "T9") ? [T["T9"]["detail"]["mission"]["csv"]] : String[])
        end
        # T8 runs last: it is driven by the closed-loop traces written above (T2, mission, T4, T5, T6b)
        if "T8" in tsel && all(t -> t in tsel, ("T2", "T4", "T5", "T6b"))
            T["T8"] = tm(() -> test_T8(Vh, vn, outdir), "T8"); apply_gates!(vres, gates, vn)
        end
        sc["vehicles"][vn] = vres
    end
    if LAW[] in (:retuned, :modular)
        tabs = Dict{String,Any}()
        for ((vn_, m_, x_), t_) in THFF_CACHE
            tabs[vn_] = Dict("mass_kg" => m_, "x_cg_mac" => x_, "height_m" => t_[1], "theta_ff_deg_Vref" => t_[2], "de_ff_deg_Vref" => t_[3], "theta_ff_deg_Vref_plus2" => t_[4], "de_ff_deg_Vref_plus2" => t_[5])
        end
        sc["controller"] = Dict("law" => string(LAW[]), "gains" => get(TUNE[], "gains", Dict()), "modular" => get(TUNE[], "modular", Dict()), "scheduler" => get(TUNE[], "scheduler", Dict()), "sensors" => get(TUNE[], "sensors", Dict()), "cruise_h_m" => CRUISE_H[], "trim_tables" => tabs, "V_REF_mps" => CRUISE_V[], "estimator" => Dict("observer_omega_rad_s" => EST_OMEGA[], "latency_comp_s" => EST_TLAT[], "airspeed_filter_s" => EST_VATAU[]))
        open(io -> (tojson(io, sc["controller"]); println(io)), joinpath(outdir, "tuned_gains.json"), "w")
        open(io -> (tojson(io, sc["controller"]); println(io)), joinpath(SUITE, "tuned_gains.json"), "w")
    end
    append!(sc["notes"], [
        "T2/T6a use the calibrated planar takeoff plant (flight_sim_2026-12-12, frozen copy): good for differences between variants; it lifts off ~1.2 s earlier than the Dyad plant (no electrical sag / servo chain).",
        "T2 is gated on the worse of two chains: nominal (SOC 100 %, 6x4) and conservative (SOC 30 %, 7x5).",
        "Takeoff = fixed CAD EDF jets (0.79 fwd / 0.19 up); EDF ramp-off speed-only 8.0 m/s.",
        "Airborne tests (T1, T3-T5, T6b) use the 6-DOF plant: OpenFOAM v6.4 tables + pipeline VLM/OpenFOAM lateral derivatives, ground-effect lift re-calibrated to the 2026-12-11/12 OpenFOAM cruise curve (CL 0.341/0.241/0.200 at 10/60/164 mm).",
        LAW[] == :modular ? "Control law = aerospace-style modular architecture (ISM/Mode Manager/FACS/PFCS/OSM) on a multi-rate scheduler: physics + IMU/EGI 400 Hz, PFCS+OSM 100 Hz, FACS+Mode Manager 20 Hz, ToF 50 Hz/30 ms, pitot 100 Hz/10+15 ms, GPS 10 Hz/100 ms, DroneCAN 7.5 ms + ES08MA II 15 ms dead time, tau 19.3 ms, 269 deg/s. Non-T7 tests use ideal (noise-free) LRUs with the real rates and latencies; cruise $(round(Int, 1000CRUISE_H[])) mm / $(CRUISE_V[]) m/s (config/control_tuned.toml [cruise])." : "Control law = Julia port of snoopy_popup.lua + ArduPlane rate loops with the headless-Dyad tuned_gains.json set (SITL-test gains, not flight-cleared); 25 ms height latency, ES08MA II servo model; deterministic (no noise).",
        "T0 IBIT opens every run: surface sign/sweep/dead-time/slew through the OSM + actuator chain, SERVO 94/95 ownership, ISM LRU rates + fault trips, Mode Manager boot interlocks (IBIT/EDF arm/battery). Flap has no 6-DOF plant model: actuator sweep + mapping only.",
        "Standard mission (trajectories/mission_figure8_V*.csv): T2 planar takeoff spliced at the cruise-height crossing into the closed-loop 6-DOF sortie (capture 110 mm / 14 m/s, 360 deg left + 360 deg right tight pop-up turns, homing turn + pure-pursuit leg back to the launch point, power-off flare, run-out, kinematic water taxi back to the launch point, rest: closed loop since 2026-12-13).",
        "Gusts follow the 2026-12-08 near-surface gate: 1-cos, surface blocking x(1 - exp(-pi z / H)); the unblocked uniform case is reported as INFO only.",
        "T6a yaw: 1-DOF yaw with rudder (Cn_dr in the contra slipstream), aero Cn_r and an estimated hull-keel yaw damping; bow-EDF lateral offset 70 mm [EST]. Roll from asymmetric EDF thrust is not modelled.",
        "Water contact in the 6-DOF plant is a spring-damper with friction 0.25 (planing drag/lift estimate) at the float, hull, tail and bow points; touchdown loads are indicative only."])
    prevpath = argval("--compare", "")
    if prevpath == ""
        cands = sort([d for d in readdir(joinpath(SUITE, "runs")) if d != "latest" && d != basename(outdir) && isfile(joinpath(SUITE, "runs", d, "scorecard.json"))])
        prevpath = isempty(cands) ? "" : joinpath(SUITE, "runs", cands[end], "scorecard.json")
    end
    prev = prevpath == "" ? nothing : parsejson(read(prevpath, String))
    sc["runtime_s"] = time() - t_start
    sc["compared_with"] = prevpath == "" ? nothing : relpath(prevpath, SUITE)
    open(io -> (tojson(io, sc); println(io)), joinpath(outdir, "scorecard.json"), "w")
    open(io -> write_report(io, sc, gates, prev, prevpath == "" ? "" : relpath(prevpath, SUITE)), joinpath(outdir, "REGRESSION_REPORT.md"), "w")
    if !haskey(ENV, "SNOOPY_NOLATEST")   # TAIL-CLOSURE patch: parallel case runs skip the runs/latest copy
    lat = joinpath(SUITE, "runs", "latest"); rm(lat; force=true, recursive=true); cp(outdir, lat)
    end
    for vn in vsel; println(vn, " overall: ", sc["vehicles"][vn]["status"], "  ", join([t * "=" * sc["vehicles"][vn]["tests"][t]["status"] for t in TORDER if haskey(sc["vehicles"][vn]["tests"], t)], " ")) end
    if "--print" in ARGS
        for vn in vsel, (tid, tr) in sort(collect(sc["vehicles"][vn]["tests"]); by=first)
            println("[", vn, " ", tid, " ", tr["status"], "] ", join(["$(k)=$(v isa Real ? round(v; sigdigits=4) : v)" for (k, v) in sort(collect(tr["metrics"]); by=first) if v isa Real || v isa Bool], " "))
        end
    end
    @printf("runtime %.1f s -> %s\n", sc["runtime_s"], outdir)
end
if abspath(PROGRAM_FILE) == abspath(@__FILE__)
    main()
end
