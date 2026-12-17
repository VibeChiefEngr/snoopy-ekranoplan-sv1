-- Lua SIL parity harness for generated/snoopy_fc.lua (deterministic, no ArduPilot needed).
-- Mocks the ArduPilot scripting API used by the script (ahrs, rangefinder, SRV_Channels, gcs, millis, param, vehicle, arming, battery, gps, airspeed),
-- loads the generated .param file into the mock parameter store, replays the Julia FACS golden frames (generated/golden/*.csv: the exact ISM bus +
-- flight-director inputs the Julia FACS saw at each 20 Hz frame) and asserts frame-by-frame parity of the Mode Manager / FACS / pitch-target outputs.
-- Then runs the boot-interlock matrix (vs the Julia Mode Manager) and Lua-side IBIT preflight fault cases.  usage: lua tools/test_lua_sil.lua [generated_dir]
local GEN = arg[1] or "generated"
local TOL = 1e-9
local function readcsv(path)
    local f = assert(io.open(path, "r")); local hdr, rows, first = {}, {}, true
    for line in f:lines() do
        local fl = {}; for x in (line .. ","):gmatch("([^,]*),") do fl[#fl + 1] = x end
        if first then hdr = fl; first = false
        else local r = {}; for i, k in ipairs(hdr) do local v = fl[i]; if v == "nan" then r[k] = 0 / 0 else r[k] = tonumber(v) or v end end; rows[#rows + 1] = r end
    end
    f:close(); return hdr, rows
end
local function readparam(path)
    local p = {}
    for line in io.lines(path) do
        local k, v = line:match("^([%w_]+)%s+([%-%d%.eE]+)")
        if k then p[k] = tonumber(v) end
    end
    return p
end
local function mk_env(cur, store, rec)
    local function vec(z, x, y) return { z = function(_) return z end, x = function(_) return x or 0.0 end, y = function(_) return y or 0.0 end } end
    _G.ahrs = { get_roll = function(_) return cur.phi end, get_pitch = function(_) return cur.theta end, get_yaw = function(_) return cur.psi end,
        get_velocity_NED = function(_) return vec(-cur.hdot_est, cur.vn or 0.0, cur.ve or 0.0) end, wind_estimate = function(_) return vec(0, cur.wn or 0.0, cur.we or 0.0) end,
        get_relative_position_NED_home = function(_) if cur.pn == nil then return nil end; return vec(0, cur.pn, cur.pe or 0.0) end, airspeed_estimate = function(_) return cur.v_est end,
        get_accel = function(_) return vec(-cur.az_est) end, healthy = function(_) return cur.ahrs_ok ~= false end }
    _G.rangefinder = { status_orient = function(_, o) assert(o == 25); return (cur.tof_ok == 1) and 4 or 1 end,
        distance_orient = function(_, o) return cur.h_est / (math.cos(cur.theta) * math.cos(cur.phi)) end }
    _G.SRV_Channels = { set_output_pwm = function(_, fn, pwm) rec.pwm[fn] = pwm end }
    _G.gcs = { send_text = function(_, sev, msg) rec.text[#rec.text + 1] = msg end, send_named_float = function(_, n, v) end }
    _G.millis = function() return { tofloat = function(_) return cur.t * 1000 end } end
    local prefix = {}
    _G.param = { get = function(_, n) return store[n] end,
        add_table = function(_, key, pfx, n) prefix[key] = pfx; return true end,
        add_param = function(_, key, idx, name, dflt) local k = prefix[key] .. name; if store[k] == nil then store[k] = dflt end; return true end }
    _G.vehicle = { set_target_throttle_rate_rpy = function(_, thr, r, p, y) rec.tgt = { thr, r, p, y }; rec.ntgt = rec.ntgt + 1 end }
    _G.arming = { is_armed = function(_) return cur.armed ~= false end }
    _G.battery = { voltage = function(_, i) return cur.batt_v or 12.45 end, capacity_remaining_pct = function(_, i) return cur.soc or 95 end }
    _G.gps = { status = function(_, i) return cur.gps_status or 3 end }
    _G.airspeed = { healthy = function(_, i) return cur.pitot_ok ~= false end }
end
local function load_fc(store, cur)
    local rec = { pwm = {}, text = {}, ntgt = 0 }
    mk_env(cur, store, rec); SNOOPY_FC = nil
    local chunk = assert(loadfile(GEN .. "/snoopy_fc.lua"))
    local upd = chunk()
    return upd, rec
end
local function eqnum(a, b) if a ~= a and b ~= b then return 0 end; if a ~= a or b ~= b then return math.huge end; return math.abs(a - b) end
local results, nfail, nerr = {}, 0, 0
local scen = { "cruise_steps", "turn_large8", "turn_tight30", "lgust_tail1p5", "tof_dropout_recovery", "t6b_flare",
               "t10_seastate", "t10_tofdrop", "t10_tofbias", "t10_pitotdrop", "t10_speedstep", "t10_lgust_low" }   -- [2026-12-16 GEA] T10 scenarios
local GEAMAX = { all = 0, t10 = 0, where = "-" }
for _, vn in ipairs({ "V1" }) do
    local pfile = readparam(GEN .. "/snoopy_" .. vn:lower() .. ".param")
    for _, sc in ipairs(scen) do
        local _, rows = readcsv(GEN .. "/golden/" .. vn .. "_" .. sc .. ".csv")
        local ok, msg = pcall(function()
            local store = {}; for k, v in pairs(pfile) do store[k] = v end; store.SNP_INITM = 4      -- start in CRUISE like the Julia runs
            local cur = {}
            local upd, rec = load_fc(store, cur)
            local maxd, nmode, nframes, modes, worst = 0, 0, 0, {}, "-"
            for i, r in ipairs(rows) do
                for k, v in pairs(r) do cur[k] = v end
                store.SNP_HCMD = r.h_cmd; store.SNP_VCMD = r.v_cmd; store.SNP_PSIEN = r.psi_en; store.SNP_PSIC = r.psi_cmd
                store.SNP_TCLS = r.tcls; store.SNP_MREQ = r.mreq; store.SNP_PCUT = r.pcut
                store.SNP_LOWOK = r.low_ok; store.SNP_GEAE = 0     -- [GEA] the Julia ISM estimator outputs are injected via SNOOPY_SIL_BUS (estimators tested separately below)
                SNOOPY_SIL_BUS = { wave = r.wave_amp_est, gust = r.gust_u_rms, rej_rate = r.tof_rej_rate, n_reseed = r.n_tof_reseed, imu_ok = r.imu_ok == 1,
                                   synth = r.synth == 1, pitot_lost = r.pitot_lost == 1, pl_latched = r.pl_latched == 1 }
                local f2, p2 = upd(); assert(f2 == upd and p2 == 50, "update must reschedule itself every 50 ms")
                local S = SNOOPY_FC
                if S.M.mode ~= r.mode or S.F.tph ~= r.tph or (S.O.hauth and 1 or 0) ~= r.hauth or (S.F.td and 1 or 0) ~= r.td then nmode = nmode + 1 end
                for _, pr in ipairs({ { S.O.h_ref, r.h_ref, "h_ref" }, { S.O.hdot_ref, r.hdot_ref, "hdot_ref" }, { S.O.ihi, r.ihi, "ihi" }, { S.O.phi_cmd, r.phi_cmd, "phi_cmd" }, { S.O.thr, r.thr, "thr" },
                                      { S.O.th_hold, r.th_hold, "th_hold" }, { S.O.flare_bias, r.flare_bias, "flare_bias" }, { S.O.elev_release, r.elev_release, "elev_release" }, { S.O.thc, r.thc, "thc" }, { S.F.HT, r.HT, "HT" },
                                      { S.F.hrm.dh, r.hrm_dh, "hrm_dh" }, { S.F.hrm.dhd, r.hrm_dhd, "hrm_dhd" }, { S.F.hrm.on and 1 or 0, r.hrm_on, "hrm_on" }, { S.F.hrm.reason, r.hrm_reason, "hrm_reason" },
                                      { S.F.hrm.floor, r.hrm_floor, "hrm_floor" }, { S.O.v_ref, r.v_ref, "v_ref" }, { S.O.de_ff, r.de_ff, "de_ff" } }) do
                    local d = eqnum(pr[1], pr[2]); if d > maxd then maxd = d; worst = pr[3] .. "@t=" .. string.format("%.2f", r.t) end
                    if pr[3]:sub(1, 3) == "hrm" or pr[3] == "v_ref" or pr[3] == "de_ff" or pr[3] == "h_ref" or pr[3] == "thr" or pr[3] == "thc" then
                        if d > GEAMAX.all then GEAMAX.all = d; GEAMAX.where = vn .. " " .. sc .. " " .. pr[3] end
                        if sc:sub(1, 3) == "t10" and d > GEAMAX.t10 then GEAMAX.t10 = d end
                    end
                end
                if os.getenv("SIL_DEBUG") == vn .. "_" .. sc and math.abs(S.O.ihi - r.ihi) > 1e-12 and not DBG_DONE then DBG_DONE = true; print(string.format("%.2f lua ihi %.6f jl %.6f | HT %.6f %.6f | h %.6f tof %d", r.t, S.O.ihi, r.ihi, S.F.HT, r.HT, S.B.h, r.tof_ok)) end
                modes[r.mode] = true; nframes = nframes + 1
            end
            local ml = {}; for m, _ in pairs(modes) do ml[#ml + 1] = tostring(math.floor(m)) end; table.sort(ml)
            local pass = nmode == 0 and maxd <= TOL and rec.ntgt > 0
            if not pass then nfail = nfail + 1 end
            results[#results + 1] = string.format("%-4s %-22s %s  frames %4d  modes {%s}  discrete mismatches %d  max |dLua-Julia| %.3e (%s)  targets %d",
                vn, sc, pass and "PASS" or "FAIL", nframes, table.concat(ml, ","), nmode, maxd, worst, rec.ntgt)
        end)
        if not ok then nerr = nerr + 1; nfail = nfail + 1; results[#results + 1] = string.format("%-4s %-22s ERROR %s", vn, sc, tostring(msg)) end
    end
end
SNOOPY_SIL_BUS = nil
-- ---- [2026-12-16 GEA] estimator parity: replay the Julia ISM per-sample ToF innovations / fast airspeed through the standalone Lua module
for _, vn in ipairs({ "V1" }) do
    for _, sc in ipairs({ "t10_seastate", "t10_lgust_low" }) do
        local ok, msg = pcall(function()
            local mod = dofile(GEN .. "/snoopy_gea_" .. vn:lower() .. ".lua"); local G = mod.GEA
            local _, rows = readcsv(GEN .. "/golden/" .. vn .. "_gea_est_" .. sc .. ".csv")
            local E = G.est_new(mod.CONFIG.ES, rows[1].x, rows[1].y1)
            local maxd, worst, nt, np = 0, "-", 0, 0
            local function chk(a, b, w) local d = eqnum(a, b); if d > maxd then maxd = d; worst = w end end
            for i = 2, #rows do
                local q = rows[i]
                if q.kind == 1 then local rm = G.innov_filter(E, q.x); local c, sg = G.wave_update(E, rm); chk(rm, q.y1, "rm"); chk(c, q.y2, "crest"); chk(sg, q.y3, "sigma"); nt = nt + 1
                else local g, sg = G.gust_update(E, q.x); chk(g, q.y1, "gust_rms"); chk(sg, q.y2, "gust_sigma"); np = np + 1 end
            end
            local pass = maxd <= TOL and nt + np > 100
            if not pass then nfail = nfail + 1 end
            if maxd > GEAMAX.all then GEAMAX.all = maxd; GEAMAX.where = vn .. " est " .. sc .. " " .. worst end
            if maxd > GEAMAX.t10 then GEAMAX.t10 = maxd end
            results[#results + 1] = string.format("%-4s est:%-18s %s  ToF samples %5d  pitot samples %5d  max |dLua-Julia| %.3e (%s)", vn, sc, pass and "PASS" or "FAIL", nt, np, maxd, worst)
        end)
        if not ok then nerr = nerr + 1; nfail = nfail + 1; results[#results + 1] = string.format("%-4s est:%-18s ERROR %s", vn, sc, tostring(msg)) end
    end
end
-- ---- [GEA] flight-path smoke: script-side estimators on (SNP_GEAE = 1) with the mock rangefinder/airspeed; must run and stay finite
for _, vn in ipairs({ "V1" }) do
    local ok, msg = pcall(function()
        local pfile = readparam(GEN .. "/snoopy_" .. vn:lower() .. ".param")
        local _, rows = readcsv(GEN .. "/golden/" .. vn .. "_t10_seastate.csv")
        local store = {}; for k, v in pairs(pfile) do store[k] = v end; store.SNP_INITM = 4; store.SNP_GEAE = 1
        local cur = {}; local upd, rec = load_fc(store, cur); local bad, nlow = 0, 0
        for _, r in ipairs(rows) do for k, v in pairs(r) do cur[k] = v end; store.SNP_HCMD = r.h_cmd; store.SNP_VCMD = r.v_cmd; upd()
            local S = SNOOPY_FC; if S.O.thc ~= S.O.thc or S.B.wave ~= S.B.wave or S.B.gust ~= S.B.gust then bad = bad + 1 end; if S.F.hrm.on then nlow = nlow + 1 end end
        if bad > 0 then nfail = nfail + 1 end
        results[#results + 1] = string.format("%-4s smoke:geae_on_seastate %s  frames %d  non-finite %d  low-frames %d (informative, script-side estimator)", vn, bad == 0 and "PASS" or "FAIL", #rows, bad, nlow)
    end)
    if not ok then nerr = nerr + 1; nfail = nfail + 1; results[#results + 1] = string.format("%-4s smoke:geae_on_seastate ERROR %s", vn, tostring(msg)) end
end
-- ---- boot interlocks vs the Julia Mode Manager + Lua IBIT preflight fault cases
local _, boot = readcsv(GEN .. "/golden/boot_matrix.csv")
local pfile = readparam(GEN .. "/snoopy_v1.param")
local function boot_case(name, setup, expect_takeoff)
    local ok, msg = pcall(function()
        local store = {}; for k, v in pairs(pfile) do store[k] = v end
        store.SNP_INITM = 1; store.SNP_MREQ = 2; store.SNP_IBT_OK = 1
        local cur = { t = 0, h_est = 0.017, hdot_est = 0, v_est = 0, phi = 0, theta = 0.05, psi = 0, az_est = 0, tof_ok = 1, armed = true }
        setup(store, cur)
        local upd, rec = load_fc(store, cur)
        for k = 1, 20 do cur.t = k * 0.05; upd() end
        local S = SNOOPY_FC; local took = S.M.mode == 2
        local edf_ok = (not took) and rec.pwm[94] == 1000 and rec.pwm[95] == 1000 or took
        local pass = (took == expect_takeoff) and edf_ok
        if not pass then nfail = nfail + 1 end
        results[#results + 1] = string.format("boot %-28s %s  takeoff %-5s (expected %-5s)  ibit_pass %-5s batt_ok %-5s  EDF 94/95 held at %s us",
            name, pass and "PASS" or "FAIL", tostring(took), tostring(expect_takeoff), tostring(S.M.ibit_pass), tostring(S.M.batt_ok), tostring(rec.pwm[94]))
    end)
    if not ok then nerr = nerr + 1; nfail = nfail + 1; results[#results + 1] = "boot " .. name .. " ERROR " .. tostring(msg) end
end
for _, b in ipairs(boot) do
    boot_case("julia:" .. b.case, function(store, cur) store.SNP_IBT_OK = b.ibit_pass; cur.armed = (b.armed == 1); cur.batt_v = b.batt_v; cur.soc = b.batt_soc end, b.takeoff_entered == 1)
end
boot_case("lua:tof_no_data", function(s, c) c.tof_ok = 0 end, false)
boot_case("lua:tof_out_of_range", function(s, c) c.h_est = 3.5 end, false)
boot_case("lua:gps_no_3d_fix", function(s, c) c.gps_status = 2 end, false)
boot_case("lua:pitot_unhealthy", function(s, c) c.pitot_ok = false end, false)
boot_case("lua:ahrs_unhealthy", function(s, c) c.ahrs_ok = false end, false)
boot_case("lua:servo94_duplicated", function(s, c) s.SERVO5_FUNCTION = 94 end, false)
boot_case("lua:surface_ibit_not_run", function(s, c) s.SNP_IBT_OK = 0 end, false)

-- ---- pitot/airspeed-loss safe return (SNP_PLEN = 1): hold/blend continuity, latch, one CRITICAL STATUSTEXT, SETTLE -> TURN/RETURN -> LAND (power cut + flare)
local function pl_case(name, psi0, pn0, check)
    local ok, msg = pcall(function()
        local pf1 = readparam(GEN .. "/snoopy_v1.param")
        local store = {}; for k, v in pairs(pf1) do store[k] = v end; store.SNP_INITM = 4
        assert(store.SNP_PLEN == 1, "SV1 param file must enable SNP_PLEN")
        local cur = { t = 0, h_est = 0.11, hdot_est = 0, v_est = 14.0, phi = 0, theta = 0.03, psi = psi0, az_est = 0, tof_ok = 1, armed = true, vn = 14.0 * math.cos(psi0), ve = 14.0 * math.sin(psi0), pn = pn0, pe = 0.0 }
        store.SNP_VEH = 1; store.SNP_HCMD = 0.11; store.SNP_VCMD = 14.0
        local upd, rec = load_fc(store, cur)
        local vprev, vstep, phases, lat = 14.0, 0.0, {}, nil
        for k = 1, 20 * 60 do
            cur.t = k * 0.05
            if cur.t > 1.0 then cur.pitot_ok = false; cur.v_est = 0 / 0 end
            cur.pn = cur.pn + cur.vn * 0.05; cur.pe = cur.pe + cur.ve * 0.05
            store.SNP_HCMD = 0.11; store.SNP_VCMD = 14.0; store.SNP_PSIEN = 0; store.SNP_TCLS = 0; store.SNP_MREQ = 0; store.SNP_PCUT = 0
            upd()
            local S = SNOOPY_FC; local v = S.B.v; vstep = math.max(vstep, math.abs(v - vprev)); vprev = v
            phases[S.PL.phase] = true
            if S.M.mode == 6 and not lat then lat = cur.t end
        end
        check.final(SNOOPY_FC, rec, vstep, phases)
    end)
    if not ok then nerr = nerr + 1; nfail = nfail + 1; results[#results + 1] = "pl " .. name .. " ERROR " .. tostring(msg) else results[#results + 1] = "pl " .. name .. " PASS" end
end
local function PL_D_CUT_CFG()
    local f = assert(io.open(GEN .. "/snoopy_fc.lua")); local src = f:read("a"); f:close()
    return tonumber(src:match("PL = {[^}]-D_CUT = ([%d%.]+)"))
end
local function count_sev(rec, txt) local n = 0; for _, m in ipairs(rec.text) do if m == txt then n = n + 1 end end; return n end
pl_case("loss_aligned_to_home", math.pi, 400.0, { final = function(S, rec, vstep, ph)
    assert(S.PL.latched and S.PL.conf == 0, "latched, confidence decayed to 0")
    assert(vstep < 0.6, "airspeed estimate must stay continuous (max step " .. vstep .. ")")
    assert(ph[1] and ph[3] and ph[4] and not ph[2], "SETTLE -> RETURN -> LAND with no turn when already within 20 deg of home")
    assert(count_sev(rec, "PITOT LOST: HOLD/SYNTH ASPD, RTL ENGAGED") == 1, "exactly one engage message")
    assert(count_sev(rec, "PITOT LOST: RTL LAND, POWER CUT") == 1, "one land message")
    assert(S.M.mode == 6 and S.FD.pcut and S.FD.mreq == 1, "FLARE with power cut")
    local dc = PL_D_CUT_CFG()
    assert(S.PL.d_cut_at <= dc and S.PL.d_cut_at > dc - 4.0, "cut at PL_D_CUT " .. tostring(dc) .. ", got " .. tostring(S.PL.d_cut_at))
    assert(S.FD.v_cmd <= 13.0 + 1e-9, "speed commanded <= PL_V_RTL")
end })
pl_case("loss_heading_away_turns", 0.0, 300.0, { final = function(S, rec, vstep, ph)
    assert(ph[1] and ph[2], "SETTLE -> TURN when pointing away from home")
    assert(count_sev(rec, "PITOT LOST: HOLD/SYNTH ASPD, RTL ENGAGED") == 1, "exactly one engage message")
    assert(count_sev(rec, "PITOT LOST: RTL TURN") == 1, "turn message")
    local w = 0; for _, m in ipairs(rec.text) do if m:find("RTL ACTIVE", 1, true) then w = w + 1 end end
    assert(w >= 1, "periodic WARNING reminder")
end })

for _, l in ipairs(results) do print(l) end
print(string.format("GEA max |dLua-Julia|: all scenarios %.3e  T10 scenarios %.3e  (worst: %s)", GEAMAX.all, GEAMAX.t10, GEAMAX.where))
print(string.format("LUA SIL SUMMARY: %d checks, %d failed, %d runtime errors (%s)", #results, nfail, nerr, _VERSION))
os.exit(nfail == 0 and 0 or 1)
