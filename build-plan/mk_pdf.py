import markdown, weasyprint
md=open('build_plan.md').read()
html=markdown.markdown(md,extensions=['tables'])
css="""@page{size:Letter landscape;margin:12mm 10mm;@bottom-right{content:counter(page)' / 'counter(pages);font-size:8px;color:#666}}
body{font-family:'DejaVu Sans',Arial,sans-serif;font-size:8.6px;line-height:1.35;color:#111}
h1{font-size:19px;margin:0 0 6px}h2{font-size:14px;margin:14px 0 4px;border-bottom:1px solid #999;page-break-after:avoid}h3{font-size:11px;margin:10px 0 3px;page-break-after:avoid}
table{border-collapse:collapse;width:100%;margin:4px 0 8px;page-break-inside:auto}tr{page-break-inside:avoid}
th,td{border:0.4px solid #888;padding:2px 3px;vertical-align:top;font-size:7.4px;word-break:break-word}th{background:#e6e6e6}
code{font-size:7.6px;background:#f2f2f2}a{color:#0645ad}"""
weasyprint.HTML(string=f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{html}</body></html>').write_pdf('build_plan.pdf')
