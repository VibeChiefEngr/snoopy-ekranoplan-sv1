include("takeoff_planar_flap.jl")
C=Cfg(contra_scale=1.23,soc=:s30,de_fn=t->deg2rad(-25)); r=run(C;T=6.0); println(fmt(r))
C=Cfg(contra_scale=1.23,soc=:s100,de_fn=t->deg2rad(-25)); r=run(C;T=6.0); println(fmt(r))
