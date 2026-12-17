println("cost at truth: ", obj([0.8, 0.045], nothing), "  at refit: ", obj(xr, nothing))
for kg in (0.7, 0.8, 0.9), cx in (0.040, 0.045, 0.050); println(kg, " ", cx, " ", round(obj([kg, cx], nothing))); end
t1 = time()
o2 = solve(OptimizationProblem(optf, xr, nothing), NelderMead(); maxiters = 2000, g_tol = 1e-6)
println("NM restart: ", o2.u, " cost ", o2.objective, " iters ", o2.stats.iterations, " ", time() - t1, " s")
