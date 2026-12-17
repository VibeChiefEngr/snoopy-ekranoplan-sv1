# Quick first-cut test for Falcon 10W, 3/32 in balsa. 1 unit = 1 mm. Red hairline = cut.
W,H=110,50
p=[]
def rect(x,y,w,h): p.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}"/>')
def line(x1,y1,x2,y2): p.append(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}"/>')
def poly(pts): p.append('<polyline points="'+' '.join(f'{a:.3f},{b:.3f}' for a,b in pts)+'"/>')
# 1) 25.00 mm cal square
rect(5,5,25,25)
# 2) kerf ladder: 10 slices of 3 mm x 20 mm
x0,y0=35,5
rect(x0,y0,30,20)
for i in range(1,10): line(x0+3*i,y0,x0+3*i,y0+20)
# 3) notch comb 2.20..2.60 step 0.05 (9 notches, 6 mm deep), left = 2.20; notch at left end marks it
cx,cy,cl,ch=5,35,100,12
notches=[2.20+0.05*i for i in range(9)]
pitch=10; sx=cx+8
pts=[(cx,cy),(cx+3,cy),(cx+3,cy+2),(cx+5,cy+2),(cx+5,cy)]  # orientation notch
for i,w in enumerate(notches):
    xs=sx+i*pitch
    pts+= [(xs,cy),(xs,cy+6),(xs+w,cy+6),(xs+w,cy)]
pts+= [(cx+cl,cy),(cx+cl,cy+ch),(cx,cy+ch),(cx,cy)]
poly(pts)
# 4) insertion tab 6 x 30 mm
rect(72,5,6,30)
# 5) small rib-like test: 30 mm round-ended shape with a 10 mm tube hole
rect(84,5,22,25)
p.append('<circle cx="95" cy="17.5" r="5"/>')
svg=f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">
<title>T0 quick cut test, 3/32 in balsa, Falcon 10W. Red = cut. Comb notches left to right 2.20-2.60 mm step 0.05 (notch at 2.20 end).</title>
<g id="CUT" fill="none" stroke="#FF0000" stroke-width="0.05">
{chr(10).join(p)}
</g></svg>'''
open('T0_quick_cut_3-32_balsa.svg','w').write(svg)
