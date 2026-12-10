from pathlib import Path

import markdown
from weasyprint import HTML


ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "reports/report.md"
target = ROOT / "reports/report.pdf"
body = markdown.markdown(source.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
css = """
@page { size: A4; margin: 15mm 13mm 16mm 13mm; @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #666; } }
body { font-family: DejaVu Sans, sans-serif; font-size: 9.2pt; line-height: 1.30; color: #17202a; }
h1 { font-size: 20pt; line-height: 1.15; color: #123a56; margin: 0 0 8pt; }
h2 { font-size: 13pt; color: #176387; border-bottom: 1px solid #9ab6c3; padding-bottom: 2pt; margin-top: 13pt; break-after: avoid; }
h3 { font-size: 10.5pt; color: #176387; margin-top: 11pt; break-after: avoid; }
p { margin: 4pt 0 7pt; }
ul, ol { margin: 4pt 0 7pt 18pt; padding: 0; }
li { margin-bottom: 2pt; }
table { width: 100%; border-collapse: collapse; margin: 6pt 0 9pt; font-size: 7.6pt; line-height: 1.20; }
th { background: #e8f1f5; color: #123a56; font-weight: bold; }
th, td { border: 0.5px solid #9ab6c3; padding: 3pt 4pt; vertical-align: top; overflow-wrap: anywhere; }
tr { break-inside: avoid; }
code { font-family: DejaVu Sans Mono, monospace; font-size: 8.3pt; background: #f3f5f6; padding: 0 1pt; overflow-wrap: anywhere; }
pre { background: #f3f5f6; padding: 6pt; white-space: pre-wrap; overflow-wrap: anywhere; }
strong { color: #102f43; }
"""
html = f"<!doctype html><html lang='ru'><meta charset='utf-8'><style>{css}</style><body>{body}</body></html>"
HTML(string=html, base_url=str(ROOT)).write_pdf(target)
print(target)
