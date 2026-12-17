"""Render SVG sheets to PNG (white bg) + montage; verify sizes + calibration square."""
import sys, os, glob, re, io, json
import cairosvg, numpy as np
from PIL import Image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

def render(svg, pxmm=8):
    txt = open(svg).read()
    W = float(re.search(r'width="([\d.]+)mm"', txt).group(1)); H = float(re.search(r'height="([\d.]+)mm"', txt).group(1))
    png = cairosvg.svg2png(url=svg, output_width=int(round(W * pxmm)), output_height=int(round(H * pxmm)), background_color='white')
    return Image.open(io.BytesIO(png)).convert('RGB'), W, H

def montage(svgs, out, title, pxmm=6):
    ims = [render(s, pxmm) for s in svgs]
    fig, axs = plt.subplots(len(ims), 1, figsize=(13, 2.2 + sum(h for _, _, h in ims) / 22), gridspec_kw=dict(height_ratios=[h for _, _, h in ims]))
    axs = np.atleast_1d(axs)
    for ax, s, (im, W, H) in zip(axs, svgs, ims):
        ax.imshow(im, extent=[0, W, 0, H]); ax.set_title(f'{os.path.basename(s)}   ({W:.1f} x {H:.1f} mm)', fontsize=9, loc='left')
        ax.set_xlabel('mm', fontsize=7); ax.tick_params(labelsize=7)
        ax.set_xlim(0, max(w for _, w, _ in ims)); ax.set_xticks(np.arange(0, W + 1, 25 if W < 320 else 50))
        ax.grid(alpha=.15)
    fig.suptitle(title, fontsize=11); fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)

def verify_cal(svg, pxmm=20):
    im, W, H = render(svg, pxmm)
    a = np.asarray(im).astype(int)
    black = (a.sum(2) < 100)
    # find the largest axis-aligned filled black square (cal square = 10x10 mm)
    from scipy import ndimage
    lab, n = ndimage.label(black)
    best = None
    for i, sl in enumerate(ndimage.find_objects(lab)):
        h = (sl[0].stop - sl[0].start) / pxmm; w = (sl[1].stop - sl[1].start) / pxmm
        fill = (lab[sl] == i + 1).mean()
        if fill > 0.95 and abs(h - w) < 0.5 and h > 5:
            best = (w, h)
    return W, H, best

if __name__ == '__main__':
    d = sys.argv[1]; out = sys.argv[2]; title = sys.argv[3]
    svgs = sorted(glob.glob(os.path.join(d, '*.svg')))
    montage(svgs, out, title)
    for s in svgs:
        if 'T1' in s or 'T2' in s:
            print(os.path.basename(s), 'W,H,cal(w,h)=', verify_cal(s))
