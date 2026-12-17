# Planar takeoff + climb-out sim: pitch loop, theta schedule, run2 and metrics (definitions only).
include(joinpath(@__DIR__, "takeoff_plant.jl"))
using Printf, Statistics
lerp(x,xs,ys)=(x<=xs[1] ? ys[1] : x>=xs[end] ? ys[end] : (i=searchsortedlast(xs,x); ys[i]+(ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])))
const DE=Ref(deg2rad(-25.0))
th_sched(V)=deg2rad(clamp(2.93+(0.703/0.090)*((12.5/max(V,5.0))^2-1),2.9,10.5))   # trim attitude for CL ~ 1/V^2 (same schedule as the Dyad pitch loop)
function run2(C; T=9.0, dt=0.0005, Kp=4.0, Kd=0.8, de0=0.0)
    C.de_fn = t->DE[]
    st=rest_state(C); t=0.0; tl=NaN; clear=NaN; rows=Vector{Vector{Float64}}(); recontact=0.0; nosein=false; tact=NaN
    for i in 1:Int(T/dt)
        Fx,Fz,My,d=forces(st,t,C)
        th=st[3]; q=st[6]
        if isnan(tl)
            if d.F_water<0.02 && t>0.3; isnan(clear) && (clear=t); (t-clear>=0.2) && (tl=clear) else; end
            d.F_water>=0.02 && (clear=NaN)
        else
            t>tl+0.5 && d.F_water>0.05 && (recontact+=dt)
        end
        # handover to the pitch loop: at liftoff, or earlier if the water pitch passes 7 deg (th_cap, as in the Dyad runs)
        isnan(tact) && (!isnan(tl) || rad2deg(th)>7.0) && (tact=t)
        if isnan(tact); DE[]=deg2rad(-25.0)
        else
            b=clamp((t-tact)/0.3,0,1); dl=de0-Kp*(th_sched(d.V)-th)+Kd*q
            DE[]=(1-b)*deg2rad(-25.0)+b*clamp(dl,deg2rad(-25),deg2rad(25))
        end
        if i%20==1; push!(rows,[t,st[1],d.V,d.h_w,rad2deg(th),rad2deg(q),d.F_water,d.Lw_air,d.Fjet_v,d.Mjet,d.T,d.D_hull,Fx/C.m,rad2deg(DE[]),d.Lt,Fz]) end
        if rad2deg(th)<-15 && d.F_water>0.05 && isnan(tl); nosein=true; break end
        st=rk4(st,t,dt,C); t+=dt
        (st[2]-C.z_cg*cos(st[3]))<-0.2 && break
    end
    R=reduce(hcat,rows)'; (R, tl, recontact, nosein)
end
function metrics(R,tl,recontact,nosein,C)
    t=R[:,1]; V=R[:,3]; h=R[:,4]; ax=R[:,13]
    il = isnan(tl) ? size(R,1) : findlast(<=(tl),t)
    # hump: min smoothed net accel (0.25 s window) for V in [1.5, V_lift]
    w=13; best=Inf; vh=NaN; th_=NaN
    for k in 1:il-w
        V[k]<1.5 && continue
        a=mean(ax[k:k+w-1]); if a<best; best=a; vh=V[k+w÷2]; th_=t[k+w÷2] end
    end
    post=isnan(tl) ? (1:0) : (il:size(R,1))
    hq(ts)= (j=findlast(<=(tl+ts),t); j===nothing ? NaN : h[j])
    (lift_t=tl, lift_V=isnan(tl) ? NaN : V[il], lift_x=isnan(tl) ? NaN : R[il,2], hump_V=vh, hump_t=th_, a_min=best, hump_margin_N=C.m*best,
     peak_pitch_water=maximum(R[1:il,5]), h_lift=isnan(tl) ? NaN : h[il], h_min_post=isempty(post) ? NaN : minimum(h[post]), h_p1=isnan(tl) ? NaN : hq(1.0), h_p2=isnan(tl) ? NaN : hq(2.0),
     recontact_s=recontact, nosein=nosein, peak_pitch_post=isempty(post) ? NaN : maximum(R[post,5]), Fjet_hump=R[min(il,max(1,findfirst(>=(vh),V)))...,9] )
end
