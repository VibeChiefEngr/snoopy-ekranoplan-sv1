# Independent planar (x, h, theta) takeoff check for Snoopy: v4 aero + v4 hydrostatics (ported from dyad/snoopy.dyad)
# plus the missing physics: planing lift (hull: Savitsky dynamic term, wing flat bottom: wetted flat plate), water-drag moment,
# per-motor thrust lines, bow EDF jets, contra slipstream on the tail, wetted-fraction aero blend.
# Expected-value check only; every [ASSUMED] number is a field of Cfg and swept below.  Julia stdlib only.
using Printf, DelimitedFiles

Base.@kwdef mutable struct Cfg
    m::Float64 = 1.658;  Iyy::Float64 = 0.1717; x_cg::Float64 = 0.447; z_cg::Float64 = 0.082   # 7x5 CAD v6.1 roll-up incl. vision hardware, no lead
    i_t::Float64 = -0.0436332
    contra_scale::Float64 = 1.0          # 1.0 = stage-1 6x4 table; ~1.23 = 7x5 capped at 11 A/rotor (est.)
    soc::Symbol = :s100
    z_T::Float64 = 0.229                 # CAD v6 contra thrust line above CG
    # modelling switches
    planing::Bool = true; drag_moment::Bool = true; slip::Bool = true
    aero_gate::Symbol = :wet             # :spec (h_w>0.02 smoothstep, v4) | :wet (aero on the dry fraction of the wing) | :on
    edf_lines::Bool = true               # CAD jets: 0.79 fwd, 0.19 up at (0.398 ahead, 0.019 below CG), channel eff 0.85
    eta_jet::Float64 = 0.0               # extra cushion lift = eta_jet * T_edf_total (jets under wing) [UNKNOWN]
    x_jet::Float64 = 0.05                # ahead of CG
    h_jet::Float64 = 0.10                # EDF-assist fades linearly to 0 at this wing height
    k_plw::Float64 = 0.5                 # wing planing efficiency vs flat-plate pi*tau
    k_plh::Float64 = 1.0                 # hull Savitsky dynamic-lift factor
    RD_hump::Float64 = 0.18; V_hump::Float64 = 4.0; RD_plan::Float64 = 0.07
    z_dr::Float64 = 0.09                 # depth of water-drag line below CG
    f_slip::Float64 = 0.30; k_slip::Float64 = 0.7
    # procedure
    edf_on::Bool = true; contra_on::Bool = true
    t_edf::Float64 = 0.0; t_contra::Float64 = 0.0; ramp::Float64 = 0.0    # EDFs from t_edf, contra ramps up from t_contra over `ramp`
    de_fn::Function = t -> 0.0           # elevator command [rad], + TE down
    thr_cap::Float64 = 1.0
end

# ---------- constants (v4 Dyad) ----------
const g=9.81; const rho=1.225; const rho_w=1000.0
const b=1.0395; const S=0.24896; const c=0.24305; const AR=b^2/S
const a0=5.655; const CLa_free=a0/(1+a0/(pi*AR)); const alpha0=-0.05236; const i_w=0.08727
const Cm0=-0.05; const CD0=0.035; const e_w=0.85; const x_ac0=0.25
const Kge_a=0.1669; const Kge_hc_min=0.17; const Kge_hc0=0.38; const Kge_n=2.2
const xac_d0=0.006; const xac_dinf=0.027; const xac_hc=0.45; const h_min=0.005; const CLmax_w=1.2
const S_t=0.09846; const b_t=0.74898; const AR_t=b_t^2/S_t; const l_t_ac=0.6925; const z_t=0.185
const eps_k=0.095; const eps_hc0=0.4; const eps_n=1.55; const CLmax_t=0.9; const CLa_t=3.77; const e_t=0.8; const CD0_t=0.02; const tau_e=0.5
const z_k=0.103; const x_cg_ref=0.476; const x_hull_c=0.030; const r_hull=0.161; const Vh_c2=0.3704; const Vh_c3=12.13
const x_flt_c=0.014; const r_flt=0.0785; const z_flt=0.109; const Vf_c2=0.04446; const Vf_c1=0.005103
const x_wng_c=0.007; const r_wng=0.0628; const Vw_k=0.1677; const Vw_c0=2.75e-5; const Vw_dq=0.002; const Vw_q=3.12e-4
const d_ref=0.0224; const k_heave_ref=2075.0; const zeta_w=0.3
const S_wet0=0.12; const Cf_w=0.004; const CL_plan=0.05
const A_disc=pi*(0.1778/2)^2; const x_edf=0.398; const z_edf=-0.019; const edf_fx=0.79; const edf_fz=0.19; const eta_duct=0.85
const b_h=0.0892; const beta_h=34.0; const wing_x_ahead=0.109; const wing_x_aft=-0.134  # MAC LE/TE relative to CG at 45% MAC
const hull_x_aft=-0.33; const hull_x_fwd=0.30

softplus_clip(cl,cmax,k)=cl-(max(cl-cmax,0)+log(1+exp(-k*abs(cl-cmax)))/k)+(max(-cl-cmax,0)+log(1+exp(-k*abs(-cl-cmax)))/k)

# ---------- thrust tables ----------
function load_tab(fn)
    D=readdlm(fn,',';skipstart=1); Vs=sort(unique(D[:,1])); Ts=sort(unique(D[:,2]))
    Tc=zeros(length(Vs),length(Ts)); Te=similar(Tc)
    for r in 1:size(D,1)
        i=findfirst(==(D[r,1]),Vs); j=findfirst(==(D[r,2]),Ts); Tc[i,j]=D[r,3]; Te[i,j]=D[r,5]
    end
    (Vs,Ts,Tc,Te)
end
function interp2(Vs,Ts,A,V,th)
    V=clamp(V,Vs[1],Vs[end]); i=min(searchsortedlast(Vs,V),length(Vs)-1); i=max(i,1); fv=(V-Vs[i])/(Vs[i+1]-Vs[i])
    function col(j) A[i,j]*(1-fv)+A[i+1,j]*fv end
    # linear extrapolation outside the throttle breakpoints (as in the Dyad v4 note)
    if th<=Ts[1]; j=1 elseif th>=Ts[end]; j=length(Ts)-1 else j=min(searchsortedlast(Ts,th),length(Ts)-1) end
    ft=(th-Ts[j])/(Ts[j+1]-Ts[j]); col(j)*(1-ft)+col(j+1)*ft
end
const TAB=Dict(:s100=>load_tab(joinpath(@__DIR__,"..","outputs","thrust_vs_airspeed.csv")), :s30=>load_tab(joinpath(@__DIR__,"..","outputs","thrust_vs_airspeed_soc30.csv")))

# wetted interval of a straight edge: immersion d(x)=d0 - x*sin(th) between x_lo..x_hi (x ahead of CG); returns (length, x_aft_end)
function wetted(d0,sinth,x_lo,x_hi)
    dlo=d0-x_lo*sinth; dhi=d0-x_hi*sinth
    if dlo<=0 && dhi<=0; return (0.0,x_lo) end
    if dlo>0 && dhi>0; return (x_hi-x_lo,x_lo) end
    xc=x_lo+(x_hi-x_lo)*dlo/(dlo-dhi)
    dlo>0 ? (xc-x_lo,x_lo) : (x_hi-xc,xc)
end

function forces(st,t,C::Cfg)
    x,h_cg,th,u,w,q=st
    sth,cth=sin(th),cos(th)
    V=sqrt(u^2+w^2+0.01^2); gam=atan(w,sqrt(u^2+0.01^2)); alpha=th-gam
    qbar=0.5*rho*(u^2+w^2)
    h=h_cg-C.z_cg*cth
    h_w=h+(C.x_cg-x_ac0)*c*sth; hc=max(h_w,h_min)/c
    # --- patches (Dyad v4 hydrostatics) ---
    xs=(C.x_cg-x_cg_ref)*c
    dpt(zb,xa)=zb*cth-h_cg-(xa)*sth
    dhf,dha=dpt(z_k,x_hull_c+xs+r_hull),dpt(z_k,x_hull_c+xs-r_hull)
    dff,dfa=dpt(z_flt,x_flt_c+xs+r_flt),dpt(z_flt,x_flt_c+xs-r_flt)
    dwf,dwa=dpt(C.z_cg,x_wng_c+xs+r_wng),dpt(C.z_cg,x_wng_c+xs-r_wng)
    tau_d=2*zeta_w*sqrt(C.m/k_heave_ref)
    Vh(d)= d>0 ? Vh_c2*d^2+Vh_c3*d^3 : 0.0
    Vf(d)= d>0 ? Vf_c2*d^2+Vf_c1*d : 0.0
    Vw(d)= d>=Vw_dq ? Vw_k*d-Vw_c0 : (d>0 ? Vw_q*(d/Vw_dq)^2 : 0.0)
    pt(Vfun,d,xa,zb)=max(0.5*rho_w*g*Vfun(d)*(1-tau_d*(w+q*(xa*cth+zb*sth))/d_ref),0.0)
    xa_hf,xa_ha=x_hull_c+xs+r_hull,x_hull_c+xs-r_hull
    F_hf,F_ha=pt(Vh,dhf,xa_hf,z_k),pt(Vh,dha,xa_ha,z_k)
    F_ff,F_fa=pt(Vf,dff,x_flt_c+xs+r_flt,z_flt),pt(Vf,dfa,x_flt_c+xs-r_flt,z_flt)
    F_wf,F_wa=pt(Vw,dwf,x_wng_c+xs+r_wng,C.z_cg),pt(Vw,dwa,x_wng_c+xs-r_wng,C.z_cg)
    F_hs=F_hf+F_ha+F_ff+F_fa+F_wf+F_wa
    M_hs=F_hf*(xa_hf*cth+z_k*sth)+F_ha*(xa_ha*cth+z_k*sth)+F_ff*((x_flt_c+xs+r_flt)*cth+z_flt*sth)+F_fa*((x_flt_c+xs-r_flt)*cth+z_flt*sth)+
         F_wf*((x_wng_c+xs+r_wng)*cth+C.z_cg*sth)+F_wa*((x_wng_c+xs-r_wng)*cth+C.z_cg*sth)
    # --- dynamic planing lift ---
    L_dyn=0.0; M_dyn=0.0; wfrac=0.0; lw=0.0
    xo=xs  # patch stations move with CG shift; keep edges fixed to airframe via same shift
    if C.planing && u>0.3
        tau=max(alpha,0.0)
        d0w=C.z_cg*cth-h_cg
        lw,xaw=wetted(d0w,sth,wing_x_aft+xo,wing_x_ahead+xo)
        wfrac=lw/c
        Lw=C.k_plw*0.5*rho_w*(u^2+w^2)*b*lw*pi*min(tau,0.5)
        d0h=z_k*cth-h_cg
        lh,xah=wetted(d0h,sth,hull_x_aft+xo,hull_x_fwd+xo)
        Lh=0.0
        if lh>1e-4
            lam=max(lh/b_h,0.3); td=rad2deg(min(tau,0.35))
            CL0=td^1.1*0.012*sqrt(lam); CLb=max(CL0-0.0065*beta_h*CL0^0.6,0.0)
            Lh=C.k_plh*0.5*rho_w*(u^2+w^2)*b_h^2*CLb
        end
        L_dyn=Lw+Lh
        M_dyn=Lw*((xaw+0.6*lw)*cth)+Lh*((xah+0.6*lh)*cth)
    elseif C.aero_gate==:wet
        lw,_=wetted(C.z_cg*cth-h_cg,sth,wing_x_aft+xo,wing_x_ahead+xo); wfrac=lw/c
    end
    F_water=F_hs+L_dyn
    # --- aero ---
    ss(x)=(y=clamp(x,0,1); y^2*(3-2y))
    f_aero = C.aero_gate==:spec ? ss((h_w-0.02)/0.002) : (C.aero_gate==:on ? 1.0 : clamp(1-wfrac,0.0,1.0))
    sigma_ge=max((1-1.32*hc*c/b)/(1.05+7.4*hc*c/b),0.0); AR_eff=AR/(1-sigma_ge)
    K_ge=1+Kge_a/(max(hc,Kge_hc_min)+Kge_hc0)^Kge_n
    CLw=softplus_clip(CLa_free*K_ge*(alpha+i_w-alpha0),CLmax_w,50.0)
    CDw=CD0+CLw^2/(pi*e_w*AR_eff)
    x_ac=x_ac0+xac_d0-xac_dinf*(1-exp(-hc/xac_hc))
    l_t=l_t_ac+(x_ac0-C.x_cg)*c
    h_t=h_cg+z_t*cth-l_t*sth
    h_wk=max(hc*c-l_t_ac*sin(gam),h_min)
    s2=(pi*b/8)^2
    G=s2/(s2+(h_t-h_wk)^2)-s2/(s2+(h_t+h_wk)^2)
    h_tc=h_cg+z_t*cth-l_t*sth; G_cad=G   # tail geometry = CAD
    eps=f_aero*CLw*eps_k*(hc/(hc+eps_hc0))^eps_n*G/G_cad
    de=clamp(C.de_fn(t),-deg2rad(25),deg2rad(25))
    alpha_t=alpha+C.i_t+tau_e*de-eps+q*l_t/V
    CLt=softplus_clip(CLa_t*alpha_t,CLmax_t,50.0); CDt=CD0_t+CLt^2/(pi*e_t*AR_t)
    # --- thrust ---
    thr=C.thr_cap
    ramp_c = C.ramp>0 ? clamp((t-C.t_contra)/C.ramp,0,1) : (t>=C.t_contra ? 1.0 : 0.0)
    Vs,Ts,Tc,Te=TAB[C.soc]
    Tcon=(C.contra_on ? ramp_c : 0.0)*C.contra_scale*interp2(Vs,Ts,Tc,V,thr)
    Te1=(C.edf_on && t>=C.t_edf) ? interp2(Vs,Ts,Te,V,thr) : 0.0
    Tedf=2*Te1
    # slipstream on the tail: part of the tail sees the contra wake
    Vt2=V^2+C.k_slip*2*Tcon/(rho*A_disc)
    qt= C.slip ? 0.5*rho*((1-C.f_slip)*V^2+C.f_slip*Vt2) : qbar
    L_w=f_aero*qbar*S*CLw; D_w=f_aero*qbar*S*CDw
    L_t=qt*S_t*CLt; D_t=qt*S_t*CDt
    M_w=(L_w*cos(alpha)+D_w*sin(alpha))*(C.x_cg-x_ac)*c+C.z_cg*(L_w*sin(alpha)-D_w*cos(alpha))+f_aero*qbar*S*c*Cm0
    M_t=-(L_t*cos(alpha)+D_t*sin(alpha))*l_t-z_t*(L_t*sin(alpha)-D_t*cos(alpha))
    Lft=L_w+L_t; Drg=D_w+D_t
    # --- water drag (Dyad: water load x hump/planing terms + friction) ---
    Sw=S_wet0*(F_hs/(C.m*g))/(1+0.5*rho_w*u^2*CL_plan*S_wet0/(C.m*g))
    uh=u/C.V_hump
    D_hull=max(F_water,0)*(C.RD_hump*uh*abs(uh)*exp(1-uh^2)+C.RD_plan*uh*abs(uh)/(1+uh^2))+0.5*rho_w*Cf_w*Sw*u*abs(u)
    # --- body-axis thrust forces -> earth ---
    Fxb=Tcon; Fzb=0.0; Mb=-C.z_T*Tcon
    if C.edf_lines
        fx=eta_duct*edf_fx*Tedf; fz=eta_duct*edf_fz*Tedf
        Fxb+=fx; Fzb+=fz; Mb+=x_edf*fz-z_edf*fx
    else
        Fxb+=Tedf; Mb+=-C.z_T*Tedf
    end
    # EDF-assist cushion lift (vertical, earth), fades with wing height
    F_jet=C.eta_jet*Tedf*clamp(1-h_w/C.h_jet,0.0,1.0)
    Fx=-Lft*sin(gam)-Drg*cos(gam)+Fxb*cth-Fzb*sth-D_hull
    Fz= Lft*cos(gam)-Drg*sin(gam)+Fxb*sth+Fzb*cth+F_water+F_jet
    My=M_w+M_t+Mb+M_hs+M_dyn+F_jet*C.x_jet*cth-(C.drag_moment ? D_hull*C.z_dr : 0.0)
    return (Fx,Fz,My,(F_water=F_water,Lw_air=L_w,L_dyn=L_dyn,h_w=h_w,h_keel=h,T=Tcon+Tedf,Tcon=Tcon,Tedf=Tedf,D_hull=D_hull,D_air=Drg,wfrac=wfrac,V=V,de=de,F_jet=F_jet,Lt=L_t,alpha=alpha))
end

function rhs(st,t,C)
    Fx,Fz,My,_=forces(st,t,C)
    [st[4],st[5],st[6],Fx/C.m,Fz/C.m-g,My/C.Iyy]
end
function rk4(st,t,dt,C)
    k1=rhs(st,t,C);k2=rhs(st+dt/2*k1,t+dt/2,C);k3=rhs(st+dt/2*k2,t+dt/2,C);k4=rhs(st+dt*k3,t+dt,C)
    st+dt/6*(k1+2k2+2k3+k4)
end

# rest equilibrium (no thrust): damped settle
function rest_state(C)
    c0=deepcopy(C); c0.contra_on=false; c0.edf_on=false
    st=[0.0,-0.0063+C.z_cg,0.003,0.0,0.0,0.0]; dt=0.0005
    for i in 1:Int(6.0/dt); st=rk4(st,0.0,dt,c0); st[4]=0; st[1]=0 end  # hold u=0 while settling
    st[4]=0;st[5]=0;st[6]=0; st
end

function trace_row(st,t,C,d)
    h_keel = d.h_keel
    W = C.m*g
    Dtot = d.D_hull + d.D_air
    Laero = d.Lw_air + d.Lt
    [t, st[1], st[4], st[5], st[6], d.V, rad2deg(st[3]),
     h_keel, d.h_w, st[2], rad2deg(d.de),
     d.T, d.Tcon, d.Tedf, d.D_hull, d.D_air, Dtot,
     d.T/max(d.D_hull,1e-9), d.T/max(Dtot,1e-9),
     d.wfrac, d.Lw_air, d.Lt, d.L_dyn, d.F_water, d.F_jet,
     Laero, W, d.Lw_air/W, Laero/W]
end

const TRACE_HEADER = ["t_s","x_m","u_mps","w_mps","q_rps","V_mps","theta_deg",
    "h_keel_m","h_wing_m","h_cg_m","de_deg","T_N","T_contra_N","T_edf_N",
    "D_water_N","D_air_N","D_total_N","TD_water","TD_total",
    "wfrac","L_wing_N","L_tail_N","L_dyn_N","F_water_N","F_par_N",
    "L_aero_N","weight_N","L_wing_over_W","L_aero_over_W"]

function run(C; T=8.0, dt=0.0005, verbose=false, log_dt=0.01, after_lift=1.5)
    st=rest_state(C); t=0.0
    res=Dict{Symbol,Any}(:nose_in=>NaN,:lift=>NaN,:dist=>NaN,:vlo=>NaN,
        :minth=>0.0,:maxth=>0.0,:hump_T_D=>NaN,:maxh=>-1.0,
        :hump_t=>NaN,:hump_x=>NaN,:min_TD_total=>Inf,:min_TD_water=>Inf)
    humpV=NaN; humpD=0.0; humpT=NaN
    rows=Vector{Vector{Float64}}()
    nstep=Int(T/dt)
    log_every=max(1, round(Int, log_dt/dt))
    t_stop=Inf
    clear_since=NaN
    function maybe_log(force=false)
        due = isempty(rows) || (t - rows[end][1] >= log_dt - dt/2)
        if !(force || due)
            return
        end
        if !isempty(rows) && abs(rows[end][1]-t)<dt/2
            rows[end] = trace_row(st,t,C,forces(st,t,C)[4]); return
        end
        push!(rows, trace_row(st,t,C,forces(st,t,C)[4]))
    end
    for i in 1:nstep
        Fx,Fz,My,d=forces(st,t,C)
        maybe_log(i==1)
        if isnan(res[:lift])
            res[:minth]=min(res[:minth],rad2deg(st[3])); res[:maxth]=max(res[:maxth],rad2deg(st[3]))
        end
        if d.F_water>0.05 && t>0.2 && d.V>1.0
            res[:min_TD_total]=min(res[:min_TD_total], d.T/max(d.D_hull+d.D_air,1e-9))
            res[:min_TD_water]=min(res[:min_TD_water], d.T/max(d.D_hull,1e-9))
        end
        if d.D_hull>humpD && isnan(res[:lift])
            humpD=d.D_hull; humpV=d.V; humpT=d.T
            res[:hump_t]=t; res[:hump_x]=st[1]
        end
        if rad2deg(st[3])<-15 && isnan(res[:nose_in]) && d.F_water>0.05
            res[:nose_in]=t; res[:nose_in_V]=st[4]; maybe_log(true); break
        end
        if d.F_water<0.02 && t>0.3
            if isnan(clear_since); clear_since=t end
            if t-clear_since>=0.2 && isnan(res[:lift])
                res[:lift]=clear_since; res[:dist]=st[1]; res[:vlo]=st[4]
                maybe_log(true)
                t_stop = t + after_lift
            end
        else
            clear_since=NaN
        end
        st=rk4(st,t,dt,C); t+=dt
        hk=st[2]-C.z_cg*cos(st[3])
        if hk>res[:maxh]; res[:maxh]=hk end
        if t >= t_stop
            maybe_log(true)
            break
        end
    end
    maybe_log(true)
    res[:humpV]=humpV; res[:hump_TD]=humpT/max(humpD,1e-9); res[:rows]=rows
    if res[:min_TD_total]==Inf; res[:min_TD_total]=NaN end
    if res[:min_TD_water]==Inf; res[:min_TD_water]=NaN end
    res
end

function fmt(r)
    ni=isnan(r[:nose_in]) ? "no" : @sprintf("%.2fs@%.1fm/s",r[:nose_in],get(r,:nose_in_V,NaN))
    lo=isnan(r[:lift]) ? "none" : @sprintf("%.2fs/%.1fm/%.1fm/s",r[:lift],r[:dist],r[:vlo])
    @sprintf("nose-in=%s liftoff(t/dist/V)=%s theta[%.1f,%.1f]deg humpV=%.1f T/D=%.2f",ni,lo,r[:minth],r[:maxth],r[:humpV],r[:hump_TD])
end
