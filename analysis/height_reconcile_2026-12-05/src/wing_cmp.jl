include("stab.jl")
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
open(joinpath(OUT,"wing_cmp_julia.csv"),"w") do io
println(io,"hte_over_c,hc_ac,CLwing,K,xcp_minus_xac_over_c")
f = aero(5.0, 1.0; which=:wing, ground=false); CLf = sum(f.Fz)/SQ
for hc in [0.05,0.10,0.15,0.20,0.30,0.40,0.60,0.9,1.5]
    a = aero(5.0, hc*MAC; which=:wing)
    CL = sum(a.Fz)/SQ
    # moment about the AC (x_ac_w, at AC height) : use moment_about
    M = moment_about(a, (XAC_W, 0.0))   # about AC in body axes (z=0 plane) ; My nose-up positive per rho=U=1
    xcp = -(M/(SQ*MAC))/CL*0 + (-(M)/ (sum(a.Fz)) )/MAC
    hcac = hc + 0.75*sin(5*D2R)
    @printf("hTE/c=%.2f hAC/c=%.3f CL=%.4f K=%.3f xcp-xac=%+.3f\n", hc, hcac, CL, CL/CLf, xcp)
    @printf(io,"%.3f,%.4f,%.5f,%.4f,%.4f\n", hc, hcac, CL, CL/CLf, xcp)
end
@printf("free CL=%.4f\n", CLf)
end
