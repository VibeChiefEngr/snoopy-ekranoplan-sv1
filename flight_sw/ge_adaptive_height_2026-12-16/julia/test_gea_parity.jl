# Replays the SV1 golden vectors (recorded from the full closed-loop simulator, 2026-12-16) through this standalone Julia reference.
# usage: julia julia/test_gea_parity.jl     (exit 1 on any mismatch > 1e-9)
using TOML
const HERE = @__DIR__
include(joinpath(HERE, "gea_types.jl")); include(joinpath(HERE, "gea_core.jl")); include(joinpath(HERE, "gea_hrm.jl")); include(joinpath(HERE, "gea_shm.jl"))
C = TOML.parsefile(joinpath(HERE, "..", "config", "gea_sv1.toml"))
K = merge(C["ge_adaptive"], C["speed_height_mix"]); ES = C["sensors"]; T = C["trim"]
function readcsv(p)
    L = readlines(p); h = split(L[1], ",")
    [Dict(String(h[i]) => (x == "nan" ? NaN : parse(Float64, x)) for (i, x) in enumerate(split(l, ","))) for l in L[2:end] if !isempty(l)]
end
d(a, b) = (isnan(a) && isnan(b)) ? 0.0 : (isnan(a) || isnan(b)) ? Inf : abs(a - b)
const TOL = 1e-9; nfail = 0; worst = 0.0
G = joinpath(HERE, "..", "golden")
for sc in ("t10_seastate", "t10_lgust_low")      # estimators, sample by sample
    R = readcsv(joinpath(G, "SV1_gea_est_$sc.csv")); E = gea_est_init(ES, R[1]["x"], R[1]["y1"]); m = 0.0
    for q in R[2:end]
        if q["kind"] == 1
            rm = gea_innov_filter!(E, q["x"]); c, s = gea_wave_update!(E, rm); m = max(m, d(rm, q["y1"]), d(c, q["y2"]), d(s, q["y3"]))
        else
            g, s = gea_gust_update!(E, q["x"]); m = max(m, d(g, q["y1"]), d(s, q["y2"]))
        end
    end
    global worst = max(worst, m); m > TOL && (global nfail += 1)
    println(rpad("est:$sc", 24), m <= TOL ? "PASS" : "FAIL", "  samples ", length(R) - 1, "  max |d| ", m)
end
for sc in ("t10_seastate", "t10_tofdrop", "t10_tofbias", "t10_pitotdrop", "t10_speedstep", "t10_lgust_low")   # manager + mixing, frame by frame
    R = readcsv(joinpath(G, "SV1_$sc.csv")); H = HrmState(); vcs = NaN; m = 0.0
    for r in R
        B = IsmBus(phi_est = r["phi"], v_est = r["v_est"], tof_ok = r["tof_ok"] == 1, imu_ok = r["imu_ok"] == 1, synth_airspeed = r["synth"] == 1, pitot_lost = r["pitot_lost"] == 1,
                   pitot_lost_latched = r["pl_latched"] == 1, n_tof_reseed = round(Int, r["n_tof_reseed"]), tof_rej_rate = r["tof_rej_rate"], wave_amp_est = r["wave_amp_est"], gust_u_rms = r["gust_u_rms"])
        FD = FlightDirectorCmd(low_ok = r["low_ok"] == 1, power_cut = r["pcut"] == 1)
        cruise = r["mode"] == 4; M = ModeState(mode = cruise ? :CRUISE_HEADING_HOLD : :OTHER); F = TurnState(tph = round(Int, r["tph"]))
        (cruise || r["mode"] == 5) && hrm_step!(H, B, FD, M, F, K, r["h_cmd"], r["t"], r["dt"])
        pit_ok = !(B.synth_airspeed || B.pitot_lost || B.pitot_lost_latched) && F.tph == 0 && cruise
        _, vcs, vref = shm_vcmd(vcs, K, r["v_cmd"], pit_ok, cruise, r["dt"])
        href = r["hauth"] == 1 ? r["h_ref"] : r["h_est"]
        de = shm_de_ff(T, K, href, r["v_est"], r["hauth"] == 1 ? vref : NaN)
        m = max(m, d(H.dh, r["hrm_dh"]), d(H.dhd, r["hrm_dhd"]), d(Float64(H.on), r["hrm_on"]), d(Float64(H.reason), r["hrm_reason"]), d(H.floor, r["hrm_floor"]), d(vref, r["v_ref"]), d(de, r["de_ff"]))
    end
    global worst = max(worst, m); m > TOL && (global nfail += 1)
    println(rpad(sc, 24), m <= TOL ? "PASS" : "FAIL", "  frames ", length(R), "  max |d| ", m)
end
println("SV1 Julia reference vs golden: ", nfail == 0 ? "PASS" : "FAIL", "  max |d| = ", worst)
exit(nfail == 0 ? 0 : 1)
