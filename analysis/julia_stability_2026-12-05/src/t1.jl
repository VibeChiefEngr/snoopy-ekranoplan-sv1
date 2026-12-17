include("aero.jl")
chk()
@printf("a_w_free(Helmbold, half-chord sweep)=%.3f  a_t_free=%.3f  CMA_HULL=%.4f /rad  datcom eps_alpha=%.3f\n", A_W_FREE, A_T_FREE, CMA_HULL, datcom_eps_alpha())
for h in (0.1, 0.15, 0.3, 0.6, 1.0)
    ht = h * MAC
    @printf("h/c=%.2f  analytic NP(GE)=%.1f%%MAC  eps_a=%.3f  aw=%.2f\n", h, 100pct_mac(analytic_np(ht).x), analytic_np(ht).eps, analytic_np(ht).aw)
end
a = analytic_np(1.0; ground=false); @printf("OGE analytic NP=%.1f%% MAC eps_a=%.3f (horseshoe)\n", 100pct_mac(a.x), a.eps)
t = @elapsed begin; r = aero(6.0, 0.036); end
@printf("first eval %.2f s; CL=%.3f Cm_te=%.3f\n", t, sum(r.Fz) / (0.5SREF), sum(r.My) / (0.5SREF * MAC))
t = @elapsed begin; r = aero(7.0, 0.036); end
@printf("second eval (new lattice) %.2f s\n", t)
