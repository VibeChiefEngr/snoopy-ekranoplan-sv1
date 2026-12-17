"""make_summary_pdf.py - summary.pdf: summary page + all plots."""
import textwrap, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg

txt = open('summary.md').read().replace('**', '')
with PdfPages('summary.pdf') as pdf:
    fig = plt.figure(figsize=(8.5, 11)); fig.text(0.06, 0.96, 'Orlyonok 1:30 ground-effect VLM summary', fontsize=15, weight='bold')
    y = 0.92
    for para in txt.split('\n')[1:]:
        for line in (textwrap.wrap(para, 95) or ['']):
            fig.text(0.06, y, line, fontsize=9, family='DejaVu Sans'); y -= 0.018
    fig.text(0.06, 0.04, 'Details, assumptions, sources, limitations: README.md (same folder).', fontsize=8, style='italic')
    pdf.savefig(fig); plt.close(fig)
    for p in ['2_LD_vs_h', '1_mu_vs_h', '3_aero_centres_vs_h', '4_endplate_gap', '5_geometry_3d']:
        im = mpimg.imread(f'plots/{p}.png')
        fig = plt.figure(figsize=(11, 8.5)); ax = fig.add_axes([0.02, 0.02, 0.96, 0.92]); ax.imshow(im); ax.axis('off')
        fig.suptitle(p, fontsize=10); pdf.savefig(fig); plt.close(fig)
print('summary.pdf written')
