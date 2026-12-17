include("stab.jl")
using Plots; gr()
default(size=(900, 560), dpi=130, legend=:best, framestyle=:box, grid=true)
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
cfgs = [(:lw_design, "LW design 1363 g"), (:v4, "v4 hull 1534 g"), (:v4_optB, "v4 hull + Option B 1709 g")]
pcts = collect(30.0:2.0:70.0)
Vs = [9.0, 10.0, 12.0]; hcs_trim = [0.15, 0.30]
hcs_np = [0.10, 0.15, 0.20, 0.30, 0.50, 0.70, 1.00]
with_x(mp, x) = MassProps(mp.m, x, mp.y, mp.z, mp.Ixx, mp.Iyy, mp.Izz, mp.Ixz)
results = Dict()
open(joinpath(OUT, "cg_scan.csv"), "w") do io
    println(io, "config,mass_g,cg_pctMAC,cg_mm,min_NP_pctMAC,min_SM_pitch_pctMAC,max_abs_elevator_deg,max_abs_tail_CL,max_wing_CL,min_clearance_mm,max_real_eig_all,max_real_eig_h015_V10,flags")
    for (c, lab) in cfgs
        mp0 = massprops(config_rows(c))
        for p in pcts
            mp = with_x(mp0, x_of_pct(p / 100))
            nps = [pm_ for pm_ in (100 * pct_mac(np_cg(mp, hc * MAC).x) for hc in hcs_np)]
            push!(nps, 100 * pct_mac(np_cg(mp, 1.0; ground=false).x))
            npmin = minimum(nps); smin = npmin - p
            maxde = 0.0; maxclt = 0.0; maxclw = 0.0; minclr = Inf; maxre = -Inf; maxre_ref = NaN; fl = Set{String}()
            for V in Vs, hc in hcs_trim
                tr = trim(V, hc * MAC, mp)
                ev = eigen_at(tr, mp)
                maxde = max(maxde, abs(tr.de)); maxclt = max(maxclt, abs(tr.CLt)); maxclw = max(maxclw, tr.CLw)
                minclr = min(minclr, tr.clr); maxre = max(maxre, maximum(real.(ev.λ)))
                (V == 10.0 && hc == 0.15) && (maxre_ref = maximum(real.(ev.λ)))
                for f in split(tr.flags, ","); isempty(f) || push!(fl, f); end
            end
            results[(c, p)] = (npmin=npmin, smin=smin, maxde=maxde, maxclt=maxclt, maxclw=maxclw, minclr=minclr, maxre=maxre, maxre_ref=maxre_ref, flags=join(sort(collect(fl)), ";"))
            @printf(io, "%s,%.1f,%.0f,%.1f,%.1f,%.1f,%.2f,%.3f,%.3f,%.1f,%.4f,%.4f,\"%s\"\n", c, mp.m * 1000, p, 1000 * x_of_pct(p / 100), npmin, smin, maxde, maxclt, maxclw, 1000minclr, maxre, maxre_ref, join(sort(collect(fl)), ";"))
        end
        println("cg scan done: ", c)
    end
end
# ---------- derive limits ----------
function limits(c)
    ok_aft = [p for p in pcts if results[(c, p)].smin >= 5.0]
    ok_tr = [p for p in pcts if results[(c, p)].maxde <= 15.0 && results[(c, p)].maxclt <= 0.8]
    (aft_sm=isempty(ok_aft) ? NaN : maximum(ok_aft), fwd_trim=isempty(ok_tr) ? NaN : minimum(ok_tr), aft_trim=isempty(ok_tr) ? NaN : maximum(ok_tr))
end
for (c, _) in cfgs
    l = limits(c); @printf("%s: aft limit (SM>=5%% everywhere incl. OGE) %.0f%% MAC ; trim-authority window %.0f..%.0f%% MAC\n", c, l.aft_sm, l.fwd_trim, l.aft_trim)
end
col = [:blue, :red, :green]
p = plot(xlabel="CG [% MAC]", ylabel="largest |elevator| over V=9-12 m/s, h/c=0.15/0.30 [deg]", title="Elevator needed vs CG")
for (k, (c, lab)) in enumerate(cfgs); plot!(p, pcts, [results[(c, q)].maxde for q in pcts], lw=3, m=:o, c=col[k], label=lab); end
hline!(p, [DE_MAX], c=:black, ls=:dash, label="assumed throw $(Int(DE_MAX)) deg"); hline!(p, [15.0], c=:gray, ls=:dot, label="15 deg (25 % reserve)")
savefig(p, joinpath(OUT, "cg_scan_elevator.png"))
p = plot(xlabel="CG [% MAC]", ylabel="min pitch static margin over h/c 0.1..1 and OGE [% MAC]", title="Pitch static margin vs CG (worst case over height)")
for (k, (c, lab)) in enumerate(cfgs); plot!(p, pcts, [results[(c, q)].smin for q in pcts], lw=3, m=:o, c=col[k], label=lab); end
hline!(p, [5.0], c=:black, ls=:dash, label="5 % requirement"); hline!(p, [0.0], c=:red, label="neutral")
savefig(p, joinpath(OUT, "cg_scan_static_margin.png"))
p = plot(xlabel="CG [% MAC]", ylabel="largest eigenvalue real part [1/s]", title="Dynamic stability vs CG (V=9,10,12 m/s; h/c=0.15,0.30)")
for (k, (c, lab)) in enumerate(cfgs); plot!(p, pcts, [results[(c, q)].maxre for q in pcts], lw=3, m=:o, c=col[k], label=lab); end
hline!(p, [0.0], c=:black, label="")
savefig(p, joinpath(OUT, "cg_scan_eigen.png"))
println("done cgband")
