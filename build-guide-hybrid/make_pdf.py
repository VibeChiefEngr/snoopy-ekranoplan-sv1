import os, re, markdown, weasyprint
D = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(D, 'Project_Snoopy_RevA_hybrid_build_guide.md')).read()
html = markdown.markdown(md, extensions=['tables'])
css = """@page { size: Letter; margin: 14mm 13mm; @bottom-right { content: counter(page); font-size: 8pt; } }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 9.3pt; line-height: 1.35; }
h1 { font-size: 17pt; color: #234; } h2 { font-size: 13pt; color: #234; border-bottom: 1px solid #aaa; margin-top: 16px; page-break-after: avoid; }
h3 { font-size: 11pt; } table { border-collapse: collapse; width: 100%; font-size: 8pt; margin: 6px 0; }
td, th { border: 1px solid #bbb; padding: 2px 4px; vertical-align: top; } th { background: #eef2f6; }
img { max-width: 100%; display: block; margin: 6px auto; } blockquote { background: #fff4e5; border-left: 4px solid #e67e22; margin: 6px 0; padding: 4px 8px; }
code { font-size: 8pt; background: #f4f4f4; }"""
weasyprint.HTML(string=f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{html}</body></html>', base_url=D).write_pdf(os.path.join(D, 'Project_Snoopy_RevA_hybrid_build_guide.pdf'))
print('pdf ok')
