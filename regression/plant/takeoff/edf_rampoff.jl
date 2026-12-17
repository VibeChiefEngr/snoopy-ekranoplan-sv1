# [EDF RAMP-OFF 2026-12-12] Post-hump bow-EDF throttle-off ramp in the planar takeoff + climb-out sim: the ramp-off state machine
# mirrors flight_sw/edf_rampoff_2026-12-12/lua/snoopy_edf_rampoff.lua (50 Hz). Needs takeoff_sim.jl loaded first.
using DelimitedFiles, Random

# ---------------- EDF electrical (per-fan current table, same CSVs as the thrust) ----------------
function load_I(fn)
    D=readdlm(fn,',';skipstart=1); Vs=sort(unique(D[:,1])); Ts=sort(unique(D[:,2])); I=zeros(length(Vs),length(Ts))
    for r in 1:size(D,1); I[findfirst(==(D[r,1]),Vs),findfirst(==(D[r,2]),Ts)]=D[r,6] end
    (Vs,Ts,I)
end
const ITAB=Dict(:s100=>load_I(joinpath(@__DIR__,"..","data","thrust_vs_airspeed.csv")), :s30=>load_I(joinpath(@__DIR__,"..","data","thrust_vs_airspeed_soc30.csv")))
function edf_I(soc,V,u)      # below the table: P ~ u^3
    Vs,Ts,I=ITAB[soc]
    u>=Ts[1] ? interp2(Vs,Ts,I,V,u) : interp2(Vs,Ts,I,V,Ts[1])*(max(u,0.0)/Ts[1])^3
end
const VPACK=Dict(:s100=>11.8, :s30=>11.0)      # loaded 3S pack voltage for the Wh figure [ASSUMED]

# ---------------- ramp-off logic (identical states / params to the Lua script) ----------------
Base.@kwdef mutable struct Ramp
    enable::Bool=true
    v_on::Float64=6.0          # SNER_V_ON  m/s   airspeed (pitot, filtered) that starts the ramp
    h_on::Float64=0.030        # SNER_H_ON  m     wing-height (rangefinder) that starts the ramp
    t_deb::Float64=0.15        # SNER_DEB   s     trigger must hold this long (debounce)
    t_ramp::Float64=0.40       # SNER_RAMP  s     100 % -> 0 % (raised-cosine)
    v_rearm::Float64=3.5       # SNER_V_RA  m/s   re-arm only below this speed ...
    h_rearm::Float64=0.015     # SNER_H_RA  m     ... and below this height ...
    t_rearm::Float64=1.0       # SNER_T_RA  s     ... held this long (fell back off the step: aborted takeoff)
    t_soft::Float64=0.30       # SNER_SOFT  s     soft-start back to 100 % (inrush ramp)
    t_max::Float64=6.0         # SNER_TMAX  s     failsafe: max time at full EDF power (winding thermal)
    dt::Float64=0.02           # 50 Hz script
    tau_fan::Float64=0.08      # fan/ESC spin-down/up lag [ASSUMED]
    tau_as::Float64=0.10       # airspeed filter
    as_sig::Float64=0.0; h_sig::Float64=0.0; h_drop::Float64=0.0; seed::Int=1
    deb_int::Bool=false        # SNER_DEBM [v10d 2026-12-14, optional] false = legacy continuous-hold debounce (any untriggered sample resets it);
                               # true = integrating debounce (count up while triggered, count down while not; fires at t_deb): a hump porpoise
                               # or a noisy/dropped rangefinder sample no longer restarts the hold (root cause of the T2.suction FAIL)
end
mutable struct RampState; st::Symbol; t0::Float64; tc::Float64; tr::Float64; u_cmd::Float64; u_fan::Float64; vf::Float64; hf::Float64; ntr::Int; t_full::Float64; t_on::Float64; why::String; da::Float64; end
RampState()=RampState(:FULL,0.0,NaN,NaN,1.0,1.0,0.0,0.0,0,0.0,NaN,"",0.0)
function ramp_step!(S::RampState, R::Ramp, t, V, h, rng)
    a = R.dt/(R.tau_as+R.dt); vm = V + R.as_sig*randn(rng); S.vf += a*(vm-S.vf)
    hv = rand(rng) < R.h_drop ? NaN : h + R.h_sig*randn(rng)                                   # rangefinder dropout -> NaN (height trigger skipped)
    isnan(hv) || (S.hf = hv)
    if !R.enable; S.u_cmd=1.0; return end
    trig = (S.vf >= R.v_on) || (!isnan(hv) && hv >= R.h_on)
    if S.st == :FULL || S.st == :SOFT
        S.t_full += R.dt
        if trig; isnan(S.tc) && (S.tc=t) else S.tc=NaN end
        S.da = R.deb_int ? (trig ? S.da + R.dt : max(S.da - R.dt, 0.0)) : 0.0       # [v10d] integrating debounce accumulator (unused when deb_int = false)
        fire = R.deb_int ? (S.da >= R.t_deb - 1e-9) : (!isnan(S.tc) && t-S.tc >= R.t_deb)
        if fire || S.t_full >= R.t_max
            S.why = S.t_full >= R.t_max ? "TMAX" : (S.vf >= R.v_on ? "V" : "H"); S.st=:RAMP; S.t0=t; S.ntr+=1; S.tc=NaN; S.da=0.0; isnan(S.t_on) && (S.t_on=t)
        end
    end
    if S.st == :RAMP || S.st == :OFF
        low = S.vf < R.v_rearm && (isinf(R.h_on) ? true : (isnan(hv) ? false : hv < R.h_rearm))   # speed-only re-arm when the height trigger is off (SNER_H_EN=0)
        if low; isnan(S.tr) && (S.tr=t) else S.tr=NaN end
        if !isnan(S.tr) && t-S.tr >= R.t_rearm && S.t_full < R.t_max; S.st=:SOFT; S.t0=t; S.ntr+=1; S.tr=NaN; S.da=0.0 end
    end
    if S.st == :FULL; S.u_cmd=1.0
    elseif S.st == :RAMP; x=clamp((t-S.t0)/R.t_ramp,0,1); S.u_cmd=0.5*(1+cos(pi*x)); x>=1 && (S.st=:OFF)
    elseif S.st == :OFF; S.u_cmd=0.0
    elseif S.st == :SOFT; x=clamp((t-S.t0)/R.t_soft,0,1); S.u_cmd=x; x>=1 && (S.st=:FULL)
    end
end

function run3(C, R::Ramp; T=9.0, dt=0.0005, Kp=4.0, Kd=0.8, de0=0.0)
    C.de_fn = t->DE[]; rng=MersenneTwister(R.seed)
    st=rest_state(C); t=0.0; tl=NaN; clear=NaN; rows=Vector{Vector{Float64}}(); recontact=0.0; nosein=false; tact=NaN
    S=RampState(); nctl=round(Int,R.dt/dt); Q=0.0; E=0.0; C.edf_u=1.0
    for i in 1:Int(T/dt)
        Fx,Fz,My,d=forces(st,t,C)
        th=st[3]; q=st[6]
        if (i-1)%nctl==0; ramp_step!(S,R,t,d.V,d.h_w,rng) end
        S.u_fan += dt/R.tau_fan*(S.u_cmd-S.u_fan); C.edf_u=clamp(S.u_fan,0,(isdefined(Main,:EDF_UMAX) ? Main.EDF_UMAX[] : 1.0))   # [2026-12-14] per-vehicle EDF output ceiling (vc edf_max_duty; 1.0 = old behaviour)
        Iedf = 2*edf_I(C.soc, d.V, C.thr_cap*C.edf_u*(ESC_RAMP_EDF[] > 0 ? clamp((t-C.t_edf-ESC_EDF_DELAY[])/ESC_RAMP_EDF[],0,1) : 1.0)); Q += Iedf*dt; E += Iedf*VPACK[C.soc]*dt   # ESC-RAMP patch
        if isnan(tl)
            if d.F_water<0.02 && t>0.3; isnan(clear) && (clear=t); (t-clear>=0.2) && (tl=clear) else; end
            d.F_water>=0.02 && (clear=NaN)
        else
            t>tl+0.5 && d.F_water>0.05 && (recontact+=dt)
        end
        isnan(tact) && (!isnan(tl) || rad2deg(th)>7.0) && (tact=t)
        if isnan(tact); DE[]=deg2rad(-25.0)
        else
            b=clamp((t-tact)/0.3,0,1); dl=de0-Kp*(th_sched(d.V)-th)+Kd*q
            DE[]=(1-b)*deg2rad(-25.0)+b*clamp(dl,deg2rad(-25),deg2rad(25))
        end
        aero = 0.0      # jet-induced aero delta (none on the fixed CAD jets)
        if i%20==1; push!(rows,[t,st[1],d.V,d.h_w,rad2deg(th),rad2deg(q),d.F_water,d.Lw_air,d.Fjet_v,d.Mjet,d.T,d.D_hull,Fx/C.m,rad2deg(DE[]),d.Lt,Fz,C.edf_u,aero,Iedf,Q/3.6]) end
        if rad2deg(th)<-15 && d.F_water>0.05 && isnan(tl); nosein=true; break end
        st=rk4(st,t,dt,C); t+=dt
        (st[2]-C.z_cg*cos(st[3]))<-0.2 && break
    end
    R_=reduce(hcat,rows)'; (R_, tl, recontact, nosein, S, Q/3.6, E/3600)
end
# climb-out transient metrics (window: liftoff -> +1.5 s)
function climb_metrics(R, tl)
    t=R[:,1]; h=R[:,4]; th=R[:,5]; q=R[:,6]
    isnan(tl) && return (aero_min=NaN, aero_band_min=NaN, fjet_drop=NaN, th_dip=NaN, q_min=NaN)
    w = findall(x-> tl<=x<=tl+1.5, t); il=first(w)
    band = findall(i-> 0.040<=h[i]<=0.080 && t[i]<=tl+2.0, eachindex(t))
    # pitch dip: largest fall of theta below its running max inside the window
    dip=0.0; m=-Inf; for i in w; m=max(m,th[i]); dip=max(dip,m-th[i]) end
    (aero_min=minimum(R[w,18]), aero_band_min=isempty(band) ? 0.0 : minimum(R[band,18]), fjet_drop=R[il,9]-minimum(R[w,9]), th_dip=dip, q_min=minimum(q[w]))
end

