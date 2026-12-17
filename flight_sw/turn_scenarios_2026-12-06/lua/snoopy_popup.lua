--[[
  snoopy_popup.lua  --  Project Snoopy (1:40 printed A-90 ekranoplan), ArduPlane 4.5 / 4.6 scripting

  1) Bank-by-height limiter (always on when SGT_ENABLE=1)
     The tip floats sit 0.534 m out and 22 mm below the wing, so bank is limited by height:
        phi_max = asin((h + SGT_LIM_A) / SGT_LIM_R) - SGT_LIM_OFF      (h = wing-bottom height, m)
     defaults 0.041 / 0.544 / 10.8 deg = 30 mm float margin incl. 4 deg pitch allowance.
     In the normal flight modes the script writes ROLL_LIMIT_DEG (LIM_ROLL_CD on older firmware)
     with param:set (RAM only, never saved), so FBWA/FBWB/CRUISE cannot bank the float into the water.

  2) Script control on a 3-position switch (RCx_OPTION = 300, Scripting1)
       LOW  : pilot flies the normal mode, limiter only
       MID  : ground-effect height hold (cruise height SGT_H_CRUISE, speed SGT_V_CRUISE, heading hold)
       HIGH : (edge) run one "seagull" pop-up turn: ACCEL -> CLIMB -> TURN -> ROLLOUT -> DESCEND -> back to MID hold
     Moving the switch to LOW at any time hands control straight back to the pilot.
     Aborts (low speed, rangefinder lost, excessive sink, float clearance) level the wings, go full
     throttle and climb to SGT_ABT_H, then descend back to cruise height.
     Uses vehicle:nav_scripting_enable(mode) + set_target_throttle_rate_rpy (rate-level control through
     ArduPilot's own roll/pitch/yaw rate controllers), which works in FBWA/FBWB/CRUISE/STABILIZE/ACRO/LOITER/CIRCLE.

  Height: rangefinder instance SGT_RF_TOF (ToF, downward) corrected for bank and pitch and for its body offset;
  rangefinder instance SGT_RF_WAND (wand) used below SGT_WAND_MAX. Lower-float clearance is computed from the
  float geometry (SGT_FLT_X/Y/Z, body FRD from the CG).

  3) Bow EDFs, on SERVOx_FUNCTION 94 (port) / 95 (starboard) = Script1/Script2 outputs:
       SGT_EDF_BST  % both fans during ACCEL + CLIMB (pull-up burst)
       SGT_EDF_YAW  %/(deg/s) differential thrust from the yaw-rate command (yaw aid / rudder backup)
     Fans are forced off whenever the switch is LOW or the vehicle is disarmed.
  4) SGT_SKID=1: switch HIGH does a flat wings-level skid turn in GE (SGT_SKID_HDG at SGT_SKID_R deg/s) instead.

  5) GENTLE TURN (SGG_ON=1): one switch edge flies a gentle height-scheduled turn instead of the pop-up:
       a small rise to SGG_H (5-15 cm above the 85 mm cruise), bank <= phi_max(h - SGG_MARG) (extra float margin),
       optional rudder skid assist (SGG_RSK deg/s), aileron roll-cancel (SGG_AIL) and throttle FF (SGG_THR) for sideslip drag,
       then roll out and settle back to cruise height. Float-gap abort and "no valid rangefinder = no added bank" still apply.
     Slant-range tilt correction h = range*cos(roll)*cos(pitch) (minus the sensor lever arm) is in update_height().
     Wave-adaptive turn height stub: SGG_WAVE=1 adds SGG_WAVE_K * Hs to the turn height, Hs = 4 x RMS of the
     rangefinder height over the last SGG_WAVE_T s (default OFF; the RMS also contains our own heave, so validate over real water).
  RUDDER (found in this work): in ArduPlane 4.5 nav_scripting_enable() never sets run_yaw_rate_controller, so the stock yaw-rate
     loop stays off and the rudder sits at trim under script control. The script calls vehicle:set_rudder_offset(0, true) every
     loop (SGG_RUDFIX=1) to run it. Needs YAW_RATE_ENABLE=1 and ACRO_YAW_RATE>0 as well.
  RULE: pop-up mode = bank-only, rudder only for coordination (sideslip ~0); never rudder skid assist in the pop-up (SGG_RSK=0; a live yaw loop
     with the it7 pop-up sideslipped 15 deg and struck, SITL 'tsc5b'); until re-tuned fly the pop-up with SGG_RUDFIX=0. Everyday turn: gentle 20 deg @ 0.27 m.
  REQUIRED: ACRO_YAW_RATE > 0 (e.g. 60). ArduPlane clamps scripted yaw-rate targets to +-ACRO_YAW_RATE;
  with the default 0 the rudder never moves under script control. YAW_RATE_ENABLE = 1.
--]]

local PARAM_TABLE_KEY = 72
local PARAM_TABLE_PREFIX = "SGT_"
local UPDATE_MS = 20                     -- 50 Hz

-- ---------------------------------------------------------------- parameters
assert(param:add_table(PARAM_TABLE_KEY, PARAM_TABLE_PREFIX, 63), "SGT: could not add param table")
local function bind_add_param(name, idx, default_value)
    assert(param:add_param(PARAM_TABLE_KEY, idx, name, default_value), "SGT: could not add " .. name)
    return Parameter(PARAM_TABLE_PREFIX .. name)
end
assert(param:add_table(73, "SGG_", 20), "SGG: could not add param table")
local function bind_add_param2(name, idx, default_value)
    assert(param:add_param(73, idx, name, default_value), "SGG: could not add " .. name)
    return Parameter("SGG_" .. name)
end
-- all tunables live in one table (keeps the update() closure under Lua's 60-upvalue limit)
local P = {}
P.ENABLE   = bind_add_param("ENABLE",    1, 1)
P.H_CRUISE = bind_add_param("H_CRUISE",  2, 0.085)  -- m, GE cruise wing-bottom height (it7: 85 mm; 73 mm = h/c 0.3 left too little re-entry margin)
P.H_TURN   = bind_add_param("H_TURN",    3, 0.80)   -- m, pop-up height
P.V_CRUISE = bind_add_param("V_CRUISE",  4, 12.5)   -- m/s
P.V_TURN   = bind_add_param("V_TURN",    5, 14.0)   -- m/s
P.BANK     = bind_add_param("BANK",      6, 45)     -- deg, turn bank target
P.HDG_CHG  = bind_add_param("HDG_CHG",   7, 180)    -- deg, heading change per pop-up (90 or 180)
P.DIR      = bind_add_param("DIR",       8, 1)      -- +1 right turn, -1 left turn
P.LIM_A    = bind_add_param("LIM_A",     9, 0.041)  -- m
P.LIM_R    = bind_add_param("LIM_R",    10, 0.544)  -- m
P.LIM_OFF  = bind_add_param("LIM_OFF",  11, 10.8)   -- deg
P.ROLL_DEF = bind_add_param("ROLL_DEF", 12, 45)     -- deg, roll limit when high (rangefinder out of range high)
P.V_ABORT  = bind_add_param("V_ABORT",  13, 11.2)   -- m/s, abort below this (1.15 x free-air stall)
P.SINK_ABT = bind_add_param("SINK_ABT", 14, 1.2)    -- m/s, abort if sinking faster below SGT_ABT_LOW
P.RNG_TOUT = bind_add_param("RNG_TOUT", 15, 0.3)    -- s, rangefinder loss timeout
P.K_H      = bind_add_param("K_H",      16, 1.5)    -- (m/s)/m, height error -> climb rate
P.CLIMB    = bind_add_param("CLIMB",    17, 0.8)    -- m/s, max commanded climb
P.SINK     = bind_add_param("SINK",     18, 0.6)    -- m/s, max commanded sink
P.K_GAM    = bind_add_param("K_GAM",    19, 4.0)    -- flight-path error gain: pitch cmd += K_GAM/4 * (gamma_cmd - gamma), out of GE
P.I_GAM    = bind_add_param("I_GAM",    20, 0.5)    -- 1/s, flight-path error integrator
P.K_PHI    = bind_add_param("K_PHI",    21, 3.0)    -- (deg/s)/deg, bank error -> roll rate
P.RRATE    = bind_add_param("RRATE",    22, 60)     -- deg/s, max roll rate
P.THR_TRIM = bind_add_param("THR_TRIM", 23, 50)     -- %, cruise throttle feed-forward
P.K_V      = bind_add_param("K_V",      24, 10)     -- %/(m/s)
P.I_V      = bind_add_param("I_V",      25, 4)      -- %/(m/s)/s
P.K_HDG    = bind_add_param("K_HDG",    26, 0.8)    -- (deg/s)/deg heading hold via yaw rate (rudder) in GE
P.PTCH_MAX = bind_add_param("PTCH_MAX", 27, 15)     -- deg
P.PTCH_MIN = bind_add_param("PTCH_MIN", 28, -6)     -- deg
P.ACC_TOUT = bind_add_param("ACC_TOUT", 29, 3.0)    -- s, max time in ACCEL
P.RF_TOF   = bind_add_param("RF_TOF",   30, 0)      -- rangefinder instance (0-based) of the ToF
P.RF_WAND  = bind_add_param("RF_WAND",  31, 1)      -- rangefinder instance of the wand (-1 none)
P.WAND_MAX = bind_add_param("WAND_MAX", 32, 0.17)   -- m, wand valid below this
P.ABT_H    = bind_add_param("ABT_H",    33, 0.6)    -- m, abort climb target
P.ABT_LOW  = bind_add_param("ABT_LOW",  34, 0.4)    -- m, sink abort armed below this height
P.CLR_MIN  = bind_add_param("CLR_MIN",  35, 0.010)  -- m, abort if float clearance drops below this while banked
P.ROLLIN   = bind_add_param("ROLLIN",   36, 0.6)    -- start the turn when phi_max(h) >= ROLLIN x BANK
P.TOF_X    = bind_add_param("TOF_X",    37, -0.010) -- m, ToF position, body FRD from CG
P.TOF_Y    = bind_add_param("TOF_Y",    38, 0.060)
P.TOF_Z    = bind_add_param("TOF_Z",    39, 0.0805)
P.WND_X    = bind_add_param("WND_X",    40, -0.115) -- m, wand pivot
P.WND_Y    = bind_add_param("WND_Y",    41, -0.544)
P.WND_Z    = bind_add_param("WND_Z",    42, 0.0625)
P.FLT_X    = bind_add_param("FLT_X",    43, -0.138) -- m, float aft-bottom-outer corner (|y|)
P.FLT_Y    = bind_add_param("FLT_Y",    44, 0.534)
P.FLT_Z    = bind_add_param("FLT_Z",    45, 0.1023)
P.ZCG      = bind_add_param("ZCG",      46, 0.0805) -- m, CG above the wing flat bottom
P.DBG      = bind_add_param("DBG",      47, 1)      -- 1 = send named floats at 10 Hz
P.ZOOM     = bind_add_param("ZOOM",     48, 0)      -- 1 = bird-style energy trade: enter fast (V_ENTRY), zoom-climb at trim throttle
P.V_ENTRY  = bind_add_param("V_ENTRY",  49, 14.0)   -- m/s, speed to build in GE before the pull-up
P.K_TH     = bind_add_param("K_TH",     50, 3.0)    -- 1/s, pitch attitude -> pitch rate gain
P.TH_TRIM  = bind_add_param("TH_TRIM",  51, 3.5)    -- deg, pitch attitude for level flight (~ trim alpha in GE)
P.K_GAM_GE = bind_add_param("K_GAM_GE", 52, 1.5)    -- flight-path gain when h < GE_H: ground effect already gives height stiffness
P.GE_H     = bind_add_param("GE_H",     53, 0.25)   -- m, height below which the GE gains apply
-- bow EDFs on SERVOn_FUNCTION 94 (port) / 95 (starboard), driven by this script
P.EDF_BST  = bind_add_param("EDF_BST",  54, 0)      -- %, EDF burst during ACCEL + CLIMB (0 = fans off)
P.EDF_YAW  = bind_add_param("EDF_YAW",  55, 0)      -- % differential per deg/s of commanded yaw rate (0 = off)
P.SKID     = bind_add_param("SKID",     56, 0)      -- 1 = switch-high does a flat skid turn in GE instead of a pop-up
P.SKID_HDG = bind_add_param("SKID_HDG", 57, 90)     -- deg, skid-turn heading change
P.SKID_R   = bind_add_param("SKID_R",   58, 30)     -- deg/s, skid-turn yaw-rate command
P.SKID_RFF = bind_add_param("SKID_RFF", 60, 0.033)  -- rudder fraction per deg/s yaw-rate command in SKID (direct rudder drive)
P.SKID_RP  = bind_add_param("SKID_RP",  61, 0.03)   -- rudder fraction per deg/s yaw-rate error in SKID
P.RUD_CH   = bind_add_param("RUD_CH",   62, 4)      -- servo output number of the rudder (SERVOn)
P.I_H      = bind_add_param("I_H",      59, 0.1)    -- 1/s, height-error integrator (removes the steady GE-hold offset)

-- gentle-turn / wave-stub / rudder-fix parameters (second table, prefix SGG_)
P.GT_ON    = bind_add_param2("ON",       1, 0)      -- 1 = switch edge flies the gentle turn instead of the pop-up
P.GT_H     = bind_add_param2("H",        2, 0.14)   -- m, wing-bottom height during the gentle turn
P.GT_BANK  = bind_add_param2("BANK",     3, 5)      -- deg, bank target
P.GT_MARG  = bind_add_param2("MARG",     4, 0.030)  -- m, extra float margin in the bank rule while gentle (phi_max(h - MARG))
P.GT_HDG   = bind_add_param2("HDG",      5, 180)    -- deg, heading change
P.GT_RSK   = bind_add_param2("RSK",      6, 0)      -- deg/s, extra yaw rate beyond the coordinated rate (rudder skid assist; 0 = off)
P.GT_AIL   = bind_add_param2("AIL",      7, 0.3)    -- (deg/s roll rate)/(deg/s skid): aileron roll-cancel feed-forward
P.GT_THR   = bind_add_param2("THR",      8, 0.6)    -- % throttle per deg/s of skid (sideslip drag)
P.GT_RUDFIX= bind_add_param2("RUDFIX",   9, 1)      -- 1 = call vehicle:set_rudder_offset(0,true) so the yaw-rate loop runs
P.GT_WAVE  = bind_add_param2("WAVE",    10, 0)      -- 1 = wave-adaptive turn height (stub)
P.GT_WAVEK = bind_add_param2("WAVE_K",  11, 2.0)    -- turn height = SGG_H + K * Hs
P.GT_WAVET = bind_add_param2("WAVE_T",  12, 3.0)    -- s, ripple window
P.GT_ABTCLR= bind_add_param2("ABTCLR",  13, 0.010)  -- m, float-gap abort threshold while gentle
P.marg_now = 0                                       -- runtime: extra margin currently applied to the bank rule

-- ---------------------------------------------------------------- helpers
local rad, deg, sin, cos, asin = math.rad, math.deg, math.sin, math.cos, math.asin
local function clamp(x, lo, hi) if x < lo then return lo elseif x > hi then return hi end return x end
local function wrap180(a) while a > 180 do a = a - 360 end while a < -180 do a = a + 360 end return a end
-- upward height of a body point (FRD) relative to the CG
local function up_of(x, y, z, roll, pitch)
    return sin(pitch) * x - sin(roll) * cos(pitch) * y - cos(roll) * cos(pitch) * z
end

-- roll-limit parameter name differs by firmware version
local ROLL_PARAM, ROLL_SCALE = "ROLL_LIMIT_DEG", 1
if not param:get(ROLL_PARAM) then ROLL_PARAM, ROLL_SCALE = "LIM_ROLL_CD", 100 end
local roll_limit_orig = param:get(ROLL_PARAM) / ROLL_SCALE
local roll_limit_set = roll_limit_orig

local function airspeed()
    -- 4.5/4.6: airspeed_estimate(); newer firmware renamed it airspeed_EAS()
    local ok, a = pcall(function() return ahrs:airspeed_estimate() end)
    if not ok then ok, a = pcall(function() return ahrs:airspeed_EAS() end) end
    return (ok and a) or 0
end

-- ---------------------------------------------------------------- height estimate
local H = { h = nil, hcg = nil, clr = nil, valid = false, high = false, src = 0, last_ok_ms = uint32_t(0) }
local RF_GOOD, RF_HIGH, RF_LOW = 4, 3, 2
local function read_rf(inst)
    if inst < 0 then return nil, nil end
    local be = rangefinder:get_backend(inst)
    if not be then return nil, nil end
    return be:status(), be:distance()
end
local function update_height()
    local roll, pitch = ahrs:get_roll(), ahrs:get_pitch()
    local now = millis()
    local hcg_tof, hcg_wand = nil, nil
    local st, d = read_rf(math.floor(P.RF_TOF:get()))
    if st == RF_GOOD and d then
        -- slant range along body-down; vertical drop = d*cos(roll)*cos(pitch)
        local s_up = up_of(P.TOF_X:get(), P.TOF_Y:get(), P.TOF_Z:get(), roll, pitch)
        hcg_tof = d * cos(roll) * cos(pitch) - s_up
    end
    if st == RF_LOW then
        -- below the sensor's minimum range: we are (nearly) on the water. Treat as a valid, very low reading
        -- so the height loop pulls up, instead of timing out into "rangefinder lost".
        local s_up = up_of(P.TOF_X:get(), P.TOF_Y:get(), P.TOF_Z:get(), roll, pitch)
        hcg_tof = 0.0 - s_up
    end
    local tof_high = (st == RF_HIGH)
    local stw, dw = read_rf(math.floor(P.RF_WAND:get()))
    if stw == RF_GOOD and dw and dw < P.WAND_MAX:get() then
        local w_up = up_of(P.WND_X:get(), P.WND_Y:get(), P.WND_Z:get(), roll, pitch)
        hcg_wand = dw - w_up                      -- wand reads the pivot's vertical height
    end
    local hcg, src = nil, 0
    if hcg_tof and hcg_wand then hcg, src = 0.5 * (hcg_tof + hcg_wand), 3
    elseif hcg_tof then hcg, src = hcg_tof, 1
    elseif hcg_wand then hcg, src = hcg_wand, 2 end
    if hcg then
        local hn = hcg - P.ZCG:get()
        if H.valid and H.h then                    -- filtered rangefinder climb rate (EKF hdot lags at cm scale)
            local raw = (hn - H.h) / (UPDATE_MS * 0.001)
            H.hdot = (H.hdot or 0) + (clamp(raw, -5, 5) - (H.hdot or 0)) * 0.25
        else H.hdot = nil end
        H.hcg, H.h, H.valid, H.high, H.src, H.last_ok_ms = hcg, hn, true, false, src, now
        -- wave stub: ring buffer of the last WAVE_T seconds of height
        H.wb = H.wb or {}; H.wi = ((H.wi or 0) % 400) + 1; H.wb[H.wi] = hn
        local fx, fy, fz = P.FLT_X:get(), P.FLT_Y:get(), P.FLT_Z:get()
        H.clr = hcg + math.min(up_of(fx, fy, fz, roll, pitch), up_of(fx, -fy, fz, roll, pitch))
    else
        H.valid = false; H.high = tof_high; H.src = 0; H.hdot = nil
        if tof_high then H.last_ok_ms = now end    -- out of range high is a valid "we are high" state
    end
end
-- ripple RMS of the height over the last SGG_WAVE_T s (m); nil until enough samples
local function wave_rms()
    local n = math.min(#(H.wb or {}), math.floor(P.GT_WAVET:get() / (UPDATE_MS * 0.001)), 400)
    if n < 25 then return nil end
    local sum, sum2 = 0, 0
    for k = 0, n - 1 do
        local v = H.wb[((H.wi - k - 1) % 400) + 1]; sum = sum + v; sum2 = sum2 + v * v
    end
    local m = sum / n
    return math.sqrt(math.max(sum2 / n - m * m, 0))
end
local function rf_lost()
    return (millis() - H.last_ok_ms):tofloat() * 0.001 > P.RNG_TOUT:get()
end

-- bank limit from height (deg)
local function phi_max_of(h)
    local s = clamp((h + P.LIM_A:get() - P.marg_now) / P.LIM_R:get(), -1, 1)
    return clamp(deg(asin(s)) - P.LIM_OFF:get(), 0, P.ROLL_DEF:get())
end
local function phi_max_now()
    if H.valid then return phi_max_of(H.h) end
    if H.high then return P.ROLL_DEF:get() end
    return 0                                     -- unknown height: wings level
end

-- ---------------------------------------------------------------- inner loops (rate commands)
local C = { igam = 0, iv = 0 }
local function reset_integrators() C.igam = 0; C.iv = 0; C.ih = 0 end
-- target-height slew: descend fast down to 0.18 m, then ease the last 10 cm in at <= 4 cm/s so GE re-entry
-- does not undershoot into the floats (iteration 4)
local HT = { h = nil }
local function slew_h(target, dt)
    if HT.h == nil then HT.h = (H.valid and H.h) or target end
    if target >= HT.h then HT.h = target
    else
        local rate = (HT.h > 0.18) and 0.4 or 0.04
        HT.h = math.max(target, HT.h - rate * dt)
    end
    return HT.h
end
-- returns roll rate, pitch rate, yaw rate (deg/s), throttle (%)
local function control(dt, tgt)
    local roll, pitch, yaw = ahrs:get_roll(), ahrs:get_pitch(), ahrs:get_yaw()
    local vned = ahrs:get_velocity_NED()
    local V = math.max(airspeed(), 5)
    local hdot = vned and -vned:z() or 0
    if H.valid and H.hdot then hdot = 0.5 * hdot + 0.5 * H.hdot end
    -- bank (clamped by the height limiter)
    local phim = phi_max_now()
    local phi_cmd = clamp(tgt.phi, -phim, phim)
    local skid = tgt.skid or 0
    local p_cmd = clamp(P.K_PHI:get() * (phi_cmd - deg(roll)) + P.GT_AIL:get() * skid, -P.RRATE:get(), P.RRATE:get())
    -- coordinated-turn feed-forward (deg/s)
    local psidot = 9.81 * math.tan(roll) / V
    local q_ff = deg(psidot * sin(roll) * cos(pitch))
    local r_ff = deg(psidot * cos(roll) * cos(pitch))
    -- vertical: height -> climb rate -> flight path -> pitch rate
    local hdot_cmd
    if tgt.pitch then hdot_cmd = nil
    elseif H.valid then
        local eh = tgt.h - H.h
        if H.h < P.GE_H:get() then C.ih = clamp((C.ih or 0) + P.I_H:get() * eh * dt, -0.1, 0.1) end
        hdot_cmd = clamp(P.K_H:get() * eh + (C.ih or 0), -P.SINK:get(), P.CLIMB:get())
    elseif H.high then hdot_cmd = -P.SINK:get() * 0.5
    else hdot_cmd = 0 end
    local q_cmd
    if hdot_cmd then
        -- flight-path loop closed around a pitch-attitude loop: theta_cmd = trim + gamma_cmd + K_GAM/4*(gamma error) + I.
        -- (A pure gamma->q loop ignores that gamma lags theta through the short period, and overshoots into the water.)
        local gam = deg(asin(clamp(hdot / V, -1, 1)))
        local gam_cmd = deg(asin(clamp(hdot_cmd / V, -1, 1)))
        local e = gam_cmd - gam
        C.igam = clamp(C.igam + P.I_GAM:get() * e * dt, -6, 6)
        -- extra alpha for n = 1/cos(phi) in a level banked turn (and taken out again as the wings roll level)
        local bank_ff = P.TH_TRIM:get() * (1 / math.max(cos(roll), 0.5) - 1)
        local kg = (H.valid and H.h < P.GE_H:get()) and P.K_GAM_GE:get() or P.K_GAM:get()
        local th_cmd = P.TH_TRIM:get() + bank_ff + gam_cmd + 0.25 * kg * e + C.igam
        th_cmd = clamp(th_cmd, P.PTCH_MIN:get(), P.PTCH_MAX:get())
        q_cmd = P.K_TH:get() * (th_cmd - deg(pitch)) + q_ff
    else
        q_cmd = P.K_TH:get() * (tgt.pitch - deg(pitch)) + q_ff
    end
    q_cmd = clamp(q_cmd, -20, 20)
    -- pitch attitude guard
    local pd = deg(pitch)
    if pd > P.PTCH_MAX:get() then q_cmd = math.min(q_cmd, 2.0 * (P.PTCH_MAX:get() - pd)) end
    if pd < P.PTCH_MIN:get() then q_cmd = math.max(q_cmd, 2.0 * (P.PTCH_MIN:get() - pd)) end
    -- yaw: coordinated-turn rate plus (in GE) a heading hold on the rudder
    local r_cmd = r_ff + skid
    if tgt.hdg then r_cmd = r_cmd + clamp(P.K_HDG:get() * wrap180(tgt.hdg - deg(yaw)), -8, 8) end
    -- speed -> throttle
    local ev = tgt.v - V
    C.iv = clamp(C.iv + P.I_V:get() * ev * dt, -30, 40)
    local thr = clamp(P.THR_TRIM:get() + P.K_V:get() * ev + C.iv, 0, 100)
    thr = clamp(thr + P.GT_THR:get() * math.abs(skid), 0, 100)
    if tgt.thr then thr = tgt.thr end
    return p_cmd, q_cmd, r_cmd, thr, phim, hdot, V
end

-- ---------------------------------------------------------------- state machine
local ST = { OFF = 0, HOLD = 1, ACCEL = 2, CLIMB = 3, TURN = 4, ROLLOUT = 5, DESCEND = 6, ABORT = 7, SKID = 8 }
local NAMES = { [0] = "OFF", "HOLD", "ACCEL", "CLIMB", "TURN", "ROLLOUT", "DESCEND", "ABORT", "SKID" }
-- EDF outputs (pwm 1000 = off). Port fan more than starboard yaws the nose to starboard.
local function set_edf(l_pct, r_pct)
    SRV_Channels:set_output_pwm(94, math.floor(1000 + 10 * clamp(l_pct, 0, 100)))
    SRV_Channels:set_output_pwm(95, math.floor(1000 + 10 * clamp(r_pct, 0, 100)))
end
local S = { gentle = false, gt_h = 0.14, st = ST.OFF, t0 = 0, hdg_ref = 0, hdg_start = 0, turned = 0, yaw_prev = 0, settle = 0, sw_prev = 0, mode = -1 }
local function set_state(st, why)
    if st ~= S.st then
        gcs:send_text(6, string.format("SGT: %s -> %s%s", NAMES[S.st], NAMES[st], why and (" (" .. why .. ")") or ""))
        S.st = st; S.t0 = millis():tofloat() * 0.001
    end
end
local function t_in_state() return millis():tofloat() * 0.001 - S.t0 end

local function set_roll_limit(v)
    if math.abs(v - roll_limit_set) > 0.5 then
        param:set(ROLL_PARAM, math.max(v, 1) * ROLL_SCALE)    -- RAM only, not saved
        roll_limit_set = v
    end
end

local sw_chan = rc:find_channel_for_option(300)
local last_dbg = 0
local function update()
    if P.ENABLE:get() < 1 then
        if roll_limit_set ~= roll_limit_orig then param:set(ROLL_PARAM, roll_limit_orig * ROLL_SCALE); roll_limit_set = roll_limit_orig end
        return update, 500
    end
    if not sw_chan then sw_chan = rc:find_channel_for_option(300) end
    update_height()
    local dt = UPDATE_MS * 0.001
    local sw = sw_chan and sw_chan:get_aux_switch_pos() or 0
    local armed = arming:is_armed()

    -- the limiter for the native flight modes
    set_roll_limit(math.min(phi_max_now(), roll_limit_orig))

    if not armed or sw == 0 then
        if S.st ~= ST.OFF then vehicle:nav_scripting_enable(255); set_state(ST.OFF, "pilot") end
        set_edf(0, 0)
        S.sw_prev = sw
        return update, UPDATE_MS
    end
    local yaw_d = deg(ahrs:get_yaw())
    -- entering script control
    if S.st == ST.OFF then
        S.mode = vehicle:get_mode()
        if not vehicle:nav_scripting_enable(S.mode) then
            gcs:send_text(4, "SGT: mode does not allow script control"); S.sw_prev = sw; return update, 200
        end
        reset_integrators(); HT.h = nil; S.hdg_ref = yaw_d; set_state(ST.HOLD, "switch")
    end
    if vehicle:get_mode() ~= S.mode then vehicle:nav_scripting_enable(255); set_state(ST.OFF, "mode change"); return update, UPDATE_MS end
    -- trigger a pop-up on the switch going to HIGH
    if sw == 2 and S.sw_prev ~= 2 and (S.st == ST.HOLD or (S.st == ST.DESCEND and H.valid and H.h < 0.2)) then
        S.hdg_start = yaw_d; S.turned = 0; S.yaw_prev = yaw_d
        S.gentle = false
        if P.SKID:get() > 0 then set_state(ST.SKID, "switch high")
        elseif P.GT_ON:get() > 0 then
            S.gentle = true; S.gt_h = P.GT_H:get()
            if P.GT_WAVE:get() > 0 then
                local rms = wave_rms()
                if rms then S.gt_h = S.gt_h + P.GT_WAVEK:get() * 4 * rms end    -- Hs ~ 4 x RMS
            end
            set_state(ST.CLIMB, "gentle turn")
        else set_state(ST.ACCEL, "switch high") end
    end
    S.sw_prev = sw
    -- heading change bookkeeping
    local dyaw = wrap180(yaw_d - S.yaw_prev); S.yaw_prev = yaw_d
    if (S.st >= ST.ACCEL and S.st <= ST.ROLLOUT) or S.st == ST.SKID then S.turned = S.turned + dyaw * P.DIR:get() end

    local V = airspeed()
    local vned = ahrs:get_velocity_NED(); local hdot = vned and -vned:z() or 0
    local hc, ht, vc, vt = P.H_CRUISE:get(), P.H_TURN:get(), P.V_CRUISE:get(), P.V_TURN:get()
    local bank = P.BANK:get() * P.DIR:get()
    local hdg_chg = P.HDG_CHG:get()
    local skid_t = nil
    P.marg_now = 0
    if S.gentle then
        ht = S.gt_h; vt = vc; hdg_chg = P.GT_HDG:get(); bank = P.GT_BANK:get() * P.DIR:get()
        if S.st == ST.CLIMB or S.st == ST.TURN then P.marg_now = P.GT_MARG:get() end
        if S.st == ST.TURN and P.GT_RSK:get() ~= 0 then skid_t = P.GT_RSK:get() * P.DIR:get() end
    end
    -- aborts
    if S.st >= ST.ACCEL and S.st <= ST.DESCEND then
        local why = nil
        if S.st ~= ST.ACCEL and S.st ~= ST.DESCEND and V < P.V_ABORT:get() then why = "low speed" end
        if (not H.valid) and (not H.high) and rf_lost() then why = "rangefinder lost" end
        if H.valid and H.h < P.ABT_LOW:get() and hdot < -P.SINK_ABT:get() then why = "sink" end
        if H.valid and H.clr and H.clr < (S.gentle and P.GT_ABTCLR:get() or P.CLR_MIN:get()) and math.abs(deg(ahrs:get_roll())) > 3 then why = "float clearance" end
        if why then reset_integrators(); set_state(ST.ABORT, why) end
    end

    local tgt = { h = hc, v = vc, phi = 0, hdg = S.hdg_ref }
    if S.st == ST.HOLD then
        tgt = { h = hc, v = vc, phi = 0, hdg = S.hdg_ref }
    elseif S.st == ST.ACCEL then
        local ve = math.max(P.V_ENTRY:get(), vt)
        tgt = { h = hc + 0.02, v = ve, phi = 0, hdg = S.hdg_start }   -- +20 mm: thrust step pitches the nose down (it5)
        if V >= ve - 0.3 or t_in_state() > P.ACC_TOUT:get() then set_state(ST.CLIMB) end
    elseif S.st == ST.CLIMB then
        tgt = { h = ht, v = vt, phi = 0, hdg = S.hdg_start }
        if S.gentle then
            if H.valid and phi_max_of(H.h) >= P.ROLLIN:get() * math.abs(bank) then set_state(ST.TURN) end
        else
            if P.ZOOM:get() > 0 then tgt.thr = P.THR_TRIM:get()   -- trade speed for height, like a gull/albatross pull-up
            elseif V < vt then tgt.thr = 100 end
            if H.high or (H.valid and phi_max_of(H.h) >= P.ROLLIN:get() * P.BANK:get()) then set_state(ST.TURN) end
        end
    elseif S.st == ST.TURN then
        tgt = { h = ht, v = vt, phi = bank, skid = skid_t }
        local psidot = deg(9.81 * math.tan(math.abs(ahrs:get_roll())) / math.max(V, 5))
        local lead = psidot * (math.abs(deg(ahrs:get_roll())) / P.RRATE:get()) * 0.5 + 2
        if S.turned >= hdg_chg - lead then set_state(ST.ROLLOUT) end
    elseif S.st == ST.ROLLOUT then
        tgt = { h = ht, v = vt, phi = 0 }
        if math.abs(deg(ahrs:get_roll())) < 3 then
            S.hdg_ref = wrap180(S.hdg_start + P.DIR:get() * hdg_chg); reset_integrators(); set_state(ST.DESCEND)
        end
    elseif S.st == ST.DESCEND then
        tgt = { h = hc, v = vc, phi = 0, hdg = S.hdg_ref }
        if H.valid and math.abs(H.h - hc) < 0.03 then S.settle = S.settle + dt else S.settle = 0 end
        if S.settle > 0.5 then set_state(ST.HOLD, "back in GE") end
    elseif S.st == ST.SKID then
        -- flat skid turn in GE: wings held level (the limiter allows ~1 deg here), yaw by rudder (+ differential EDF)
        tgt = { h = hc, v = vc, phi = 0, yaw_rate = P.SKID_R:get() * P.DIR:get() }
        if S.turned >= P.SKID_HDG:get() - 3 then
            S.hdg_ref = wrap180(S.hdg_start + P.DIR:get() * P.SKID_HDG:get()); set_state(ST.HOLD, "skid done")
        end
    elseif S.st == ST.ABORT then
        tgt = { h = P.ABT_H:get(), v = vc, phi = 0, thr = 100 }
        if H.valid and H.h < 0.25 then tgt.pitch = 8 end
        if (H.high or (H.valid and H.h > P.ABT_H:get() - 0.1)) and V >= vc then
            S.hdg_ref = yaw_d; set_state(ST.DESCEND, "abort recovered")
        end
    end

    if tgt.h then tgt.h = slew_h(tgt.h, dt) end
    local p, q, r, thr, phim, _, Vf = control(dt, tgt)
    if tgt.yaw_rate then r = tgt.yaw_rate end
    -- EDFs: burst while building speed and pulling up; optional differential as a yaw aid / rudder backup
    local base = (S.st == ST.ACCEL or S.st == ST.CLIMB) and P.EDF_BST:get() or 0
    local diff = P.EDF_YAW:get() * r
    set_edf(base + diff, base - diff)
    vehicle:set_target_throttle_rate_rpy(thr, p, q, r)
    if P.GT_RUDFIX:get() > 0 then vehicle:set_rudder_offset(0, true) end   -- run the stock yaw-rate loop (4.5 leaves it off)
    if S.st == ST.SKID then
        -- flat skid: drive the rudder directly (FF + P on yaw rate); the stock nav-scripting yaw path stayed at 0 in 4.5 SITL
        local gz = ahrs:get_gyro(); local rm = gz and deg(gz:z()) or 0
        local rud = clamp(P.SKID_RFF:get() * r + P.SKID_RP:get() * (r - rm), -1, 1)
        SRV_Channels:set_output_pwm_chan_timeout(math.floor(P.RUD_CH:get()) - 1, math.floor(1500 + 400 * rud), 100)
    end

    -- logging
    logger:write('SGT', 'St,H,Clr,PhiM,V,Thr,Turn,Src', 'Bfffffff', S.st, H.h or -1, H.clr or -1, phim, Vf, thr, S.turned, H.src)
    local now = millis():tofloat() * 0.001
    if P.DBG:get() > 0 and now - last_dbg > 0.1 then
        last_dbg = now
        gcs:send_named_float('SGT_ST', S.st); gcs:send_named_float('SGT_H', H.h or -1)
        gcs:send_named_float('SGT_CLR', H.clr or -1); gcs:send_named_float('SGT_PHIM', phim)
        gcs:send_named_float('SGT_TURN', S.turned)
    end
    return update, UPDATE_MS
end

local function protected_wrapper()
    local ok, err = pcall(update)
    if not ok then
        gcs:send_text(0, "SGT: internal error: " .. tostring(err))
        vehicle:nav_scripting_enable(255)
        param:set(ROLL_PARAM, math.min(roll_limit_orig, 5) * ROLL_SCALE)    -- fail safe: small bank only
        return protected_wrapper, 1000
    end
    return protected_wrapper, UPDATE_MS
end

gcs:send_text(6, string.format("SGT: Snoopy pop-up/limiter loaded (%s)", ROLL_PARAM))
return protected_wrapper, 1000
