# Project Snoopy 1:40 semi-scale A-90 - independent CG / longitudinal stability check (Julia).
# Units: SI (m, kg, s, N, rad) inside the code; inputs in mm / g are converted on load.
# Frame: x aft from the bow tip, y port, z up; z = 0 is the flat wing bottom (CAD datum). Moments: +M_y = nose up.
using LinearAlgebra, Printf, TOML, Statistics, DelimitedFiles

const ROOT = dirname(@__DIR__)
const RHO = 1.225          # kg/m3, sea level 15 C
const G0 = 9.80665         # m/s2
const D2R = pi / 180

geom = TOML.parsefile(joinpath(ROOT, "inputs", "geometry.toml"))
const W_ = geom["wing"]; const T_ = geom["tail"]; const FIN_ = geom["fin"]; const NAC_ = geom["nacelle"]
const FLT_ = geom["float"]; const HULL_ = geom["hull"]; const HS_ = geom["hull_sections"]

# ---------------- wing planform (m) ----------------
const SPAN  = W_["span"] / 1000
const SEMI  = SPAN / 2
const CR    = W_["cr"] / 1000
const CT    = W_["ct"] / 1000
const XLE_R = W_["x_le_root"] / 1000
const TANLE = tan(W_["le_sweep_deg"] * D2R)
const SREF  = SPAN * (CR + CT) / 2              # trapezoid through the hull, same convention as CAD (0.24896 m2)
const MAC   = W_["mac"] / 1000
const XMAC_LE = W_["x_mac_le"] / 1000
const XAC_W = XMAC_LE + 0.25 * MAC
const XTE_MAC = XMAC_LE + MAC                     # trailing edge of the MAC (height reference point, z = 0 datum)
const AR_W  = SPAN^2 / SREF
wing_chord(y) = CR + (CT - CR) * abs(y) / SEMI
wing_xle(y)   = XLE_R + TANLE * abs(y)

# ---------------- tailplane (T-tail), 45 deg LE sweep, NACA 0010, incidence -4 deg about root quarter chord ---
const TB   = T_["b"] / 1000
const TSEMI = TB / 2
const TCR  = T_["cr"] / 1000
const TCT  = T_["ct"] / 1000
const TXLE = T_["x_le"] / 1000
const TZ   = T_["z"] / 1000
const TANT = tan(T_["sweep_deg"] * D2R)
const TINC = T_["incidence_deg"]                  # deg, + = LE up
const ST   = TB * (TCR + TCT) / 2
const AR_T = TB^2 / ST
tail_chord(y) = TCR + (TCT - TCR) * abs(y) / TSEMI
tail_xle(y)   = TXLE + TANT * abs(y)
const TMAC = (2 / 3) * (TCR + TCT - TCR * TCT / (TCR + TCT))
const TYMAC = (TB / 6) * (TCR + 2TCT) / (TCR + TCT)
const XAC_T = TXLE + TANT * TYMAC + 0.25 * TMAC
const LT = XAC_T - XAC_W                          # wing AC -> tail AC (0.6925 m)
const VH = ST * LT / (SREF * MAC)

# ---------------- other geometry used by the checks ----------------
const ZT_NAC = NAC_["axis_z"] / 1000              # thrust line z above datum (0.311 m)
const FLT_ZB = FLT_["zb"] / 1000                  # float bottom z (-0.02175 m)
const FLT_X0 = FLT_["x0"] / 1000; const FLT_X1 = FLT_["x1"] / 1000
const HULL_X  = HS_["x"] ./ 1000
const HULL_W  = HS_["width"] ./ 1000
const HULL_ZB = HS_["z_bottom"] ./ 1000
const HULL_A  = HS_["area_mm2"] ./ 1e6

function chk()
    @printf("S=%.5f m2 b=%.4f m AR=%.3f MAC=%.5f m xMACLE=%.4f xAC_w=%.4f\n", SREF, SPAN, AR_W, MAC, XMAC_LE, XAC_W)
    @printf("St=%.5f m2 bt=%.4f ARt=%.3f tailMAC=%.4f xAC_t=%.4f lt=%.4f VH=%.3f\n", ST, TB, AR_T, TMAC, XAC_T, LT, VH)
end
