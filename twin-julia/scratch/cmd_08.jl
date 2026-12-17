let
sT = solve(make_problem(sys, trWT; tspan = (0.0, 12.0),
        pars = vcat(GAINS, truth, [sys.ctrl.h_step => 0.015, sys.ctrl.t_step => 2.0])), Tsit5(); reltol = 1e-8, abstol = 1e-10)
lg = make_log(sT, sys)
global log2 = lg
s1, r1, pr = replay(sys, trWT, lg; pars = truth)
println("no-gust: cost at truth ", cost(r1), " (noise floor ~", 3nrow(lg), ")")
s0, r0, _ = replay(sys, trWT, lg)
println("no-gust: cost nominal ", cost(r0))
end
