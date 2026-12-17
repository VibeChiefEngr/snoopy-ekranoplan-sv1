"""Harness polylines (aircraft mm: x aft from bow, y + port, z up). Built from the v6.4 component positions;
wire ids follow reports/wire_table_v6_2026-12-05.csv (C2 new). Routes are design intent, not clash-checked solids."""
# id: (label, rail colour key, bundle diameter mm, [points], dashed)
TAIL = [(940, -2, 30), (948, -2, 115), (958, -2, 170), (1005, -2, 205), (1062, -2, 262), (1068, -2, 292), (1060, -2, 306), (993, 0, 311)]
ROUTES = {
 'P1': ('pack XT60 -> PAB IN, 12 AWG', 'vbat', 4.5, [(294, 0, 35), (291, 0, 48), (286, 0, 55)], False),
 'P2': ('PAB OUT -> ESC pads, 12 AWG', 'vbat', 4.5, [(276, 11, 56), (284, 22, 44), (282, 20, 30)], False),
 'P7': ('PAB OUT -> servo BEC, 20 AWG', 'vbat', 2.2, [(286, 8, 58), (300, 24, 58), (350, 30, 54), (355, 34, 52)], False),
 'P3': ('ESC M1 -> EDF-L, 18 AWG x3', 'phase', 3.6, [(250, 12, 30), (228, 16, 55), (200, 19, 74)], False),
 'P4': ('ESC M2 -> EDF-R, 18 AWG x3', 'phase', 3.6, [(250, -12, 30), (228, -16, 55), (200, -19, 74)], False),
 'P5P6': ('ESC M3/M4 -> contra nacelle, 2 x 3 x 20 AWG twisted, 1.05 m', 'phase', 5.0,
          [(288, -14, 28), (291, -20, 46), (310, -36, 47), (455, -36, 47), (690, -38, 40), (805, -36, 30)] + TAIL, False),
 'B1': ('BEC 5 V -> servo bus tap, 22 AWG', 'servo', 1.8, [(365, 38, 52), (455, 38, 34), (690, 38, 34), (770, 22, 45)], False),
 'S2': ('FC PWM -> aileron + flap servos, 28 AWG pairs', 'sig', 1.6, [(285, 10, 41), (300, 34, 36), (455, 36, 36), (690, 34, 40), (690, 32, 66), (740, -17, 64)], False),
 'S3S4B2': ('FC PWM + 5 V -> rudder + elevator servos (S3, S4, B2)', 'servo', 2.4,
            [(690, 36, 38), (805, 36, 32), (940, 3, 32), (948, 3, 115), (975, 3, 140), (958, 3, 170), (1000, 3, 205), (1080, 2, 235), (1093, -5, 240)], False),
 'S5': ('FC GPS port -> splice -> GPS, JST-GH 6p', 'fc5', 1.8, [(280, 5, 45), (296, 26, 62), (330, 30, 95), (416, 0, 108)], False),
 'S6': ('FC RC -> RP1 (CRSF), 4p', 'fc5', 1.4, [(270, -18, 45), (290, -30, 45), (298, -36, 45)], False),
 'I1': ('I2C trunk splice -> ToF, 30 AWG twisted', 'v33', 1.4, [(296, 26, 62), (301, 0, 62), (303, -27, 60), (455, -34, 44), (600, -36, 30), (636, -40, 8)], False),
 'I2': ('I2C ToF -> wing-root J2 -> AS5600 wand, 30 AWG', 'v33', 1.4, [(636, -36, 8), (645, 0, 22), (655, 38, 28), (665, 60, 12), (700, 300, 10), (735, 470, 8), (740, 500, 10), (745, 520, 16), (745, 537, 18)], False),
 'I3': ('PAB INA238 I2C -> splice', 'v33', 1.2, [(286, 5, 60), (296, 26, 62)], False),
 'C2': ('PAB 5.2 V -> RunCam Thumb (NEW), 26 AWG', 'v52', 1.4, [(258, 0, 61), (252, 0, 110), (245, 0, 134)], False),
 'PITOT': ('reserved pitot path (not fitted)', 'v33', 1.2, [(0, 0, 71), (42, 0, 71), (60, 0, 86), (120, 0, 100), (240, 0, 100), (296, 26, 62)], True),
}
COL = dict(vbat='#d62728', phase='#8c1a1a', servo='#9b59b6', sig='#7f8c8d', fc5='#1f77b4', v33='#2ca02c', v52='#ff7f0e')
