# gates, scorecard, Markdown report, diff vs a previous scorecard
function gate_eval(g, v)
    k = g["kind"]
    k == "info" && return "INFO"
    (v === nothing || (v isa Real && !(v isa Bool) && !isfinite(v))) && return "FAIL"
    if k == "bool_false"; return v ? "FAIL" : "PASS" end
    if k == "min"; return v >= g["pass"] ? "PASS" : (v >= g["warn"] ? "WARN" : "FAIL") end
    if k == "max"; return v <= g["pass"] ? "PASS" : (v <= g["warn"] ? "WARN" : "FAIL") end
    "INFO"
end
worst(ss) = "FAIL" in ss ? "FAIL" : ("WARN" in ss ? "WARN" : "PASS")
"Per-vehicle gate view: optional keys desc_<V>/pass_<V>/warn_<V>/src_<V> in gates.toml override the shared entry for that vehicle only (2026-12-14: SV1 text neutralisation + SV1-only T8 threshold)."
function gate_for(g, vn)
    isempty(vn) && return g
    any(k -> endswith(k, "_" * vn), keys(g)) || return g
    h = Dict{String,Any}(g)
    for f in ("desc", "pass", "warn"); haskey(g, f * "_" * vn) && (h[f] = g[f * "_" * vn]) end
    h
end
function apply_gates!(vres, gates, vn::AbstractString="")
    for tid in collect(keys(vres["tests"]))
        tr = Dict{String,Any}(vres["tests"][tid]); vres["tests"][tid] = tr
        gl = Dict{String,Any}[]
        for g0 in gates
            g0["test"] == tid || continue
            g = gate_for(g0, vn)
            v = get(tr["metrics"], g["metric"], nothing)
            gd = Dict{String,Any}("id" => g["id"], "metric" => g["metric"], "value" => v, "status" => gate_eval(g, v), "kind" => g["kind"], "pass" => g["pass"], "warn" => g["warn"], "unit" => g["unit"], "desc" => g["desc"])
            haskey(g0, "src_" * vn) && !isempty(vn) && (gd["src"] = g0["src_" * vn])
            push!(gl, gd)
        end
        tr["gates"] = gl; tr["status"] = worst([x["status"] for x in gl if x["status"] != "INFO"])
    end
    vres["status"] = worst([tr["status"] for tr in values(vres["tests"])])
end
fmtv(v) = v === nothing ? "-" : v isa Bool ? string(v) : v isa Real ? (isfinite(v) ? string(round(v; sigdigits=4)) : "n/a") : string(v)
const TORDER = ["T0", "T1", "T2", "T3", "T4", "T5", "T6a", "T6b", "T7", "T8", "T9", "T10"]
const TNAME = Dict("T0" => "IBIT: surfaces, SERVO 94/95, ISM health, boot interlocks", "T1" => "Mass, CG & static stability", "T2" => "Takeoff, hump & climb-out (EDF ramp-off)", "T3" => "IGE-OGE height hold",
                   "T4" => "Pop-up turns 20/30 deg", "T5" => "Gusts & waves", "T6a" => "One bow EDF fails mid-hump", "T6b" => "Power-off flare", "T7" => "Sensor-in-the-loop & fault injection", "T8" => "Dyad physical system: servo rates/currents, BEC, ESC/EDF/tail, battery sag, endurance", "T9" => "Pitot loss mid-mission: hold/synthetic airspeed, safe return to the launch point (PL_ENABLE = 1 only)")
TNAME["T10"] = "Adaptive cruise height & speed-height mixing"   # [2026-12-16 GEA]
const BQ = "\x60"
function diff_scorecards(cur, prev)
    rows = Any[]
    for (vn, v) in cur["vehicles"], (tid, tr) in v["tests"], g in tr["gates"]
        pv = try prev["vehicles"][vn]["tests"][tid] catch; nothing end
        pv === nothing && continue
        pg = findfirst(x -> x["id"] == g["id"], pv["gates"]); pg === nothing && continue
        pgv = pv["gates"][pg]; a, b = pgv["value"], g["value"]
        changed = pgv["status"] != g["status"]
        rel = (a isa Real && b isa Real && !(a isa Bool) && !(b isa Bool) && isfinite(a) && isfinite(b)) ? (b - a) / max(abs(a), 1e-9) : 0.0
        (changed || abs(rel) > 0.05) && push!(rows, (vn, g["id"], a, b, pgv["status"], g["status"]))
    end
    rows
end
function write_report(io, sc, gates, prev, prevpath)
    vs = sort(collect(keys(sc["vehicles"])))
    println(io, "# Snoopy flight-controls regression report \n")
    println(io, "Run ", BQ, sc["run_id"], BQ, " on ", sc["host"], ", ", sc["timestamp_local"], " (", sc["tz"], "), Julia ", sc["julia_version"], ", suite ", sc["suite_version"], ", runtime ", round(sc["runtime_s"]; digits=1), " s.\n")
    println(io, "Inputs: mass/CG ", BQ, sc["inputs"]["mass_cg_json"], BQ, " (rev \"", sc["inputs"]["mass_cg_rev"], "\", sha256 ", sc["inputs"]["mass_cg_sha256"][1:12], "...).\n")
    println(io, "## Overall\n")
    println(io, "| test | ", join(vs, " | "), " |"); println(io, "|---|", repeat("---|", length(vs)))
    for tid in TORDER
        any(haskey(sc["vehicles"][v]["tests"], tid) for v in vs) || continue
        println(io, "| ", tid, " ", TNAME[tid], " | ", join([haskey(sc["vehicles"][v]["tests"], tid) ? "**" * sc["vehicles"][v]["tests"][tid]["status"] * "**" : "-" for v in vs], " | "), " |")
    end
    println(io, "| **overall** | ", join(["**" * sc["vehicles"][v]["status"] * "**" for v in vs], " | "), " |\n")
    println(io, "## Gate detail\n")
    println(io, "| gate | description | gate (pass / warn) | ", join(["$v value | $v" for v in vs], " | "), " |")
    println(io, "|---|---|---|", repeat("---|---|", length(vs)))
    for g in gates
        tid = g["test"]; cells = String[]
        for v in vs
            t = get(sc["vehicles"][v]["tests"], tid, nothing)
            if t === nothing; push!(cells, "-", "-"); continue end
            gi = findfirst(x -> x["id"] == g["id"], t["gates"]); gg = t["gates"][gi]
            push!(cells, fmtv(gg["value"]) * " " * g["unit"], gg["status"])
        end
        gs = g["kind"] == "min" ? ">= $(g["pass"]) / >= $(g["warn"])" : g["kind"] == "max" ? "<= $(g["pass"]) / <= $(g["warn"])" : g["kind"] == "bool_false" ? "false" : "info"
        println(io, "| ", g["id"], " | ", g["desc"], " | ", gs, " | ", join(cells, " | "), " |")
    end
    if any(haskey(sc["vehicles"][v], "mission") for v in vs)
        println(io, "\n## Standard mission (takeoff -> figure-8 -> power-off landing), Blender replay CSVs in trajectories/\n")
        println(io, "| vehicle | csv | duration s | min float gap mm | max bank deg | td sink m/s | td bounce mm | flare swing mm |"); println(io, "|---|---|---|---|---|---|---|---|")
        for v in vs; haskey(sc["vehicles"][v], "mission") || continue; m = sc["vehicles"][v]["mission"]
            println(io, "| $v | ", BQ, "trajectories/", m["csv"], BQ, " | $(fmtv(m["duration_s"])) | $(fmtv(m["min_float_gap_mm"])) | $(fmtv(m["max_bank_deg"])) | $(fmtv(m["td_sink_mps"])) | $(fmtv(m["td_bounce_mm"])) | $(fmtv(m["flare_h_reversal_mm"])) |") end
    end
    println(io, "\n## Mass properties used\n")
    println(io, "| vehicle | mass kg | CG % MAC | z_cg mm | Ixx / Iyy / Izz kg m2 |"); println(io, "|---|---|---|---|---|")
    for v in vs; m = sc["vehicles"][v]["mass"]; println(io, "| $v | $(fmtv(m["m_kg"])) | $(fmtv(m["cg_pct"])) | $(fmtv(1000m["zcg_m"])) | $(fmtv(m["Ixx"])) / $(fmtv(m["Iyy"])) / $(fmtv(m["Izz"])) |") end
    println(io, "\n## Diff vs previous run\n")
    if prev === nothing
        println(io, "No previous scorecard found (first run): this run is the baseline.")
    else
        d = diff_scorecards(sc, prev)
        println(io, "Compared with ", BQ, prevpath, BQ, ": ", length(d), " gate(s) changed status or moved > 5 %.\n")
        if !isempty(d)
            println(io, "| vehicle | gate | previous | now | status |"); println(io, "|---|---|---|---|---|")
            for r in d; println(io, "| $(r[1]) | $(r[2]) | $(fmtv(r[3])) | $(fmtv(r[4])) | $(r[5]) -> $(r[6]) |") end
        end
    end
    println(io, "\n## Model notes / assumptions\n")
    for n in sc["notes"]; println(io, "- ", n) end
end
