"""make_phase4_pdf.py - phase4_summary.pdf: cameras, perception, airspeed, links, tiers, adaptive-height demo."""
import csv, os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
D = os.path.join(os.path.dirname(__file__), '..')
ss = getSampleStyleSheet(); small = ss['BodyText'].clone('s', fontSize=7, leading=8.5)
body = ss['BodyText'].clone('b', fontSize=8.8, leading=10.8, spaceBefore=1, spaceAfter=2)
def rows(f): return list(csv.DictReader(open(os.path.join(D, 'data', f))))
def tbl(data, widths, fs=7):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), fs), ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                           ('GRID', (0, 0), (-1, -1), 0.25, colors.grey), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    return t
P = lambda t: Paragraph(t, body)
st = [Paragraph('Orlyonok 1:30 - cameras, perception, airspeed and links (calm ponds and bays)', ss['Title'])]
for t in [
 '<b>Scope: crawl, walk, run.</b> Flights are over ponds and bays with almost no waves, so this build is for calm water. Rough water, wave-estimating video and adaptive cruise height on by default are the later run phase.',
 '<b>Vision-first.</b> Lidar is out of the BOM (core BOM now n/a, was n/a,614). The forward camera handles shoreline, obstacles and the wind-ripple patches that arrive seconds before a gust. It cannot measure 50 mm of height over glassy water, so the height reference is a MaxBotix MB7040 sonar on the top of the T-tail fin (about 0.4 m above the water, clear of its 20 cm blind zone, 1 cm resolution) plus the twin. Airspeed gives about +14 mm of height per +1 m/s as feedforward. The barometer is for slow drift only. A radar altimeter was dropped: the NRA24 listing shows a 0.5 m minimum range and 95 g at 12 V.',
 '<b>Honest gap.</b> Nothing cheap measures 50 mm directly. The first flights should run at 60-70 mm with the sonar logged, then refit the twin from the logs.',
 '<b>Tiers.</b> Crawl: tail RunCam Thumb 2, Matek ASPD-4525 pitot, RadioMaster Pocket ELRS (+n/a, +30 g). Walk: bow Thumb 2, Raspberry Pi 5 with a Pi Camera 3 for forward vision (+n/a, +101 g). Run (later): OAK-D Lite, DJI O4 FPV, DroneCAN airspeed (+n/a).',
 '<b>Control.</b> Manual flying uses ELRS into the RP1 receiver. Missions and telemetry go through a SiK 915 MHz pair to QGroundControl or Mission Planner. Text and voice commands go through an LLM on the ground laptop or GPU rig, then a checker (geofence, height, speed, battery) before upload over MAVLink. The onboard Pi 5 can only request safe changes. ArduPilot geofence and failsafes always override.']:
    st.append(P(t))
tp = rows('tier_power.csv')
data = [['tier', 'extra 5 V A', 'avionics W', 'cruise W (battery)', 'min to 20% SOC, 3300 mAh', '5000 mAh']]
for r in tp:
    data.append([r['tier'], f"{float(r['extra_5V_A']):.2f}", f"{float(r['avionics_W']):.1f}", f"{float(r['cruise_W']):.1f}", f"{float(r['endurance_min']):.1f}", f"{float(r['endurance_min'])*5/3.3:.1f}"])
st.append(Spacer(1, 6)); st.append(Paragraph('Power by tier (same mission simulation)', ss['Heading3']))
st.append(tbl(data, [2.4*inch, 0.8*inch, 0.8*inch, 1.1*inch, 1.4*inch, 0.7*inch]))
st.append(Spacer(1, 6)); st.append(Paragraph('Add-on parts', ss['Heading3']))
parts = [r for r in rows('parts.csv') if r['status'] in ('crawl', 'walk', 'run')]
data = [['tier', 'part', 'qty', 'g each', '$ each', 'URL']]
for r in parts: data.append([r['status'], Paragraph(r['part'], small), r['qty'], r['unit_mass_g'], r['unit_price_usd'], Paragraph(r['url'] or '-', small)])
st.append(tbl(data, [0.45*inch, 3.0*inch, 0.3*inch, 0.5*inch, 0.55*inch, 2.5*inch]))
st.append(PageBreak()); st.append(Image(os.path.join(D, 'plots', '10_control_links.png'), width=7.4*inch, height=4.2*inch, kind='proportional'))
st.append(Spacer(1, 8)); st.append(Paragraph('Adaptive height hook (off by default): calm pond vs light chop', ss['Heading3']))
st.append(Image(os.path.join(D, 'plots', '9_adaptive_height_demo.png'), width=6.0*inch, height=4.3*inch, kind='proportional'))
st.append(P('Fixed 50 mm vs scheduled. Calm pond: no change in practice (L/D -1.4%). Light chop plus gusty: minimum clearance 9.9 mm fixed vs 34.7 mm scheduled, for a 5% L/D cost. The first gust on a calm pond still dips to 15 mm because it cannot be predicted. The gust estimate in the demo is a stand-in for the twin residual. No sea-state study was run.'))
SimpleDocTemplate(os.path.join(D, 'phase4_summary.pdf'), pagesize=letter, leftMargin=0.5*inch, rightMargin=0.5*inch, topMargin=0.5*inch, bottomMargin=0.5*inch).build(st)
print('phase4_summary.pdf written')
