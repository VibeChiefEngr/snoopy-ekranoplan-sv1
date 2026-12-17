let
set!(prob, zeros(8))
f = prob.f; u = copy(prob.u0); p = prob.p; n = length(u)
J = zeros(n, n)
for k in 1:n
    h = 1e-6 * max(1.0, abs(u[k])); up = copy(u); up[k] += h; um = copy(u); um[k] -= h
    d1 = similar(u); d2 = similar(u); f(d1, up, p, 0.0); f(d2, um, p, 0.0); J[:, k] = (d1 - d2) / 2h
end
E = eigen(J)
println(unknowns(sys))
for (i, λ) in enumerate(E.values)
    abs(imag(λ) - 5.155) < 0.1 || continue
    v = E.vectors[:, i]; v ./= v[argmax(abs.(v))]
    for (s, c) in zip(unknowns(sys), v); println(rpad(string(s), 22), round(abs(c), digits = 4), "  ph ", round(rad2deg(angle(c)), digits = 0)); end
end
for g in ([0.3,0.1,0.1,0.3,0.05,0.3,0.25,0.15],[0.3,0.3,0.1,0.3,0.05,0.3,0.25,0.15],[0.3,0.6,0.1,0.3,0.05,0.3,0.25,0.15],[0.3,1.0,0.1,0.6,0.08,0.3,0.25,0.15],[0.6,0.6,0.2,0.6,0.08,0.3,0.25,0.15])
    set!(prob, g); ev, _ = eigs_at(prob); println(g); foreach(println, modes_table(ev))
end
end
