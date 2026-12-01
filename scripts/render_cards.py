#!/usr/bin/env python3
"""Render scene vocabulary cards from UTF-8 JSON to offline HTML and optional PDF."""

import argparse
import base64
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

STYLE = Path(__file__).resolve().parent.parent / "assets" / "cards.css"
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
LANGUAGE_TAG = re.compile(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*")


def field(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a nonempty string")
    return escape(value.strip())


@lru_cache(maxsize=8)
def embedded_image(path):
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if mime is None:
        raise ValueError(f"unsupported illustration type: {path.name}")
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def render_panel(panel, index, target):
    items = panel["terms"]
    if not isinstance(items, list) or not 1 <= len(items) <= 3:
        raise ValueError(f"panel {index + 1} must have 1–3 terms")

    terms = []
    for item in items:
        reading = ""
        if "reading" in item:
            reading = f'<bdi class="reading">{field(item, "reading")}</bdi>'
        terms.append(
            f'<li dir="auto"><bdi lang="{target}" class="term">{field(item, "term")}</bdi>'
            f'{reading}<bdi class="gloss">{field(item, "gloss")}</bdi></li>'
        )

    number = index + 1
    return f"""<section class="panel">
<h2 dir="auto"><span class="panel-number">{number}</span>{field(panel, "title")}</h2>
<ul class="terms">{"".join(terms)}</ul>
<p class="example" dir="auto" lang="{target}">{field(panel, "example")}</p>
<p class="translation" dir="auto">{field(panel, "translation")}</p>
</section>"""


def point(record, key):
    values = record[key]
    if not isinstance(values, list) or len(values) != 2 or any(
        type(value) not in (int, float) or not 0 <= value <= 100 for value in values
    ):
        raise ValueError(f"{key} must be an [x, y] pair in the 0–100 range")
    return values


def render_annotated(card, path, page_index, support, target, title):
    art = card["illustration"]
    image_name = art["file"]
    if not isinstance(image_name, str) or not image_name.strip():
        raise ValueError("illustration.file must be a local image path")
    width, height = art["width"], art["height"]
    if any(type(size) is not int or size <= 0 for size in (width, height)):
        raise ValueError("illustration width and height must be positive pixel sizes")
    src = embedded_image((path.parent / image_name).resolve())
    entries = card["annotations"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("annotations must contain at least one in-scene label")

    label_id = f"arrow-head-{page_index}"
    outlines, arrows, labels = [], [], []
    soft = card.get("annotation_style") == "soft"
    for index, entry in enumerate(entries):
        left, top = point(entry, "label")
        end_x, end_y = point(entry, "anchor")
        if [left, top] == [end_x, end_y]:
            raise ValueError(f"{field(entry, 'term')}: label and anchor must differ")
        if soft:
            x1, y1 = left * width / 100, top * height / 100
            x2, y2 = end_x * width / 100, end_y * height / 100
            bend = entry.get("bend", 0.12)
            if type(bend) not in (int, float) or not -0.5 <= bend <= 0.5:
                raise ValueError("bend must be a number from -0.5 to 0.5")
            cx = (x1 + x2) / 2 - (y2 - y1) * bend
            cy = (y1 + y2) / 2 + (x2 - x1) * bend
            line = f'd="M {x1:.2f} {y1:.2f} Q {cx:.2f} {cy:.2f} {x2:.2f} {y2:.2f}"'
            outlines.append(f'<path class="arrow-outline" {line}/>')
            arrows.append(f'<path class="arrow-line" {line} marker-end="url(#{label_id})"/>')
        else:
            line = f'x1="{left}%" y1="{top}%" x2="{end_x}%" y2="{end_y}%"'
            outlines.append(f'<line class="arrow-outline" {line}/>')
            arrows.append(f'<line class="arrow-line" {line} marker-end="url(#{label_id})"/>')
        labels.append(f"""<li class="comic-tag tint-{index % 4}" style="left:{left}%;top:{top}%">
<strong class="comic-term" lang="{target}">{field(entry, "term")}</strong>
<span class="comic-reading" lang="{target}">{field(entry, "reading")}</span>
<span class="comic-gloss">{field(entry, "gloss")}</span>
</li>""")
    story = f'<p class="comic-story">{field(card, "story")}</p>' if "story" in card else ""
    target_title = field(card, "target_title")
    style_class = " soft-comic" if soft else ""
    view_box = f' viewBox="0 0 {width} {height}" preserveAspectRatio="none"' if soft else ""
    return f"""<article class="sheet comic-sheet{style_class}" lang="{support}">
<header class="comic-heading">
<div><h1>{title}</h1><p class="comic-subtitle" lang="{target}">{target_title}</p></div>
{story}
</header>
<figure class="annotated-art" style="--art-ratio:{width / height:.8f}">
<img src="{src}" width="{width}" height="{height}" alt="{field(art, "alt")}">
<svg class="comic-arrows" aria-hidden="true" width="100%" height="100%"{view_box}>
<defs><marker id="{label_id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto">
<path d="M 0 0 L 10 5 L 0 10 Z" fill="#23392e"/>
</marker></defs>
{"".join(outlines)}
{"".join(arrows)}
</svg>
<ul class="comic-tags">{"".join(labels)}</ul>
</figure>
</article>"""


def render_sheet(path, page_index):
    try:
        card = json.loads(path.read_text(encoding="utf-8"))
        support = field(card, "support_lang")
        target = field(card, "target_lang")
        if not all(LANGUAGE_TAG.fullmatch(tag) for tag in (support, target)):
            raise ValueError("use language tags such as en-US, fr-FR, zh-CN or ar")
        title = field(card, "title")
        if "annotations" in card:
            return title, support, render_annotated(card, path, page_index, support, target, title)
        label = field(card, "language_label")
        panels = card["panels"]
        if not isinstance(panels, list) or not 1 <= len(panels) <= 4:
            raise ValueError("panels must contain 1–4 entries")
        level = f'<span>{field(card, "level")}</span>' if "level" in card else ""

        figure = ""
        art = card.get("illustration")
        if art is not None:
            image_name = art.get("file")
            if not isinstance(image_name, str) or not image_name.strip():
                raise ValueError("illustration.file must be a local image path")
            src = embedded_image((path.parent / image_name).resolve())
            markers = "".join(f'<span class="marker">{n + 1}</span>' for n in range(len(panels)))
            figure = (
                f'<figure class="scene"><img src="{src}" alt="{field(art, "alt")}">'
                f'<div class="markers" aria-hidden="true">{markers}</div></figure>'
            )

        practice = ""
        if "practice" in card:
            task = card["practice"]
            practice = (
                f'<aside class="practice" dir="auto"><h2>{field(task, "title")}</h2>'
                f'<p>{field(task, "prompt")}</p></aside>'
            )

        sections = "\n".join(render_panel(panel, index, target) for index, panel in enumerate(panels))
        sheet = f"""<article class="sheet" lang="{support}" style="--panels: {len(panels)}">
<header class="masthead" dir="auto">
<p class="kicker"><span>{label}</span>{level}</p>
<h1>{title}</h1>
<p class="target-title" lang="{target}" dir="auto">{field(card, "target_title")}</p>
</header>
{figure}
<div class="panels">{sections}</div>
{practice}
</article>"""
        return title, support, sheet
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error


def export_pdf(html_path, pdf_path, chrome):
    with tempfile.TemporaryDirectory(prefix="scene-card-print-") as temp:
        draft_pdf = Path(temp) / "cards.pdf"
        run = subprocess.run(
            [
                chrome, "--headless", "--disable-extensions", "--no-first-run", "--disable-background-networking",
                f"--user-data-dir={Path(temp) / 'profile'}", "--no-pdf-header-footer",
                f"--print-to-pdf={draft_pdf}", html_path.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if run.returncode or not draft_pdf.is_file() or not draft_pdf.stat().st_size:
            raise RuntimeError(f"PDF printing failed: {run.stderr.strip()}")
        shutil.copyfile(draft_pdf, pdf_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cards", type=Path, nargs="+", help="card JSON files, in page order")
    parser.add_argument("--out", type=Path, required=True, help="output HTML file")
    parser.add_argument("--pdf", action="store_true", help="also print to a PDF with the same filename stem")
    parser.add_argument("--chrome", help="Chromium executable for PDF export")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".html":
        parser.error("--out must end in .html")

    try:
        pages = [render_sheet(path, index) for index, path in enumerate(args.cards)]
        titles = " / ".join(dict.fromkeys(page[0] for page in pages))
        styles = STYLE.read_text(encoding="utf-8")
        sheets = "\n".join(page[2] for page in pages)
        controls = ""
        script = ""
        if any('class="comic-tag ' in page[2] for page in pages):
            controls = """<fieldset class="study-controls" hidden>
<legend>选择显示内容</legend>
<label><input type="checkbox" data-content="term" checked> 单词</label>
<label><input type="checkbox" data-content="reading" checked> 读音</label>
<label><input type="checkbox" data-content="gloss" checked> 中文释义</label>
</fieldset>"""
            script = """<script>
document.querySelector('.study-controls').hidden = false;
document.querySelectorAll('.study-controls input').forEach(function (input) {
  input.addEventListener('change', function () {
    document.body.classList.toggle('hide-' + input.dataset.content, !input.checked);
  });
});
</script>"""
        html = f"""<!doctype html>
<html lang="{pages[0][1]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titles}</title>
<style>{styles}</style>
</head>
<body>
{controls}
<main>
{sheets}
</main>
{script}
</body>
</html>
"""
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(html, encoding="utf-8")
        print(args.out)
        if args.pdf:
            candidates = ("chromium", "chromium-browser", "google-chrome", "chrome", "msedge",
                          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
            chrome = args.chrome or next((found for name in candidates if (found := shutil.which(name))), None)
            if chrome is None:
                raise RuntimeError("Chromium not found. Use --chrome, or open the HTML and print it to PDF.")
            pdf_path = args.out.with_suffix(".pdf")
            export_pdf(args.out, pdf_path, chrome)
            print(pdf_path)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
