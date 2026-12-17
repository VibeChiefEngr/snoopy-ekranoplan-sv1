include("common.jl"); include("mass.jl")
cfgs = [(:lw_design, "LW-PLA design (official CAD roll-up, 3S 1300, 12 g nose ballast)"),
        (:v4, "v4 hull (1.2 mm skin, H1-H5 re-split) at LW density, rest as design"),
        (:optB, "DfAM Option B on the design (panels 0.8, rigid 1.0, +14 joints)"),
        (:v4_optB, "v4 hull + Option B for wings/tail/floats/fin (likely final flight set)"),
        (:v4_wingB, "v4 hull + 0.8 mm wing panels only (+135 g in the wings), tail/fin/floats as design"),
        (:v4_hyper, "v4 hull printed in Hyper PLA (fit-check only, not for flight)")]
mkpath(joinpath(ROOT, "outputs"))
open(joinpath(ROOT, "outputs", "mass_cg_rollup.csv"), "w") do io
    println(io, "config,mass_g,x_cg_mm,pct_MAC,z_cg_mm,Ixx_kgm2,Iyy_kgm2,Izz_kgm2,Ixz_kgm2,ky_over_L,kx_over_b,ballast_g_to_45pctMAC,battery_shift_mm_to_45pctMAC,ballast_g_to_46,ballast_g_to_50,ballast_g_to_44")
    for (c, desc) in cfgs
        rows = config_rows(c); mp = massprops(rows)
        bl = ballast_for(rows, x_of_pct(0.45))
        L = 1.1505; ky = sqrt(mp.Iyy / mp.m) / L; kx = sqrt(mp.Ixx / mp.m) / SPAN
        @printf("%-9s %7.1f g  CG x=%6.1f mm (%.1f%% MAC) z=%5.1f mm  Ixx=%.4f Iyy=%.4f Izz=%.4f kgm2 ky/L=%.3f kx/b=%.3f | ballast->45%%: %+.1f g or battery %+.1f mm\n",
                string(c), mp.m * 1000, mp.x * 1000, 100pct_mac(mp.x), mp.z * 1000, mp.Ixx, mp.Iyy, mp.Izz, ky, kx, bl.m_ballast * 1000, bl.dx_batt * 1000)
        b46 = ballast_for(rows, x_of_pct(0.46)).m_ballast * 1000; b50 = ballast_for(rows, x_of_pct(0.50)).m_ballast * 1000; b44 = ballast_for(rows, x_of_pct(0.44)).m_ballast * 1000
        @printf(io, "%s,%.1f,%.1f,%.2f,%.1f,%.5f,%.5f,%.5f,%.5f,%.3f,%.3f,%.1f,%.1f,%.1f,%.1f,%.1f\n", c, mp.m * 1000, mp.x * 1000, 100pct_mac(mp.x), mp.z * 1000, mp.Ixx, mp.Iyy, mp.Izz, mp.Ixz, ky, kx, bl.m_ballast * 1000, bl.dx_batt * 1000, b46, b50, b44)
    end
end
println()
for (c, _) in cfgs[1:2]
    println(c, " groups (g): ", [(k, round(v * 1000, digits=1)) for (k, v) in group_breakdown(config_rows(c))])
end
