#!/usr/bin/env python3
"""Add CYTools branding to the talk notebook: a title slide (teacher hero + team photos)
and a corner logo on every other slide. Idempotent — re-running replaces the branding.
Images are downscaled and base64-embedded, so the notebook stays self-contained (RISE + PDF).

    python3 scripts/add_branding.py [notebook.ipynb]
"""
import sys, os, io, json, base64, glob
from pathlib import Path
from PIL import Image, ImageOps

os.chdir(Path(__file__).resolve().parent.parent)   # work from repo root
NB = Path(sys.argv[1] if len(sys.argv) > 1 else "cytools_talk_day1.ipynb")

# --- talk metadata -----------------------------------------------------------
SUBTITLE = "Computational tools for Calabi–Yau manifolds &amp; toric geometry"
TALK     = "The Unreasonable Effectiveness of Toric Geometry: Bridging Mathematics, Computation, and String Theory"
VENUE    = "Vienna · 2026"
SPEAKER  = "Nate MacFadden"
BLUE     = "#2f6fe0"
GREEN    = "#2e9e5b"

# avatars are read from img/authors/<slug>.* ; slug=None -> initials placeholder
CORE = [
    {"name": "Cody Long",          "slug": None},
    {"name": "Mehmet Demirtas",    "slug": "mehmet-demirtas"},
    {"name": "Andres Rios-Tascon", "slug": "andres-rios-tascon"},
    {"name": "Nate MacFadden",     "slug": "nate-macfadden", "current": True},
]
CONTRIB = [
    {"name": "Sebastian Vander Ploeg Fallon", "slug": "sebastian-vander-ploeg-fallon"},
    {"name": "Michael Stepniczka",            "slug": "michael-stepniczka", "later": True},
    {"name": "Elijah Sheridan",               "slug": "elijah-sheridan",    "later": True},
    {"name": "Jakob Moritz",                  "slug": "jakob-moritz"},
    {"name": "Andreas Schachner",             "slug": "andreas-schachner",  "later": True},
]

# --- image embedding ---------------------------------------------------------
def data_uri(raw, mime):
    return f"data:{mime};base64," + base64.b64encode(raw).decode()

def avatar_uri(slug, size=260):
    """Center-cropped square JPEG data-URI for img/authors/<slug>.*"""
    im = ImageOps.exif_transpose(Image.open(glob.glob(f"img/authors/{slug}.*")[0])).convert("RGB")
    im = ImageOps.fit(im, (size, size), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=85)
    return data_uri(buf.getvalue(), "image/jpeg")

def svg_uri(name):
    return data_uri(Path(f"img/{name}").read_bytes(), "image/svg+xml")

CORNER  = svg_uri("titleimage.svg")   # mascot + "CYTools" text -> corner logo
TEACHER = svg_uri("teacher.svg")      # mascot at a chalkboard -> title hero

# --- title-slide HTML --------------------------------------------------------
def circle(dia, inner, border, color, bg="transparent", weight="600"):
    return (f'<div style="width:{dia}px;height:{dia}px;border-radius:50%;background:{bg};border:{border};'
            f'color:{color};font-weight:{weight};font-size:{int(dia*0.4)}px;display:flex;'
            f'align-items:center;justify-content:center;margin:0 auto;">{inner}</div>')

def tile(face, dia, fs, caption, color="#222", weight="normal", sub=""):
    return (f'<div style="width:{dia+22}px;text-align:center;">{face}'
            f'<div style="font-size:{fs}px;margin-top:5px;line-height:1.15;color:{color};'
            f'font-weight:{weight};">{caption}</div>{sub}</div>')

def person(p, dia, fs):
    if p.get("others"):                       # gray "+ others" tile
        return tile(circle(dia, "+", "2px dashed #c4c4c4", "#999", weight="400"), dia, fs, "others", color="#999")
    if p.get("you"):                          # inviting blue "you?" tile
        return tile(circle(dia, "?", f"2px dashed {BLUE}", BLUE, weight="400"), dia, fs, "you?", color=BLUE, weight="600")
    ring = BLUE if p.get("current") else GREEN if p.get("later") else "#dcdcdc"
    if p["slug"]:
        face = (f'<img src="{avatar_uri(p["slug"])}" style="width:{dia}px;height:{dia}px;border-radius:50%;'
                f'object-fit:cover;display:block;margin:0 auto;border:3px solid {ring};">')
    else:                                     # initials placeholder for a missing avatar
        initials = "".join(w[0] for w in p["name"].split()[:2]).upper()
        face = circle(dia, initials, f"3px solid {ring}", "#fff", bg="#5b8def")
    note = (("current maintainer", BLUE) if p.get("current") else
            ("arriving later", GREEN) if p.get("later") else None)
    sub = f'<div style="font-size:10px;color:{note[1]};font-style:italic;">{note[0]}</div>' if note else ""
    return tile(face, dia, fs, p["name"], sub=sub)

def row(people, dia, fs, gap):
    return (f'<div style="display:flex;gap:{gap}px;flex-wrap:wrap;">'
            + "".join(person(p, dia, fs) for p in people) + "</div>")

# contributors: alphabetical by last name, then the "+ others" and "you?" tiles
contrib_row = sorted(CONTRIB, key=lambda p: p["name"].split(" ", 1)[-1].lower()) + [{"others": True}, {"you": True}]

title_html = f"""<!-- CYTOOLS-BRANDING-TITLE -->
<span class="cytools-title-marker" style="display:none"></span>
<div style="font-family:inherit;">
  <div style="display:flex;align-items:center;">
    <img src="{TEACHER}" style="width:230px;height:auto;flex:none;margin-right:52px;">
    <div>
      <div style="font-size:52px;font-weight:600;line-height:1;">CYTools</div>
      <div style="font-size:19px;color:#555;margin-top:7px;">{SUBTITLE}</div>
      <div style="font-size:15px;margin-top:14px;"><b>{SPEAKER}</b></div>
      <div style="font-size:12.5px;color:#666;font-style:italic;">{TALK}</div>
      <div style="font-size:12.5px;color:#666;font-style:italic;margin-top:2px;">{VENUE}</div>
    </div>
  </div>
  <div style="margin-top:20px;">
    <div style="font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:#aaa;margin-bottom:9px;">Developed by &mdash; past &amp; present</div>
    <div style="font-size:12px;font-weight:700;color:#555;margin-bottom:5px;">Core developers &amp; maintainers</div>
    {row(CORE, 82, 12.5, 14)}
    <div style="font-size:12px;font-weight:700;color:#999;margin:13px 0 5px;">Contributors</div>
    {row(contrib_row, 58, 11, 12)}
  </div>
</div>"""

# --- corner logo for LIVE RISE ----------------------------------------------
# JupyterLab strips <style> from MARKDOWN cells, so we inject it from a CODE cell
# (code-cell HTML output isn't sanitized in a trusted notebook). Top-right clears
# reveal's bottom-right controls; :has() hides it on the title slide; pre-wrap keeps
# long code lines from leaking off-screen. The PDF gets its own logo via make_pdf.sh.
corner_css = (
    '<style>\n'
    '.reveal::after{content:"";position:fixed;right:22px;top:14px;width:72px;height:72px;'
    'z-index:1000;opacity:.92;pointer-events:none;background:url("' + CORNER + '") center/contain no-repeat;}\n'
    '.reveal:has(section.present .cytools-title-marker)::after{content:none;}\n'
    '.reveal pre,.reveal code,.reveal .CodeMirror,.reveal .jp-OutputArea-output pre,'
    '.reveal .jp-RenderedText pre{white-space:pre-wrap!important;overflow-wrap:anywhere;}\n'
    '</style>'
)
css_code = (
    "# CYTOOLS-BRANDING-CSS  -- corner logo for live RISE (PDF handled by make_pdf.sh)\n"
    "from IPython.display import HTML, display\n"
    "display(HTML(r'''" + corner_css + "'''))\n"
)
# Pre-saved output so a *trusted* notebook shows the logo on load without re-running.
css_output = {"output_type": "display_data", "metadata": {},
              "data": {"text/html": corner_css, "text/plain": "<IPython.core.display.HTML object>"}}

# --- edit the notebook -------------------------------------------------------
def md_cell(src, slide_type):
    return {"cell_type": "markdown", "metadata": {"slideshow": {"slide_type": slide_type}},
            "source": src.splitlines(keepends=True)}

def code_cell(src, slide_type, outputs):
    return {"cell_type": "code", "metadata": {"slideshow": {"slide_type": slide_type}},
            "execution_count": 1, "outputs": outputs, "source": src.splitlines(keepends=True)}

nb = json.loads(NB.read_text())
cells = [c for c in nb["cells"] if "CYTOOLS-BRANDING" not in "".join(c.get("source", []))]  # drop old branding

# replace the first "# CYTools" title cell, or insert a new title slide at the top
idx = next((i for i, c in enumerate(cells)
            if c["cell_type"] == "markdown" and "".join(c["source"]).lstrip().startswith("# CYTools")), None)
if idx is None:
    cells.insert(0, md_cell(title_html, "slide")); idx = 0
else:
    cells[idx] = md_cell(title_html, "slide")
cells.insert(idx + 1, code_cell(css_code, "skip", [css_output]))   # RISE corner-logo injector
nb["cells"] = cells

# RISE config: scroll=False lets reveal scale slides to fit the screen; center=False
# top-aligns; 960x700 is reveal's default canvas and scales to any display.
nb.setdefault("metadata", {})["rise"] = {
    "theme": "simple", "transition": "fade", "scroll": False, "center": False,
    "controls": True, "progress": True, "slideNumber": True,
    "enable_chalkboard": True, "width": 960, "height": 700,
}

NB.write_text(json.dumps(nb, indent=1))
print(f"branded {NB}: {len(CORE)} core + {len(CONTRIB)} contributors + corner logo")
