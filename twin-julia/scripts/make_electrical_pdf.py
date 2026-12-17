"""make_electrical_pdf.py - electrical_summary.pdf: summary, BOM, servo sizing, power budget, plots 5-8."""
import csv, os
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

D = os.path.join(os.path.dirname(__file__), '..')
ss = getSampleStyleSheet(); small = ss['BodyText'].clone('s', fontSize=7.5, leading=9)
body = ss['BodyText'].clone('b', fontSize=8.5, leading=10.3, spaceBefore=1, spaceAfter=1)
def rows(f): return list(csv.DictReader(open(os.path.join(D, 'data', f))))
def tbl(data, widths, fs=7):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('FONTSIZE', (0, 0), (-1, -1), fs), ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                           ('GRID', (0, 0), (-1, -1), 0.25, colors.grey), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    return t
summary = open(os.path.join(D, 'electrical_summary.md')).read().split('\n')
story = [Paragraph('Orlyonok 1:30 - electrical system, servo demand and COTS sizing', ss['Title'])]
for line in summary:
    if line.strip(): story.append(Paragraph(line.replace('**', ''), body))
story.append(PageBreak()); story.append(Paragraph('Bill of materials (prices are list prices on 2026-12-03, excluding shipping and tax)', ss['Heading3']))
bom = rows('bom.csv')
data = [['part', 'qty', 'g each', 'g total', '$ each', '$ total', 'status', 'URL']]
for r in bom:
    data.append([Paragraph(r['part'], small), r['qty'], r['unit_mass_g'], f"{float(r['mass_g']):.0f}", r['unit_price_usd'],
                 f"{float(r['cost_usd']):.2f}", r['status'], Paragraph(r['url'] or '-', small)])
core = [r for r in bom if r['status'] == 'core']
data.append(['TOTAL core', '', '', f"{sum(float(r['mass_g']) for r in core):.0f}", '', f"{sum(float(r['cost_usd']) for r in core):.2f}", '', ''])
story.append(tbl(data, [2.3*inch, 0.3*inch, 0.45*inch, 0.45*inch, 0.5*inch, 0.55*inch, 0.5*inch, 2.4*inch]))
story.append(Spacer(1, 8)); story.append(Paragraph('Servo sizing (design = 2x max of mission and max-deflection loads, 7.2 V BEC)', ss['Heading3']))
sv = rows('servo_sizing.csv')
data = [['surface', 'servo', 'mission N.cm', 'max-defl N.cm', 'design kgf.cm', 'avail kgf.cm', 'margin', 'max rate deg/s', 'avail at load']]
for r in sv:
    data.append([r['surface'], r['servo'], f"{float(r['mission_max_Ncm']):.1f}", f"{float(r['maxdefl_Ncm']):.1f}", f"{float(r['design_kgfcm']):.2f}",
                 f"{float(r['avail_kgfcm']):.2f}", f"{float(r['margin']):.1f}x", f"{float(r['max_rate_dps']):.0f}", f"{float(r['avail_rate_at_load_dps']):.0f}"])
story.append(tbl(data, [1.2*inch, 1.1*inch] + [0.7*inch]*7))
story.append(Spacer(1, 8)); story.append(Paragraph('Power budget by mission phase (battery side)', ss['Heading3']))
pb = rows('power_budget.csv')
data = [['phase', 's', 'tail W', 'EDFs W', 'servos W', 'avionics W', 'total W', 'Wh', 'peak A', 'min Vbus']]
for r in pb:
    data.append([r['phase'], f"{float(r['dur_s']):.0f}"] + [f"{float(r[k]):.1f}" for k in ('tail_W', 'edf_W', 'servo_W', 'avionics_W', 'total_W')] +
                [f"{float(r['energy_Wh']):.2f}", f"{float(r['peak_A']):.0f}", f"{float(r['min_Vbus']):.2f}"])
story.append(tbl(data, [1.4*inch] + [0.62*inch]*9))
for p in ['6_mission_electrical', '7_servo_demand', '5_power_budget', '8_mass_budget']:
    story.append(PageBreak()); story.append(Image(os.path.join(D, 'plots', p + '.png'), width=7.2*inch, height=7.2*inch, kind='proportional'))
SimpleDocTemplate(os.path.join(D, 'electrical_summary.pdf'), pagesize=letter, leftMargin=0.5*inch, rightMargin=0.5*inch,
                  topMargin=0.5*inch, bottomMargin=0.5*inch).build(story)
print('electrical_summary.pdf written')
