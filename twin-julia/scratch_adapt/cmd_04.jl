include("<repo>/twin-julia/src/electrical.jl")
include("<repo>/twin-julia/src/adaptive_height.jl")
TAV = tail_full(15.0, 15.2).T
trWT = trim(2; V = 15.0, h_te = 0.05, Tmax = TAV)
global RES = Dict()
for (nm, A) in (("calm", 0.0015), ("light chop", 0.006))
  for en in (false, true)
    S = HeightScheduler(enabled = en)
    sol, S = run_adaptive(sys, trWT, S; wave_amp = A, gust = (10.0, 1.0), T = 40.0, Tmax = TAV)
    h = sol[sys.aero.h_te]; LD = sol[sys.aero.L] ./ sol[sys.aero.Dr]
    RES[(nm,en)] = (sol, S)
    println(@sprintf("%-10s sched=%-5s min clearance %.1f mm, mean %.1f mm, mean L/D %.2f, final h_cmd %.1f mm, Hs_est %.1f mm gust_est %.2f", nm, en, 1000minimum(h), 1000mean(h), mean(LD), 1000S.hcmd, 1000S.Hs, S.gust))
  end
end
