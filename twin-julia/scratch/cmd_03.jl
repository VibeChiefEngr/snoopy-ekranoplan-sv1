let
res = []
for Kp_h in (0.1, 0.3, 0.6), Kd_h in (0.15, 0.25, 0.35, 0.45), Kp_th in (0.1, 0.2, 0.4), Kd_th in (0.02, 0.06, 0.12, 0.2), Ki_h in (0.05, 0.15)
    g = [Kp_h, Kd_h, Ki_h, Kp_th, Kd_th, 0.3, 0.25, 0.15]
    set!(prob, g); ev, _ = eigs_at(prob); ev = filter(x -> abs(x) > 1e-6, ev)
    mr = maximum(real, ev); osc = filter(x -> abs(imag(x)) > 1e-6, ev)
    zm = isempty(osc) ? 1.0 : minimum(x -> -real(x) / abs(x), osc)
    slow = minimum(x -> -real(x), ev)
    push!(res, (zm, slow, mr, g))
end
sort!(res, by = r -> r[3] < 0 ? -r[1] : 10.0)
for r in res[1:15]; println(round.((r[1], r[2], r[3]), digits = 3), "  ", r[4]); end
end
