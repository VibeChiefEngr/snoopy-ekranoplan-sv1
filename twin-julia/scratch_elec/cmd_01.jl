include(joinpath("<repo>/twin-julia/src", "electrical.jl"))
println(SAVOX); println(KST)
println("prop J range ", PROP.J[1], "..", PROP.J[end], " n=", length(PROP.J), " Ct0=", PROP.Ct[1], " Cp0=", PROP.Cp[1])
for (T, V) in ((2.45, 15.0), (3.0, 15.0), (2.0, 18.0), (4.0, 18.0))
    o = tail_for_thrust(T, V); println(@sprintf("T=%.2f V=%.0f: rpm=%.0f I=%.2f Vm=%.2f Pel=%.1f  eta_prop=%.2f", T, V, 60o.n, o.I, o.Vm, o.Pel, T*V/(2pi*o.n*o.Q)))
end
for V in (0.0, 5.0, 10.0, 15.0, 18.0)
    o = tail_full(V, 15.0); println(@sprintf("full throttle Vbus=15 V=%.0f: T=%.2f N I=%.1f rpm=%.0f", V, o.T, o.I, 60o.n))
end
for V in (0.0, 5.0, 10.0); e = edf_point(1.0, 14.8, V); println("EDF V=$V: ", e); end
println("avionics W: ", avionics_power())
sf = load_surfaces(); println(sf[:, [:surface, :Sf_m2, :cf_m, :Ch_alpha, :Ch_delta]])
