# Pipeline MEDIUM stage (d): Julia EDF-assist/planing water-takeoff cases at the CAD roll-up mass/CG/Iyy from work/params.json.
# usage: julia takeoff_pipeline.jl <takeoff_planar.jl> <takeoff_in.txt> <out.csv>      (takeoff_in.txt = key=value lines written by lib/stages.py)
# The thrust tables are read by takeoff_planar.jl from  <dir of takeoff_planar.jl>/../outputs/thrust_vs_airspeed*.csv  (the remote job ships them).
include(abspath(ARGS[1]))
using Printf
kv = Dict{String,Float64}()
for l in eachline(ARGS[2]); isempty(strip(l)) && continue; k, v = split(l, "="); kv[strip(k)] = parse(Float64, strip(v)); end
mass = (m=kv["m"], Iyy=kv["Iyy"], x_cg=kv["x_cg_frac"], z_cg=kv["z_cg"], z_T=get(kv, "z_T", 0.229))     # z_T = thrust line above the CG from the CAD roll-up
cases = [("s100_de-25", :s100, -25, true), ("s30_de-25", :s30, -25, true), ("s100_de0", :s100, 0, true), ("s30_de0", :s30, 0, true), ("s30_rearonly_de-25", :s30, -25, false),
         ("dyadspec_s100_de-25", :s100, -25, true)]      # Dyad v4 'spec' physics (no planing / water-drag moment / slipstream / EDF-assist; wing aero gated off below 0.02 m): shows what the extra physics buys
open(ARGS[3], "w") do io
    println(io, "case,lift_t_s,dist_m,V_lift_mps,hump_V,hump_TD,theta_max_deg,theta_min_deg,nose_in")
    for (id, soc, de, edf) in cases
        C = id == "dyadspec_s100_de-25" ? Cfg(; mass..., contra_scale=1.0, soc=soc, edf_on=edf, de_fn=t -> deg2rad(de), planing=false, drag_moment=false, slip=false, aero_gate=:spec, edf_lines=false) : Cfg(; mass..., contra_scale=get(kv, "contra_scale", 1.23), soc=soc, edf_on=edf, de_fn=t -> deg2rad(de))
        r = run(C)
        @printf(io, "%s,%.3f,%.2f,%.3f,%.2f,%.3f,%.2f,%.2f,%s\n", id, r[:lift], r[:dist], r[:vlo], r[:humpV], r[:hump_TD], r[:maxth], r[:minth], isnan(r[:nose_in]) ? "no" : "yes")
        flush(io)
    end
end
