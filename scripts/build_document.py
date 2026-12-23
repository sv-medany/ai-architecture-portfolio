"""Builds capstone/architecture-document.pdf from docs/a to e. Needs Google Chrome and: pip install markdown"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/sv-medany/ai-architecture-portfolio/blob/main/"
STYLE = """
@page { size: A4; margin: 14mm 15mm 13mm; @bottom-right { content: counter(page); font: 9pt Arial; color: #777 } }
@page wide { size: A4 landscape; margin: 9mm }
body { font: 11pt/1.32 Arial, "DejaVu Sans", sans-serif; color: #1c1e22; margin: 0 }
h1 { font-size: 17pt; margin: 0 0 5pt; color: #a85a08; break-after: avoid }
h2 { font-size: 12.5pt; margin: 9pt 0 3pt; break-after: avoid }
p, ul, ol { margin: 0 0 5pt } ul, ol { padding-left: 15pt } li { margin: 1pt 0 }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 7pt; font-size: 10pt; line-height: 1.25 }
th, td { border: 0.5pt solid #c9ccd1; padding: 2pt 5pt; text-align: left; vertical-align: top } th { background: #f4ede4 }
tr { break-inside: avoid } a { color: #1d5fa8; text-decoration: none } code { font-size: 9.5pt }
section { margin-top: 12pt } figure { margin: 4pt 0 8pt; text-align: center; break-inside: avoid } figure img { max-width: 100%; max-height: 72mm }
figcaption { font-size: 9.5pt; color: #555; margin-top: 3pt }
figure.wide { page: wide; break-before: page; margin: 0 } figure.wide img { max-width: 100%; max-height: 172mm }
.cover { font-size: 10.5pt; color: #555; margin-bottom: 9pt } .cover b { font-size: 21pt; color: #1c1e22; display: block }
"""


def figure(match: re.Match) -> str:
    caption, source, title = match.groups()
    kind = ' class="wide"' if title else ""
    return f'<figure{kind}><img src="{(ROOT / "docs" / source).resolve().as_uri()}"><figcaption>{caption}</figcaption></figure>'


def section(path: Path) -> str:
    text = re.sub(r"<!-- web only -->.*?<!-- end -->", "", path.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r'!\[(.*?)\]\((\S+?)(?: "(\w+)")?\)', figure, text)
    text = text.replace("](../", f"]({REPO}").replace("](capacity-plan.md", f"]({REPO}docs/capacity-plan.md")
    return f"<section>{markdown.markdown(text, extensions=['tables', 'sane_lists', 'md_in_html'])}</section>"


def main() -> None:
    cover = '<div class="cover"><b>Sanad: architecture document</b>Mostafa Elmedany, AI Architecture Design capstone, December 2026. Diagrams are vector images, so you can zoom in. C2 and C3 are on the last two pages.</div>'
    body = cover + "".join(section(p) for p in sorted((ROOT / "docs").glob("[a-e]-*.md")))
    wide = re.findall(r'<figure class="wide">.*?</figure>', body)           # full-page diagrams go last
    body = re.sub(r'(<p>)?<figure class="wide">.*?</figure>(</p>)?', "", body) + "".join(wide)
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "document.html"
        page.write_text(f'<!doctype html><meta charset="utf-8"><title>Sanad: architecture document</title><style>{STYLE}</style>{body}', encoding="utf-8")
        chrome = shutil.which("google-chrome") or shutil.which("chrome") or "chrome"
        subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'capstone' / 'architecture-document.pdf'}", page.as_uri()], check=True, capture_output=True)


if __name__ == "__main__":
    main()
