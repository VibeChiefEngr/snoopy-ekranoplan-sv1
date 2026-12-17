# run_adaptive.jl - minimal off-by-default adaptive-height demo: calm pond vs light chop + gusty (1 m/s gust at t=10 s).
# Run: julia --project=. scripts/run_adaptive.jl      (rough-water sea-state study is deferred to the "run" phase)
ENV["GKSwstype"] = "100"
include(joinpath(@__DIR__, "..", "src", "OrlyonokTwin.jl"))
using .OrlyonokTwin
include(joinpath(@__DIR__, "..", "src", "analysis.jl"))
using Plots, Statistics
plane, sys = build_model()
include(joinpath(@__DIR__, "..", "src", "electrical.jl"))
include(joinpath(@__DIR__, "..", "src", "adaptive_height.jl"))

TAV = tail_full(15.0, 15.2).T
trWT = trim(2; V = 15.0, h_te = 0.05, Tmax = TAV)
global RES = Dict(); ER = IOBuffer(); say(a...) = (println(a...); println(ER, a...))
for (nm, A, g0) in (("calm pond", 0.0015, 0.0), ("light chop + gusty", 0.006, 0.8))
  for en in (false, true)
    S = HeightScheduler(enabled = en)
    sol, S = run_adaptive(sys, trWT, S; gust0 = g0, wave_amp = A, gust = (10.0, 1.0), T = 40.0, Tmax = TAV)
    h = sol[sys.aero.h_te]; LD = sol[sys.aero.L] ./ sol[sys.aero.Dr]
    RES[(nm,en)] = (sol, S)
    say(@sprintf("%-10s sched=%-5s min clearance %.1f mm, mean %.1f mm, mean L/D %.2f, final h_cmd %.1f mm, Hs_est %.1f mm gust_est %.2f", nm, en, 1000minimum(h), 1000mean(h), mean(LD), 1000S.hcmd, 1000S.Hs, S.gust))
  end
end
using Plots
PL = joinpath(@__DIR__, "..", "plots")
p = plot(layout = (2,1), size = (900, 650))
for (k,(nm,en)) in enumerate([(a,b) for a in ("calm pond","light chop + gusty") for b in (false,true)])
  sol, S = RES[(nm,en)]
  c = nm == "calm pond" ? :steelblue : :darkorange
  plot!(p[1], sol.t, 1000sol[sys.aero.h_te], color = c, ls = en ? :solid : :dash, lw = en ? 2 : 1.2, label = nm * (en ? " - scheduled" : " - fixed 50 mm"))
  en && plot!(p[2], [l.t for l in S.log], [1000l.hcmd for l in S.log], color = c, lw = 2, label = nm * " h_cmd")
end
hline!(p[1], [20], color = :red, ls = :dot, label = "20 mm floor"); ylabel!(p[1], "trailing-edge clearance [mm]"); title!(p[1], "Adaptive height hook (off by default): calm vs light chop", titlefontsize = 11)
ylabel!(p[2], "h_cmd [mm]"); xlabel!(p[2], "t [s]"); ylims!(p[2], 40, 105)
savefig(p, joinpath(PL, "9_adaptive_height_demo.png"))

write(joinpath(@__DIR__, "..", "results_adaptive.txt"), String(take!(ER)))
