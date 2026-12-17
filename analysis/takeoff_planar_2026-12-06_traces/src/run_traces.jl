# Water-takeoff time traces for Project Snoopy.
# First reproduces the Dec 5 1.658 kg 7x5 cases, then reruns at v6.6 mass/CG/Iyy.
include(joinpath(@__DIR__, "takeoff_planar.jl"))

ROOT = joinpath(@__DIR__, "..")
OUT  = joinpath(ROOT, "outputs")
mkpath(OUT)

# v6.6 CAD roll-up, 45% MAC, LW-PLA hull
const V66_7X5 = (m=1.7758, Iyy=0.1839, x_cg=0.45, z_cg=0.0788)
const V66_6X4 = (m=1.7669, Iyy=0.1820, x_cg=0.45, z_cg=0.0780)
# Dec 5 confirmation set (v6.1 roll-up as in takeoff_planar.jl defaults)
const OLD     = (m=1.658,  Iyy=0.1717, x_cg=0.447, z_cg=0.082)

# Expected Dec 5 published numbers (7x5 full model) for a sanity check
const EXPECTED = Dict(
    "old_7x5_s100_de-25"  => (t=1.99, dist=11.6, V=10.1, hump=3.8, TD=2.99),
    "old_7x5_s30_de-25"   => (t=2.45, dist=13.4, V=9.6,  hump=3.7, TD=2.56),
    "old_7x5_s100_de0"    => (t=3.06, dist=23.1, V=13.3, hump=4.3, TD=2.40),
    "old_7x5_s30_de0"     => (t=3.71, dist=25.3, V=12.2, hump=4.3, TD=2.05),
    "old_7x5_s30_rearonly_de-25" => (t=4.13, dist=21.7, V=9.7, hump=3.8, TD=1.64),
)

masskw(ms) = (m=ms.m, Iyy=ms.Iyy, x_cg=ms.x_cg, z_cg=ms.z_cg)

function make_cfg(; mass, soc, de, edf_on=true, contra_scale=1.23)
    Cfg(; masskw(mass)...,
        contra_scale=contra_scale, soc=soc, edf_on=edf_on,
        de_fn = t -> deg2rad(de))
end

const CASES = [
    # --- old mass confirmation, 7x5 ---
    (id="old_7x5_s100_de-25", label="Full battery, elev −25°",
     short="Full batt, −25°", group="old", mass=OLD, soc=:s100, de=-25,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="old_7x5_s30_de-25", label="30% battery, elev −25°",
     short="30% batt, −25°", group="old", mass=OLD, soc=:s30, de=-25,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="old_7x5_s100_de0", label="Full battery, elev 0°",
     short="Full batt, 0°", group="old", mass=OLD, soc=:s100, de=0,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="old_7x5_s30_de0", label="30% battery, elev 0°",
     short="30% batt, 0°", group="old", mass=OLD, soc=:s30, de=0,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="old_7x5_s30_rearonly_de-25", label="Rear prop only (EDFs failed), elev −25°",
     short="Rear prop only, −25°", group="old", mass=OLD, soc=:s30, de=-25,
     edf_on=false, contra_scale=1.23, prop="7x5"),
    # --- v6.6 7x5 ---
    (id="v66_7x5_s100_de-25", label="Full battery, elev −25°",
     short="Full batt, −25°", group="v66", mass=V66_7X5, soc=:s100, de=-25,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="v66_7x5_s30_de-25", label="30% battery, elev −25°",
     short="30% batt, −25°", group="v66", mass=V66_7X5, soc=:s30, de=-25,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="v66_7x5_s100_de0", label="Full battery, elev 0°",
     short="Full batt, 0°", group="v66", mass=V66_7X5, soc=:s100, de=0,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="v66_7x5_s30_de0", label="30% battery, elev 0°",
     short="30% batt, 0°", group="v66", mass=V66_7X5, soc=:s30, de=0,
     edf_on=true, contra_scale=1.23, prop="7x5"),
    (id="v66_7x5_s30_rearonly_de-25", label="Rear prop only (EDFs failed), elev −25°",
     short="Rear prop only, −25°", group="v66", mass=V66_7X5, soc=:s30, de=-25,
     edf_on=false, contra_scale=1.23, prop="7x5"),
    # --- v6.6 6x4 worst case ---
    (id="v66_6x4_s30_de-25", label="6×4, 30% battery, elev −25°",
     short="6×4, 30% batt, −25°", group="v66_6x4", mass=V66_6X4, soc=:s30, de=-25,
     edf_on=true, contra_scale=1.0, prop="6x4"),
]

fs(x, digits=5) = isnan(x) ? "" : string(round(x, digits=digits))

function write_trace(path, rows)
    open(path, "w") do io
        println(io, join(TRACE_HEADER, ","))
        for r in rows
            print(io, @sprintf("%.5f", r[1]))
            for v in r[2:end]
                print(io, ",", @sprintf("%.8g", v))
            end
            println(io)
        end
    end
end

function main()
n_ok = 0
n_chk = 0
md_lines = String[]
sum_rows = String[]

for c in CASES
    println("=== ", c.id, " ===")
    C = make_cfg(mass=c.mass, soc=c.soc, de=c.de, edf_on=c.edf_on, contra_scale=c.contra_scale)
    r = run(C; T=10.0, dt=0.0005, log_dt=0.01, after_lift=0.7)
    csv = joinpath(OUT, "trace_$(c.id).csv")
    write_trace(csv, r[:rows])
    println("  ", fmt(r), "  n=", length(r[:rows]), "  -> ", csv)

    match = ""
    if haskey(EXPECTED, c.id)
        n_chk += 1
        e = EXPECTED[c.id]
        ok = isapprox(r[:lift], e.t; atol=0.05) &&
             isapprox(r[:dist], e.dist; atol=0.15) &&
             isapprox(r[:vlo], e.V; atol=0.15) &&
             isapprox(r[:humpV], e.hump; atol=0.15) &&
             isapprox(r[:hump_TD], e.TD; atol=0.05)
        if ok
            n_ok += 1
            match = "MATCH"
        else
            match = @sprintf("MISMATCH exp t=%.2f dist=%.1f V=%.1f hump=%.1f TD=%.2f",
                             e.t, e.dist, e.V, e.hump, e.TD)
        end
        println("  confirm: ", match)
    end

    push!(sum_rows, join([
        c.id, c.group, c.prop, "\""*c.label*"\"", "\""*c.short*"\"",
        string(c.mass.m), string(c.soc), string(c.de), string(c.edf_on),
        string(c.contra_scale), string(c.mass.Iyy), string(c.mass.x_cg), string(c.mass.z_cg),
        fs(r[:hump_t],5), fs(r[:hump_x],4), fs(r[:humpV],4), fs(r[:hump_TD],4),
        fs(r[:min_TD_water],4), fs(r[:min_TD_total],4),
        fs(r[:lift],5), fs(r[:dist],4), fs(r[:vlo],4),
        fs(r[:nose_in],5), fs(r[:minth],3), fs(r[:maxth],3), fs(r[:maxh],4),
        string(length(r[:rows])), match
    ], ","))
    push!(md_lines, "| $(c.id) | $(c.mass.m) kg | $(fmt(r)) | $match |")
end

summary_path = joinpath(OUT, "takeoff_trace_summary.csv")
open(summary_path, "w") do io
    println(io, "id,group,prop,label,short,mass_kg,soc,elev_deg,edf_on,contra_scale,Iyy,x_cg,z_cg,hump_t_s,hump_x_m,hump_V_mps,hump_TD,min_TD_water,min_TD_total,lift_t_s,lift_x_m,lift_V_mps,nose_in_s,theta_min_deg,theta_max_deg,max_h_keel_m,n_samples,match_old")
    for row in sum_rows
        println(io, row)
    end
end

md_path = joinpath(OUT, "takeoff_traces.md")
open(md_path, "w") do io
    println(io, "# Project Snoopy water-takeoff time traces")
    println(io)
    println(io, "Julia planar model (planing + EDF-assist + slipstream). First confirms the Dec 5 1.658 kg 7×5 numbers, then reruns at v6.6 mass (7×5 1.7758 kg, 6×4 1.7669 kg), CG 45% MAC.")
    println(io)
    println(io, "| id | mass | result | vs Dec 5 |")
    println(io, "|---|---|---|---|")
    for line in md_lines
        println(io, line)
    end
    println(io)
    println(io, "Old-mass confirmation: $n_ok / $n_chk cases matched the Dec 5 table (tol 0.05 s / 0.15 m / 0.15 m/s / 0.05 T/D).")
end

println("\nWrote $summary_path")
println("Old-mass confirmation: $n_ok / $n_chk matched.")
if n_ok != n_chk
    @warn "Some confirmation cases did not match the Dec 5 table."
end
end

main()
