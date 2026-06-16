#!/usr/bin/env bash
# Export the RISE notebook to a one-slide-per-page PDF (for sharing — no execution).
#
#   scripts/make_pdf.sh [notebook.ipynb]
#
# Honors the slideshow metadata (slide / subslide / fragment / skip) and uses the
# outputs already saved in the notebook — do "Restart & Run All" + save first if you
# want fresh results. Cell content is untouched; this only adjusts formatting so tall
# slides fit the page instead of being clipped.
set -euo pipefail
cd "$(dirname "$0")/.."                       # run from repo root, however invoked

NB="${1:-cytools_talk_day1.ipynb}"
BASE="${NB%.ipynb}"
HTML="${BASE}.slides.html"
PDF="${BASE}.pdf"
ENV="cytools-dev"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

echo ">> [1/3] ${NB} -> ${HTML}"
conda run -n "$ENV" jupyter nbconvert "$NB" --to slides \
  --SlidesExporter.reveal_theme=simple --embed-images --output "$BASE" >/dev/null 2>&1

echo ">> [2/3] patching formatting (top-align, shrink code/output, corner logo)"
python3 - "$HTML" <<'PY'
import sys, os, base64
path = sys.argv[1]
html = open(path).read()

# (a) Don't vertically center slides — centered tall content gets clipped top & bottom.
#     Top-aligned content flows downward and paginates cleanly.
html = html.replace(
    "Reveal.initialize({",
    "Reveal.initialize({\n            center: false,\n            pdfSeparateFragments: false,", 1)

# (b) Shrink code/output, tighten spacing, and un-cap "scrolled" outputs so tall
#     slides fit a page. Pure formatting — no text is altered.
css = """
<style id="talk-pdf-fit">
  .reveal .jp-OutputArea-output, .reveal .jp-OutputArea-output pre,
  .reveal .jp-RenderedText, .reveal .jp-RenderedText pre,
  .reveal .highlight pre, .reveal .jp-InputArea-editor,
  .reveal .CodeMirror, .reveal pre, .reveal code { font-size: 12px !important; line-height: 1.22 !important; }
  .reveal .jp-Cell { padding: 1px 0 !important; margin: 2px 0 !important; }
  .reveal .jp-InputArea, .reveal .jp-OutputArea { margin: 0 !important; }
  .reveal .jp-OutputArea-output { padding: 2px 6px !important; margin: 2px 0 !important; }
  .reveal .jp-OutputArea-output, .reveal .jp-OutputArea,
  .reveal .output_scroll, .reveal .jp-Cell-outputWrapper {
      max-height: none !important; height: auto !important; overflow: visible !important; }
  .reveal .jp-InputPrompt, .reveal .jp-OutputPrompt { display: none !important; }  /* drop In[]/Out[] gutter */
  .reveal section { top: 0 !important; }
</style>
"""

# (c) Corner logo on every page but the title. The notebook's RISE logo lives in a
#     skip cell, which nbconvert drops, so inject it here. reveal wraps each printed
#     page in <div class="pdf-page">; the title carries it via .cytools-title-marker.
logo_css = ""
logo = "img/titleimage.svg"
if os.path.exists(logo):
    uri = "data:image/svg+xml;base64," + base64.b64encode(open(logo, "rb").read()).decode()
    logo_css = (
        '<style id="talk-pdf-logo">'
        ".pdf-page{position:relative;}"
        ".pdf-page::after{content:'';position:absolute;right:22px;top:14px;width:72px;height:72px;"
        "z-index:40;opacity:.92;pointer-events:none;background:url('" + uri + "') center/contain no-repeat;}"
        ".pdf-page:has(.cytools-title-marker)::after{content:none;}"
        "</style>"
    )

open(path, "w").write(html.replace("</head>", css + logo_css + "\n</head>", 1))
print("   patched:", path)
PY

echo ">> [3/3] ${HTML} -> ${PDF}"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
  --run-all-compositor-stages-before-draw --virtual-time-budget=15000 \
  --print-to-pdf="$PDF" "file://$(pwd)/${HTML}?print-pdf" >/dev/null 2>&1
rm -f "$HTML"                                 # drop the intermediate HTML

PAGES="$(pdfinfo "$PDF" 2>/dev/null | awk '/^Pages:/{print $2}')"
echo ">> done: ${PDF}  (${PAGES:-?} pages)"
