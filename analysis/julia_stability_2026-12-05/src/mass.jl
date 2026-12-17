# Component mass / CG roll-up and inertia estimates for the CAD configurations. Inputs: CAD mass CSV (as TSV) + v4 hull part table.
struct Row
    name::String; group::String; m::Float64            # kg
    x::Float64; y::Float64; z::Float64                 # m (CAD axes, x aft from the bow)
    Lx::Float64; Ly::Float64; Lz::Float64              # bounding dims of the part for its own inertia (m)
    yoff::Float64                                      # >0: row stands for a left/right pair at +-yoff (mass split in two halves)
end

function load_tsv(path)
    rows = Vector{Vector{String}}()
    for l in eachline(path)
        isempty(strip(l)) && continue
        push!(rows, split(l, '\t'))
    end
    return rows
end

# own-inertia box dimensions by part type (m); chosen from the CAD (planform spans/chords, hull stations, rod lengths)
function dims(name::String, group::String, x::Float64, y::Float64, m::Float64)
    n = lowercase(name)
    foot(c, span, sweep) = (c + tan(sweep * D2R) * span, span, 0.035)
    if occursin("w1", n) && group == "printed wing"; return (foot(0.255, 0.224, 15)..., 0.0)
    elseif occursin("w2", n) && group == "printed wing"; return (foot(0.200, 0.246, 15)..., 0.0)
    elseif occursin("aileron", n) && group == "printed wing"; return (0.04, 0.246, 0.01, 0.0)
    elseif occursin("flap", n) && group == "printed wing"; return (0.04, 0.125, 0.01, 0.0)
    elseif occursin("tailplane", n) || occursin("elevator", n); return (foot(0.13, 0.119, 45)..., 0.0)
    elseif occursin("float", n); return (0.29, 0.0135, 0.05, 0.0)
    elseif occursin("fin_lower", n); return (0.22, 0.012, 0.125, 0.0)
    elseif occursin("fin_upper", n); return (0.25, 0.012, 0.15, 0.0)
    elseif occursin("rudder", n); return (0.09, 0.01, 0.20, 0.0)
    elseif occursin("nacelle", n); return (0.163, 0.041, 0.041, 0.0)
    elseif occursin("pylon", n); return (0.14, 0.015, 0.06, 0.0)
    elseif occursin("lid_battery", n); return (0.182, 0.066, 0.02, 0.0)
    elseif occursin("lid_servo", n); return (0.07, 0.052, 0.02, 0.0)
    elseif startswith(n, "h") && group == "printed hull"
        r = Dict("h1" => (0.0, 0.24), "h2" => (0.24, 0.456), "h3" => (0.456, 0.69), "h4" => (0.69, 0.92), "h5" => (0.92, 1.1505))
        k = n[1:2]; (a, b) = r[k]; return (b - a, 0.089, 0.12, 0.0)
    elseif occursin("carbon spar tube", n); return (0.008, 0.79, 0.008, 0.0)
    elseif occursin("tail spar", n); return (0.004, 0.52, 0.004, 0.0)
    elseif occursin("aileron torque", n); return (0.002, 0.50, 0.002, 0.27)
    elseif occursin("flap torque", n); return (0.004, 0.26, 0.004, 0.18)
    elseif occursin("elevator spine", n); return (0.002, 0.37, 0.002, 0.20)
    elseif occursin("pushrod", n); return (0.55, 0.005, 0.005, 0.0)
    elseif occursin("wiring", n); return (1.0, 0.05, 0.05, 0.0)
    elseif occursin("edf", n); return (0.04, 0.035, 0.035, 0.03)
    elseif occursin("contra", n); return (0.10, 0.03, 0.03, 0.0)
    elseif occursin("battery", n) && group == "battery"; return (0.075, 0.035, 0.025, 0.0)
    elseif occursin("cradle", n); return (0.14, 0.05, 0.03, 0.0)
    elseif occursin("runcam", n); return (0.04, 0.03, 0.03, 0.0)
    else return (0.02, 0.02, 0.02, 0.0); end
end

function load_design(tag="lw_3S1300")
    rows = Row[]
    for r in load_tsv(joinpath(ROOT, "inputs", "mass_design_$(tag).tsv"))
        name, group = r[1], r[2]
        m = parse(Float64, r[4]) / 1000; x = parse(Float64, r[5]) / 1000; y = parse(Float64, r[6]) / 1000; z = parse(Float64, r[7]) / 1000
        (Lx, Ly, Lz, yo) = dims(name, group, x, y, m)
        push!(rows, Row(name, group, m, x, y, z, Lx, Ly, Lz, yo))
    end
    return rows
end

function load_v4_hull(; hyper=false)
    rows = Row[]
    for r in load_tsv(joinpath(ROOT, "inputs", "hull_v4_parts.tsv"))
        name = r[1]; mlw = parse(Float64, r[3]); mhy = parse(Float64, r[4])
        x = parse(Float64, r[5]) / 1000; y = parse(Float64, r[6]) / 1000; z = parse(Float64, r[7]) / 1000
        x0 = r[8] == "None" ? NaN : parse(Float64, r[8]) / 1000; x1 = r[9] == "None" ? NaN : parse(Float64, r[9]) / 1000
        Lx = isnan(x0) ? (startswith(name, "LID_battery") ? 0.182 : 0.07) : x1 - x0
        Ly = startswith(name, "LID_battery") ? 0.066 : (startswith(name, "LID") ? 0.052 : 0.089)
        Lz = startswith(name, "LID") ? 0.02 : 0.12
        push!(rows, Row("v4_" * name, "printed hull", (hyper ? mhy : mlw) / 1000, x, y, z, Lx, Ly, Lz, 0.0))
    end
    return rows
end

is_hull(r::Row) = r.group == "printed hull"
is_wingpanel(r::Row) = r.group == "printed wing" && (occursin("W1", r.name) || occursin("W2", r.name))
is_tailpanel(r::Row) = r.group == "printed tail" && occursin("tailplane", r.name)
is_rigid(r::Row) = is_hull(r) || r.group == "printed float" || (r.group == "printed tail" && (occursin("fin", r.name) || occursin("pylon", r.name) || occursin("nacelle", r.name)))

function scale_rows(rows, pred, add_kg)       # spread +add_kg over rows matching pred, pro rata to their current mass
    tot = sum(r.m for r in rows if pred(r))
    return [pred(r) ? Row(r.name, r.group, r.m * (1 + add_kg / tot), r.x, r.y, r.z, r.Lx, r.Ly, r.Lz, r.yoff) : r for r in rows]
end

function config_rows(cfg::Symbol)
    base = load_design("lw_3S1300")
    if cfg == :lw_design
        return base
    elseif cfg == :v4 || cfg == :v4_hyper
        keep = [r for r in base if !is_hull(r)]
        rows = vcat(keep, load_v4_hull(hyper=(cfg == :v4_hyper)))
        # +2.3 g of extra PETG pins (hull report: 21xP4+19xP3 -> 29xP4+23xP3), placed where the existing pin row is
        pin = first(r for r in base if startswith(r.name, "PIN_P4"))
        push!(rows, Row("extra_pins_v4", "printed pins", 0.0023, pin.x, 0.0, pin.z, 0.02, 0.02, 0.02, 0.0))
        return rows
    elseif cfg == :optB
        rows = scale_rows(base, r -> is_wingpanel(r) || is_tailpanel(r), 0.135)   # wing/tail panels 0.5 -> 0.8 mm: +135 g
        rows = scale_rows(rows, is_rigid, 0.049)                                   # hull/fin/floats/nacelle/lids 0.8 -> 1.0 mm: +49 g
        st = r -> r.group in ("printed wing", "printed tail", "printed float", "printed hull") || startswith(r.name, "PETG")
        rows = scale_rows(rows, st, 0.040)                                         # 14 extra joints incl. pins and glue: +40 g
        return rows
    elseif cfg == :v4_optB                # v4 hull (already 1.2 mm, includes its 4 new joints) + Option B for everything else
        rows = config_rows(:v4)
        rows = scale_rows(rows, r -> is_wingpanel(r) || is_tailpanel(r), 0.135)
        rows = scale_rows(rows, r -> r.group == "printed float" || (r.group == "printed tail" && (occursin("fin", r.name) || occursin("pylon", r.name) || occursin("nacelle", r.name))), 0.012)
        rows = scale_rows(rows, r -> r.group in ("printed wing", "printed tail", "printed float"), 0.028)   # wing/tail/float joints
        return rows
    elseif cfg == :v4_wingB               # v4 hull + the 0.8 mm wing panels only (+135 g all in the wings), tail/fin/floats as design
        return scale_rows(config_rows(:v4), is_wingpanel, 0.135)
    end
    error("unknown config $cfg")
end

struct MassProps
    m::Float64; x::Float64; y::Float64; z::Float64
    Ixx::Float64; Iyy::Float64; Izz::Float64          # about the CG, kg m2
    Ixz::Float64
end

function expand(rows)           # split pair rows into halves at +-yoff
    out = Row[]
    for r in rows
        if r.yoff > 0
            for s in (-1, 1)
                push!(out, Row(r.name, r.group, r.m / 2, r.x, s * r.yoff, r.z, r.Lx, r.Ly, r.Lz, 0.0))
            end
        else
            push!(out, r)
        end
    end
    return out
end

function massprops(rows; extra=Row[])
    R = expand(vcat(rows, extra))
    m = sum(r.m for r in R)
    x = sum(r.m * r.x for r in R) / m; y = sum(r.m * r.y for r in R) / m; z = sum(r.m * r.z for r in R) / m
    Ixx = 0.0; Iyy = 0.0; Izz = 0.0; Ixz = 0.0
    for r in R
        dx = r.x - x; dy = r.y - y; dz = r.z - z
        Ixx += r.m * (dy^2 + dz^2) + r.m * (r.Ly^2 + r.Lz^2) / 12
        Iyy += r.m * (dx^2 + dz^2) + r.m * (r.Lx^2 + r.Lz^2) / 12
        Izz += r.m * (dx^2 + dy^2) + r.m * (r.Lx^2 + r.Ly^2) / 12
        Ixz += r.m * dx * dz
    end
    return MassProps(m, x, y, z, Ixx, Iyy, Izz, Ixz)
end

pct_mac(x) = (x - XMAC_LE) / MAC
x_of_pct(p) = XMAC_LE + p * MAC

function group_breakdown(rows)
    d = Dict{String,Float64}()
    for r in rows; d[r.group] = get(d, r.group, 0.0) + r.m; end
    return sort(collect(d); by=x -> -x[2])
end

"""Nose-ballast mass (kg, at the bow pocket x=0.060 m, z=0.025 m) to bring the CG to x_target; negative = remove.
Also the battery shift (m, + = aft) that would do it instead."""
function ballast_for(rows, x_target)
    mp = massprops(rows)
    xb = 0.060
    mb = mp.m * (mp.x - x_target) / (x_target - xb)
    batt = first(r for r in rows if r.group == "battery")
    dxb = mp.m * (x_target - mp.x) / batt.m
    return (m_ballast=mb, dx_batt=dxb)
end
