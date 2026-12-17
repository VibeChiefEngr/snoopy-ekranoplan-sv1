# Takeoff with flap deflection added (v6.6 7x5, 30% battery worst case, mass 1.7758 kg) for each flap/aileron split.
include(joinpath(@__DIR__,"takeoff_planar_flap.jl"))
using DelimitedFiles
const V66=(m=1.7758,Iyy=0.1839,x_cg=0.45,z_cg=0.0788)
P=readdlm(joinpath(@__DIR__,"..","outputs","flap_params.csv"),',';skipstart=1)   # split,y_break,delta,dCL,dCm,dCD,area_ratio
function cfg(; de=-25, soc=:s30, dCL=0.0,dCm=0.0,dCD=0.0, psi=0.8, clmax=1.2, eta_f=0.0, ge=true, kdl=1.0, kdd=1.0, edf_on=true)
    Cfg(; V66..., contra_scale=1.23, soc=soc, edf_on=edf_on, de_fn=t->deg2rad(de), dCL_f=kdl*dCL, dCm_f=kdl*dCm, dCD_f=kdd*dCD, psi_max=psi, CLmax_w=clmax, eta_par_f=eta_f, ge_flap=ge)
end
function summarize(r)
    (lift=r[:lift], dist=r[:dist], vlo=r[:vlo], humpV=r[:humpV], hump_TD=r[:hump_TD], maxth=r[:maxth], minth=r[:minth], nose_in=r[:nose_in])
end
io=open(joinpath(@__DIR__,"..","outputs","takeoff_flap_cases.csv"),"w")
println(io,"group,split,delta_deg,de_deg,soc,variant,t_lift_s,dist_m,V_lift_mps,hump_V,hump_TD,theta_max_deg,theta_min_deg,nose_in")
function emit(group,split,delta,de,soc,variant,r)
    s=summarize(r); println(io,join([group,split,delta,de,soc,variant,round(s.lift,digits=3),round(s.dist,digits=2),round(s.vlo,digits=3),round(s.humpV,digits=2),round(s.hump_TD,digits=3),round(s.maxth,digits=2),round(s.minth,digits=2),isnan(s.nose_in) ? "no" : "yes"],","))
end
splits=unique(P[:,1])
for sp in splits, i in 1:size(P,1)
    P[i,1]==sp || continue
    δ=P[i,3]; dCL,dCm,dCD,ar=P[i,4],P[i,5],P[i,6],P[i,7]
    for de in (-25,-10,0), soc in (:s30,:s100)
        r=run(cfg(;de=de,soc=soc,dCL=dCL,dCm=dCm,dCD=dCD);T=6.0); emit("main",sp,δ,de,String(soc),"baseline-assumptions",r)
    end
end
# sensitivities: current split and the largest-flap split, flap 15 and 30 deg, de -25 and 0, s30
for sp in ("S274 (current)","S337 (wood CAD)","S370","S400","FLAPERON (full span)"), δ in (15.0,30.0), de in (-25,0)
    i=findfirst(k->P[k,1]==sp && P[k,3]==δ, 1:size(P,1)); dCL,dCm,dCD,ar=P[i,4],P[i,5],P[i,6],P[i,7]
    for (nm,kw) in [("psi=0.4",(psi=0.4,)),("psi=1.0",(psi=1.0,)),("eta0 x0.75 dCL and dCm",(kdl=0.75,)),("eta0 x1.25 dCL and dCm",(kdl=1.25,)),
                    ("CLmax 1.0",(clmax=1.0,)),("CLmax 1.4",(clmax=1.4,)),("no GE amplification of flap",(ge=false,)),
                    ("flap drag x0.15 (Raymer-like)",(kdd=0.15,)),("EDF-assist trap eta_f=0.25*area ratio",(eta_f=0.25*ar,)),("EDF-assist trap eta_f=0.5*area ratio",(eta_f=0.5*ar,)),
                    ("flap Cm x0 (no nose-down)",(dCm_zero=true,))]
        kw2=Dict(pairs(kw)); zero=pop!(kw2,:dCm_zero,false)
        r=run(cfg(;de=de,soc=:s30,dCL=dCL,dCm=zero ? 0.0 : dCm,dCD=dCD,kw2...);T=6.0); emit("sens",sp,δ,de,"s30",nm,r)
    end
end
close(io); println("done")
