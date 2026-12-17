let
res = []
for Kp_h in (0.1, 0.3, 0.6, 1.0), Kd_h in (0.1, 0.2, 0.3), Kp_th in (0.2, 0.5, 1.0), Kd_th in (0.3, 0.5, 0.8, 1.2), Ki_h in (0.1, 0.3)
    g = [Kp_h, Kd_h, Ki_h, Kp_th, Kd_th, 0.3, 0.25, 0.15]
    set!(prob, g); ev, _ = eigs_at(prob); ev = filter(x -> abs(x) > 1e-6, ev)
    mr = maximum(real, ev); osc = filter(x -> abs(imag(x)) > 1e-6, ev)
    zm = isempty(osc) ? 1.0 : minimum(x -> -real(x) / abs(x), osc)
    slow = minimum(x -> -real(x), ev)
    push!(res, (zm, slow, mr, g))
end
ok = filter(r -> r[3] < 0, res)
println("stable sets: ", length(ok), "/", length(res))
sort!(ok, by = r -> -(min(r[1], 0.5) + min(r[2], 0.5)))
for r in ok[1:15]; println(round.((r[1], r[2], r[3]), digits = 3), "  ", r[4]); end
end
