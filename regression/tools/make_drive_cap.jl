# Generate the V1 tail-drive thrust ceiling curve (curves/tail_drive_lim23_V1.csv) from the T8 power-chain twin.
# WHY (2026-12-14, branch sv1-tail-margin-2026-12-14): V1's 6-DOF / planar-takeoff plant used the uncapped contra thrust table x 1.23 at full throttle, while T8
# delivers that demand with the tail motor + APC prop drive at the ESC-firmware 23 A limit. At full throttle the plant over-stated the drive by up to 0.35 N (3-4 %),
# which T8.tail_deficit reported as 0.139 N (WARN). This closes the gap with a plant tail-thrust ceiling from the same twin.
# Ceiling T_max(V) = tail_need(inf thrust, V) at ILIM = TAILM.Ilim = 23 A: the thrust at the ESC current-limit speed (src/dyad_power_tests.jl). No new physics.
# usage: julia tools/make_drive_cap.jl [out_csv]
include(joinpath(@__DIR__, "..", "run_regression.jl"))
let out = length(ARGS) >= 1 ? ARGS[1] : joinpath(SUITE, "curves", "tail_drive_lim23_V1.csv")
    select_tail_esc!("V1")
    ILIM[] = TAILM.Ilim
    Vs = collect(0.0:0.25:20.0)
    Ts = [tail_need(1.0e3, V)[1] for V in Vs]
    open(out, "w") do io
        println(io, "V,Tmax")
        for (V, T) in zip(Vs, Ts); println(io, V, ",", round(T; digits=5)) end
    end
    h = bytes2hex(sha256(read(out)))
    src = bytes2hex(sha256(read(joinpath(SUITE, "src", "dyad_power_tests.jl"))))
    open(out * ".meta.json", "w") do io
        println(io, "{\n  \"file\": \"", basename(out), "\",\n  \"sha256\": \"", h, "\",\n  \"generator\": \"tools/make_drive_cap.jl\",",
                "\n  \"inputs\": {\"src/dyad_power_tests.jl sha256\": \"", src, "\", \"ILIM_A\": ", ILIM[], ", \"motor\": \"tail motor (Ke=1/178.02, R=0.074, I0=1.2 A) [DATASHEET, propulsion_trade_2026-12-07]\", \"prop\": \"APC prop PER3 table x 0.92 installed derate [DATASHEET x ESTIMATE]\", \"limit\": \"ESC 23 A [ESTIMATE/ESC setting]\"},",
                "\n  \"columns\": [\"V_airspeed_mps\", \"Tmax_N\"],\n  \"note\": \"plant tail-thrust ceiling\"\n}")
    end
    println("wrote ", out, " (", length(Vs), " points) sha256 ", h)
end
