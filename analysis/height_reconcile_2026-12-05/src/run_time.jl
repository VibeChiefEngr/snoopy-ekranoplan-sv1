include("stab.jl")
using Plots; gr()
default(size=(900, 560), dpi=130, legend=:best, framestyle=:box, grid=true)
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
mp = massprops(config_rows(:v4))
cases = [(10.0, 0.15), (10.0, 0.30), (12.0, 0.15)]
ts = range(0, 8, length=401)
# linear response of the 5-state model (V, gamma, q, theta, h_cg) to (a) +1 deg pitch kick, (b) +10 mm height offset
function resp(J, x0)
    [exp(J * t) * x0 for t in ts]
end
p1 = plot(xlabel="time [s]", ylabel="height change [mm]", title="Height response, v4 (1534 g), stick fixed, throttle fixed")
p2 = plot(xlabel="time [s]", ylabel="pitch change [deg]", title="Pitch response to a +1 deg kick (short period)")
for (V, hc) in cases
    tr = trim(V, hc * MAC, mp); ev = eigen_at(tr, mp; return_all=true)
    xa = resp(ev.J, [0.0, 0.0, 0.0, 1.0 * D2R, 0.0]); xb = resp(ev.J, [0.0, 0.0, 0.0, 0.0, 0.010])
    plot!(p1, ts, [1000x[5] for x in xb], lw=3, label="V=$V m/s, h/c=$hc (max Re $(round(maximum(real.(ev.λ)), digits=2))/s)")
    plot!(p2, ts, [x[4] / D2R for x in xa], lw=3, label="V=$V m/s, h/c=$hc")
end
savefig(p1, joinpath(OUT, "time_height_response.png")); savefig(p2, joinpath(OUT, "time_pitch_response.png"))
println("done time")
