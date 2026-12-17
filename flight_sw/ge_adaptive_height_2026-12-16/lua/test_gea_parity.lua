-- Replays the SV1 golden vectors through the ArduPilot Lua module (pure functions, no ArduPilot needed).
-- usage: lua lua/test_gea_parity.lua   (Lua 5.4; exit 1 on any mismatch > 1e-9)
local HERE = (arg[0]:match("^(.*)/[^/]*$") or ".")
local mod = dofile(HERE .. "/snoopy_gea_sv1.lua"); local G, C = mod.GEA, mod.CONFIG
local function readcsv(p)
    local f = assert(io.open(p)); local hdr, rows, first = {}, {}, true
    for line in f:lines() do
        local fl = {}; for x in (line .. ","):gmatch("([^,]*),") do fl[#fl + 1] = x end
        if first then hdr = fl; first = false else local r = {}; for i, k in ipairs(hdr) do r[k] = (fl[i] == "nan") and 0 / 0 or tonumber(fl[i]) end; rows[#rows + 1] = r end
    end
    f:close(); return rows
end
local function d(a, b) if a ~= a and b ~= b then return 0 end; if a ~= a or b ~= b then return math.huge end; return math.abs(a - b) end
local function lin(xs, ys, x)
    if x <= xs[1] then return ys[1] end; if x >= xs[#xs] then return ys[#ys] end
    for i = 1, #xs - 1 do if x < xs[i + 1] then local w = (x - xs[i]) / (xs[i + 1] - xs[i]); return ys[i] * (1 - w) + ys[i + 1] * w end end
    return ys[#ys]
end
local TOL, nfail, worst = 1e-9, 0, 0
local GD = HERE .. "/../golden/"
for _, sc in ipairs({ "t10_seastate", "t10_lgust_low" }) do
    local R = readcsv(GD .. "SV1_gea_est_" .. sc .. ".csv"); local E = G.est_new(C.ES, R[1].x, R[1].y1); local m = 0
    for i = 2, #R do local q = R[i]
        if q.kind == 1 then local rm = G.innov_filter(E, q.x); local c, s = G.wave_update(E, rm); m = math.max(m, d(rm, q.y1), d(c, q.y2), d(s, q.y3))
        else local g, s = G.gust_update(E, q.x); m = math.max(m, d(g, q.y1), d(s, q.y2)) end
    end
    worst = math.max(worst, m); if m > TOL then nfail = nfail + 1 end
    print(string.format("%-24s%s  samples %d  max |d| %.3e", "est:" .. sc, m <= TOL and "PASS" or "FAIL", #R - 1, m))
end
for _, sc in ipairs({ "t10_seastate", "t10_tofdrop", "t10_tofbias", "t10_pitotdrop", "t10_speedstep", "t10_lgust_low" }) do
    local R = readcsv(GD .. "SV1_" .. sc .. ".csv"); local H = G.hrm_new(); local vcs = 0 / 0; local m = 0
    for _, r in ipairs(R) do
        local B = { phi = r.phi, v = r.v_est, tof_ok = r.tof_ok == 1, imu_ok = r.imu_ok == 1, synth = r.synth == 1, pl_latched = r.pl_latched == 1,
                    n_reseed = r.n_tof_reseed, rej_rate = r.tof_rej_rate, wave = r.wave_amp_est, gust = r.gust_u_rms }
        local FD = { low_ok = r.low_ok == 1, pcut = r.pcut == 1 }
        local cruise = r.mode == 4
        if cruise or r.mode == 5 then G.hrm_step(H, B, FD, cruise, r.tph, C.K, (C.K.HRM_ENABLE or 0) > 0.5, r.h_cmd, r.t, r.dt) end
        local pit_ok = not (r.synth == 1 or r.pitot_lost == 1 or r.pl_latched == 1) and r.tph == 0 and cruise
        local vref; _, vcs, vref = G.shm_vcmd(vcs, C.K, r.v_cmd, pit_ok, cruise, r.dt)
        local href = (r.hauth == 1) and r.h_ref or r.h_est
        local de = G.shm_de_ff(C.VT, lin, C.K, href, r.v_est, (r.hauth == 1) and vref or 0 / 0)
        m = math.max(m, d(H.dh, r.hrm_dh), d(H.dhd, r.hrm_dhd), d(H.on and 1 or 0, r.hrm_on), d(H.reason, r.hrm_reason), d(H.floor, r.hrm_floor), d(vref, r.v_ref), d(de, r.de_ff))
    end
    worst = math.max(worst, m); if m > TOL then nfail = nfail + 1 end
    print(string.format("%-24s%s  frames %d  max |d| %.3e", sc, m <= TOL and "PASS" or "FAIL", #R, m))
end
print(string.format("SV1 Lua module vs golden: %s  max |d| = %.3e", nfail == 0 and "PASS" or "FAIL", worst))
os.exit(nfail == 0 and 0 or 1)
