"""Local draft homepage with a balanced randomized photo set. Source permissions remain recorded in the research dataset."""

from .pages import read_html, write_html

from pathlib import Path
import json, re, hashlib
from .config import OUTPUT as ROOT, CONTENT


def build():
    folder = ROOT / "previews/fieldwork-set"
    folder.mkdir(parents=True, exist_ok=True)
    data = json.loads((CONTENT / "fieldwork-images.json").read_text())
    rows = [
        r
        for r in data["records"]
        if r.get("preview_url") and r.get("priority") != "source-only"
    ]
    assert all(r["width"] > r["height"] for r in rows)
    markup = """<section class="fieldwork-set" data-fieldwork-set aria-label="Folklore collecting across archives"><div class="fieldwork-track" tabindex="0" aria-label="Three archival photographs"></div><div class="fieldwork-controls" role="group" aria-label="Browse archival photographs"><button type="button" data-photo-previous aria-label="Previous photograph"><svg class="lucide" viewBox="0 0 24 24" aria-hidden="true"><use href="#icon-arrow-left"/></svg></button><output aria-live="polite">1 / 3</output><button type="button" data-photo-next aria-label="Next photograph"><svg class="lucide" viewBox="0 0 24 24" aria-hidden="true"><use href="#icon-arrow-right"/></svg></button></div></section>"""
    page = read_html(ROOT / "previews/resource-catalogue/index.html")
    page = re.sub(
        r'<link[^>]+href="/previews/fieldwork-set/fieldwork.css[^"]*"[^>]*>', "", page
    )
    page = re.sub(
        r'<script[^>]+src="/previews/fieldwork-set/fieldwork.js[^"]*"[^>]*></script>',
        "",
        page,
    )
    page = re.sub(
        r'<script type="application/json" id="fieldwork-data">.*?</script>',
        "",
        page,
        flags=re.S,
    )
    page, count = re.subn(
        r'<figure><img class="hero-image".*?</figure>',
        markup,
        page,
        count=1,
        flags=re.S,
    )
    if not count:
        page, count = re.subn(
            r'<section class="fieldwork-set".*?</section>',
            markup,
            page,
            count=1,
            flags=re.S,
        )
    assert count == 1
    if "data-fieldwork-preview=" not in page:
        page = page.replace(
            'data-review="true"', 'data-review="true" data-fieldwork-preview="true"'
        )
    page = page.replace(
        "</head>",
        '<link rel="stylesheet" href="/previews/fieldwork-set/fieldwork.css"><script src="/previews/fieldwork-set/fieldwork.js" defer></script></head>',
    )
    page = page.replace(
        "</body>",
        '<script type="application/json" id="fieldwork-data">'
        + json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
        + "</script></body>",
    )
    for asset in ["fieldwork.css", "fieldwork.js"]:
        page = page.replace(
            "/previews/fieldwork-set/" + asset + '"',
            "/previews/fieldwork-set/"
            + asset
            + "?v="
            + hashlib.sha256((folder / asset).read_bytes()).hexdigest()[:10]
            + '"',
        )
    write_html(folder / "index.html", page)
    write_html(ROOT / "previews/resource-catalogue/index.html", page)
    print("Built local 3-photo homepage from", len(rows), "landscape candidates.")
