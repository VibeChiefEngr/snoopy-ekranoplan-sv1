# Small vortex-ring lattice (Katz & Plotkin) with a mirror-image ground plane, written from scratch in Julia.
# One lattice = several flat lifting surfaces (wing, tailplane). Flat wake parallel to the freestream (+x) = parallel to the ground.
# Camber / elevator deflection are modelled as an extra "normal tilt" (boundary condition only), like twist in AVL.

struct SurfSpec
    name::Symbol
    semispan::Float64
    xle::Function
    chord::Function
    ns::Int            # spanwise panels over the full span (even)
    nc::Int            # chordwise panels
    z0::Float64        # plane height in body axes
    inc_deg::Float64   # incidence about (pivx, z0), + = LE up
    pivx::Float64
    tilt_deg::Float64  # extra boundary-condition tilt (camber, elevator), + = nose-up-like
end

struct Lattice
    A::Matrix{Float64}; B::Matrix{Float64}; C::Matrix{Float64}; D::Matrix{Float64}   # 3 x N ring corners (ground axes)
    cp::Matrix{Float64}
    ang::Vector{Float64}        # normal angle (rad) per ring: (sin a, 0, cos a)
    surf::Vector{Int}
    last::Vector{Bool}
    ground::Bool
    lu::Any
    sidx::Vector{Int}           # force segment -> ring
    S1::Matrix{Float64}; S2::Matrix{Float64}   # force segment endpoints 3 x NS
    Wx::Matrix{Float64}; Wy::Matrix{Float64}; Wz::Matrix{Float64}   # induced velocity at segment midpoints per unit circulation
    nsurf::Int
end

@inline function rotxz(x, z, x0, z0, a)
    dx = x - x0; dz = z - z0
    return (x0 + dx * cos(a) + dz * sin(a), z0 + dz * cos(a) - dx * sin(a))
end

const LWAKE = 400.0
@inline function segvel(px, py, pz, ax, ay, az, bx, by, bz)
    r1x = px - ax; r1y = py - ay; r1z = pz - az
    r2x = px - bx; r2y = py - by; r2z = pz - bz
    cx = r1y * r2z - r1z * r2y; cy = r1z * r2x - r1x * r2z; cz = r1x * r2y - r1y * r2x
    c2 = cx * cx + cy * cy + cz * cz
    r0x = bx - ax; r0y = by - ay; r0z = bz - az
    r0l2 = r0x * r0x + r0y * r0y + r0z * r0z
    if c2 < 1e-6 * r0l2 * 1e-4 || r0l2 == 0.0   # on the segment axis (core cut-off ~ 1e-5 of its length)
        return (0.0, 0.0, 0.0)
    end
    n1 = sqrt(r1x^2 + r1y^2 + r1z^2); n2 = sqrt(r2x^2 + r2y^2 + r2z^2)
    f = (r0x * r1x + r0y * r1y + r0z * r1z) / n1 - (r0x * r2x + r0y * r2y + r0z * r2z) / n2
    k = f / (4pi * c2)
    return (cx * k, cy * k, cz * k)
end

# velocity at P due to a ring j (unit circulation) incl. wake legs of last-row rings and the ground image
function ring_vel(P, A, B, C, D, last::Bool, ground::Bool, j)
    px, py, pz = P
    ax, ay, az = A[1, j], A[2, j], A[3, j]; bx, by, bz = B[1, j], B[2, j], B[3, j]
    cx, cy, cz = C[1, j], C[2, j], C[3, j]; dx, dy, dz = D[1, j], D[2, j], D[3, j]
    u = 0.0; v = 0.0; w = 0.0
    for g in (ground ? (1, -1) : (1,))
        s = g; zz(z) = g * z
        a = segvel(px, py, pz, ax, ay, zz(az), bx, by, zz(bz)); u += s * a[1]; v += s * a[2]; w += s * a[3]
        a = segvel(px, py, pz, bx, by, zz(bz), cx, cy, zz(cz)); u += s * a[1]; v += s * a[2]; w += s * a[3]
        if last
            a = segvel(px, py, pz, cx, cy, zz(cz), cx + LWAKE, cy, zz(cz)); u += s * a[1]; v += s * a[2]; w += s * a[3]
            a = segvel(px, py, pz, dx + LWAKE, dy, zz(dz), dx, dy, zz(dz)); u += s * a[1]; v += s * a[2]; w += s * a[3]
        else
            a = segvel(px, py, pz, cx, cy, zz(cz), dx, dy, zz(dz)); u += s * a[1]; v += s * a[2]; w += s * a[3]
        end
        a = segvel(px, py, pz, dx, dy, zz(dz), ax, ay, zz(az)); u += s * a[1]; v += s * a[2]; w += s * a[3]
    end
    return (u, v, w)
end

# body axes -> ground axes: rotate by alpha (nose-up +) about the body pivot point, then put the pivot at height h
function build_lattice(specs::Vector{SurfSpec}; alpha_deg::Real, pivot_body::Tuple{Float64,Float64}, h::Float64, ground::Bool=true)
    a = alpha_deg * D2R
    px0, pz0 = pivot_body
    Acs = Vector{Vector{Float64}}(); Bcs = similar(Acs); Ccs = similar(Acs); Dcs = similar(Acs); CPs = similar(Acs)
    angs = Float64[]; surfs = Int[]; lasts = Bool[]
    toground(x, y, z, si) = begin
        x1, z1 = rotxz(x, z, specs[si].pivx, specs[si].z0, specs[si].inc_deg * D2R)
        x2, z2 = rotxz(x1, z1, px0, pz0, a)
        [x2, y, z2 - pz0 + h]
    end
    for (si, sp) in enumerate(specs)
        ys = [-sp.semispan * cos(pi * k / sp.ns) for k in 0:sp.ns]
        for j in 1:sp.ns, i in 1:sp.nc
            y0, y1 = ys[j], ys[j+1]
            c0, c1 = sp.chord(y0), sp.chord(y1)
            xl0, xl1 = sp.xle(y0), sp.xle(y1)
            f0 = (i - 1) / sp.nc; f1 = i / sp.nc; dd0 = c0 / sp.nc; dd1 = c1 / sp.nc
            # ring corners: bound vortex at the panel quarter chord
            Ax = xl0 + f0 * c0 + 0.25 * dd0; Bx = xl1 + f0 * c1 + 0.25 * dd1
            Cx = xl1 + f1 * c1 + 0.25 * dd1; Dx = xl0 + f1 * c0 + 0.25 * dd0
            cpx = 0.5 * ((xl0 + f0 * c0 + 0.75 * dd0) + (xl1 + f0 * c1 + 0.75 * dd1)); cpy = 0.5 * (y0 + y1)
            push!(Acs, toground(Ax, y0, sp.z0, si)); push!(Bcs, toground(Bx, y1, sp.z0, si))
            push!(Ccs, toground(Cx, y1, sp.z0, si)); push!(Dcs, toground(Dx, y0, sp.z0, si))
            push!(CPs, toground(cpx, cpy, sp.z0, si))
            push!(angs, (sp.inc_deg + sp.tilt_deg) * D2R + a)
            push!(surfs, si); push!(lasts, i == sp.nc)
        end
    end
    N = length(Acs)
    M(v) = reduce(hcat, v)
    A_, B_, C_, D_, CP_ = M(Acs), M(Bcs), M(Ccs), M(Dcs), M(CPs)
    # influence matrix on the normals (normals use the *geometric* normal angle; tilt only changes the rhs through ang)
    # geometric normal angle (without tilt) for the AIC
    ang_geo = [(specs[surfs[k]].inc_deg) * D2R + a for k in 1:N]
    AIC = zeros(N, N)
    Threads.@threads for i in 1:N
        P = (CP_[1, i], CP_[2, i], CP_[3, i]); nx = sin(ang_geo[i]); nz = cos(ang_geo[i])
        for j in 1:N
            v = ring_vel(P, A_, B_, C_, D_, lasts[j], ground, j)
            AIC[i, j] = v[1] * nx + v[3] * nz
        end
    end
    # force segments: AB, BC, DA and (CD if not last row)
    sidx = Int[]; s1 = Vector{Vector{Float64}}(); s2 = Vector{Vector{Float64}}()
    for j in 1:N
        push!(sidx, j); push!(s1, A_[:, j]); push!(s2, B_[:, j])
        push!(sidx, j); push!(s1, B_[:, j]); push!(s2, C_[:, j])
        push!(sidx, j); push!(s1, D_[:, j]); push!(s2, A_[:, j])
        if !lasts[j]; push!(sidx, j); push!(s1, C_[:, j]); push!(s2, D_[:, j]); end
    end
    NS = length(sidx)
    S1 = M(s1); S2 = M(s2)
    Wx = zeros(NS, N); Wy = zeros(NS, N); Wz = zeros(NS, N)
    Threads.@threads for s in 1:NS
        P = (0.5 * (S1[1, s] + S2[1, s]), 0.5 * (S1[2, s] + S2[2, s]), 0.5 * (S1[3, s] + S2[3, s]))
        for j in 1:N
            v = ring_vel(P, A_, B_, C_, D_, lasts[j], ground, j)
            Wx[s, j] = v[1]; Wy[s, j] = v[2]; Wz[s, j] = v[3]
        end
    end
    return Lattice(A_, B_, C_, D_, CP_, angs, surfs, lasts, ground, lu(AIC), sidx, S1, S2, Wx, Wy, Wz, length(specs))
end

"""Forces per unit (rho=1, U=1): returns per-surface (Fx, Fz, My about `ref`=(x,z) in ground axes) and gamma."""
function solve_lattice(L::Lattice; dtilt_deg::Vector{Float64}=zeros(L.nsurf), ref::Tuple{Float64,Float64})
    N = length(L.ang)
    ang = [L.ang[i] + dtilt_deg[L.surf[i]] * D2R for i in 1:N]
    rhs = -sin.(ang)
    Γ = L.lu \ rhs
    NS = length(L.sidx)
    Fx = zeros(L.nsurf); Fz = zeros(L.nsurf); My = zeros(L.nsurf)
    ux = L.Wx * Γ; uy = L.Wy * Γ; uz = L.Wz * Γ
    for s in 1:NS
        g = Γ[L.sidx[s]]
        lx = L.S2[1, s] - L.S1[1, s]; ly = L.S2[2, s] - L.S1[2, s]; lz = L.S2[3, s] - L.S1[3, s]
        vx = 1.0 + ux[s]; vy = uy[s]; vz = uz[s]
        fx = g * (vy * lz - vz * ly); fy = g * (vz * lx - vx * lz); fz = g * (vx * ly - vy * lx)
        sf = L.surf[L.sidx[s]]
        mx = 0.5 * (L.S1[1, s] + L.S2[1, s]) - ref[1]; mz = 0.5 * (L.S1[3, s] + L.S2[3, s]) - ref[2]
        Fx[sf] += fx; Fz[sf] += fz
        My[sf] += mz * fx - mx * fz         # (r x F)_y
    end
    return (Fx=Fx, Fz=Fz, My=My, Γ=Γ)
end
