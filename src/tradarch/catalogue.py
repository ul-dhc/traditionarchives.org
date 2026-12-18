"""Render the catalogue from canonical records using shared HTML templates."""

from .pages import read_html, write_html
from .templates import render_template

from pathlib import Path
from html import escape
import json, re, shutil, hashlib, xml.etree.ElementTree as ET
from .source_parser import Tree, Node
from .landing import _outer
from .resources import normalize_record, render_legacy_detail, clean_link_labels
from .links import external_tabs
from .config import CONTENT as WORK, OUTPUT as SITE, ROOT

BASE = "/previews/resource-catalogue/"
DEST = SITE / BASE.strip("/")
SOURCE = SITE / "previews/proportion-review"
rows = json.loads((WORK / "digital-resources.json").read_text())["records"]


def icon(name):
    return (
        '<svg class="lucide" aria-hidden="true"><use href="#icon-' + name + '"/></svg>'
    )


dataset_rows = json.loads((WORK / "folklore-datasets.json").read_text())["records"]


def resource_detail(record):
    html = render_legacy_detail(normalize_record(record), icon)
    # Preserve migrated heading levels and serialization while rendering directly from data.
    if record.get("collection") != "datasets":
        html = (
            html.replace("<h5>", "<h3>")
            .replace("</h5>", "</h3>")
            .replace(
                'class="lucide" aria-hidden="true"',
                'class="lucide" aria-hidden="true" focusable="false"',
            )
        )
        html = external_tabs(html)
    return _outer(Tree(clean_link_labels(html)).root.children[0])


def plain(s):
    return re.sub(r"\*+", "", s).replace("→", "").strip()


def card(r, level):
    title = r["title"].strip()
    desc = plain(r["description"])
    excerpt = desc if len(desc) <= 170 else desc[:167].rsplit(" ", 1)[0] + "…"
    country = ", ".join(r["countries"])
    types = r["types"]
    filter_types = (
        r.get("genres", types) if r.get("collection") == "datasets" else types
    )
    rid = r["id"]
    img = r.get("image") or BASE + r.get("thumbnail_asset", "images/" + rid + ".png")
    search = " ".join(
        [
            title,
            r["subtitle"],
            r["description"],
            country,
            " ".join(types),
            r["languages"],
            " ".join(r.get("institutions", [])),
            " ".join(r.get("genres", [])),
            " ".join(r.get("formats", [])),
        ]
    ).lower()
    alt = escape(r.get("thumbnail_alt", ""), quote=True)
    visual = (
        f'<img src="{img}" alt="{alt}" loading="lazy" width="640" height="400">'
        if r.get("image") or r.get("thumbnail")
        else '<div class="catalogue-title-image">'
        + icon("file-text")
        + "<span>"
        + escape(r.get("thumbnail_label", "Teikas"))
        + "</span><small>"
        + escape(r.get("thumbnail_caption", r["title"]))
        + "</small></div>"
    )
    tags = "".join(
        '<span class="catalogue-tag" data-filter-kind="type">'
        + escape(value)
        + "</span>"
        for value in types
    )
    tags += "".join(
        '<span class="catalogue-tag" data-filter-kind="genre">'
        + escape(value)
        + "</span>"
        for value in r.get("genres", [])
        if value not in types
    )
    credit = escape(r.get("thumbnail_credit", ""))
    detail_body = resource_detail(r)
    for label, values, kind in [
        ("Type", types, "type"),
        ("Genres", r.get("genres", []), "genre"),
    ]:
        if values:
            pills = "".join(
                '<span class="catalogue-tag" data-filter-kind="'
                + kind
                + '">'
                + escape(value)
                + "</span>"
                for value in values
            )
            detail_body = re.sub(
                r"(<dt>" + label + r"</dt><dd>).*?(</dd>)",
                lambda m: (
                    m[1] + '<span class="catalogue-type">' + pills + "</span>" + m[2]
                ),
                detail_body,
                flags=re.S,
            )
    detail_visual = visual + (
        "<figcaption>" + credit + "</figcaption>" if credit else ""
    )
    return render_template(
        "resource-card.html",
        resource_id=rid,
        countries_json=escape(json.dumps(r["countries"]), quote=True),
        types_json=escape(json.dumps(filter_types), quote=True),
        search_text=escape(search, quote=True),
        title_attribute=escape(title, quote=True),
        visual=visual,
        country=escape(country),
        heading_level=level,
        title=escape(title),
        excerpt=escape(excerpt),
        tags=tags,
        open_icon=icon("chevron-right"),
        detail_visual=detail_visual,
        detail_body=detail_body,
    )


def gallery(mode, records=None, collection="archives"):
    rows = records if records is not None else globals()["rows"]
    active = lambda group: ' aria-current="page"' if group == collection else ""
    navigation = (
        '<nav class="resource-collections" aria-label="Digital resource collections"><a href="'
        + BASE
        + 'resources/digital-resources/"'
        + active("archives")
        + ">"
        + icon("globe")
        + 'Digital archives &amp; collections</a><a href="'
        + BASE
        + 'resources/datasets/"'
        + active("datasets")
        + ">"
        + icon("file-text")
        + "Datasets</a></nav>"
    )
    sort_options = '<option value="random">Random</option><option value="az">A–Z</option><option value="za">Z–A</option>'
    countries = sorted({x for r in rows for x in r["countries"]})
    types = sorted(
        {
            x
            for r in rows
            for x in (r.get("genres", []) if collection == "datasets" else r["types"])
        }
    )
    group = lambda label, values, attr: (
        "<fieldset><legend>"
        + label
        + '</legend><div class="filter-options">'
        + "".join(
            '<label><input type="checkbox" '
            + attr
            + ' value="'
            + escape(v, quote=True)
            + '"><span>'
            + escape(v)
            + "</span></label>"
            for v in values
        )
        + '</div><p class="filter-scroll-hint" hidden>'
        + icon("chevron-down")
        + "<span>Scroll for more</span></p></fieldset>"
    )
    default_view = "list" if collection == "datasets" else "grid"
    search_label = (
        "Find a dataset" if collection == "datasets" else "Find a digital resource"
    )
    search_placeholder = (
        "Search datasets, genres and languages…"
        if collection == "datasets"
        else "Search resources, collections and tools…"
    )
    filters = group("Country", countries, "data-country") + group(
        "Genre" if collection == "datasets" else "Resource type", types, "data-type"
    )
    return render_template(
        "resource-catalogue.html",
        navigation=navigation,
        mode=mode,
        collection=collection,
        search_icon=icon("search"),
        search_label=search_label,
        search_placeholder=search_placeholder,
        sort_options=sort_options,
        grid_pressed=str(default_view == "grid").lower(),
        grid_icon=icon("grid-2x2"),
        list_pressed=str(default_view == "list").lower(),
        list_icon=icon("list"),
        filters_open="open" if mode == "full" else "",
        filters_icon=icon("sliders-horizontal"),
        filters=filters,
        clear_icon=icon("x"),
        default_view=default_view,
        cards="".join((card(r, 3 if mode == "home" else 2) for r in rows)),
        all_resources_link='<a class="text-link catalogue-all" href="'
        + BASE
        + 'resources/digital-resources/">View all digital resources '
        + icon("arrow-right")
        + "</a>"
        if mode == "home"
        else "",
        copy_icon=icon("link"),
        close_icon=icon("x"),
    )


def build():
    # Static preview assets retain their public paths; rendered HTML comes from memory.
    for static_root in (
        ROOT / "public/previews/proportion-review",
        ROOT / "src/assets/previews/proportion-review",
    ):
        for source in static_root.rglob("*"):
            if (
                source.is_file()
                and source.suffix != ".html"
                and source.name != "AUDIT.md"
            ):
                dest = DEST / source.relative_to(static_root)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
    for current in [
        "index.html",
        "news/index.html",
        "archives/index.html",
        "resources/digital-resources/index.html",
        "resources/datasets/index.html",
        "publications/index.html",
    ]:
        source_current = (
            "resources/digital-resources/index.html"
            if current == "resources/datasets/index.html"
            else current
        )
        content = read_html(SOURCE / source_current).replace(
            "/previews/proportion-review/", BASE
        )
        content = content.replace(">Resources</a>", ">Digital resources</a>")
        css_version = hashlib.sha256((DEST / "catalogue.css").read_bytes()).hexdigest()[
            :10
        ]
        js_version = hashlib.sha256((DEST / "catalogue.js").read_bytes()).hexdigest()[
            :10
        ]
        content = content.replace(
            "</head>",
            '<link rel="stylesheet" href="'
            + BASE
            + "catalogue.css?v="
            + css_version
            + '"><script src="'
            + BASE
            + "catalogue.js?v="
            + js_version
            + '" defer></script></head>',
        )
        if current == "index.html":
            oldsection = re.search(
                r'<section id="resources".*?</section>', content, re.S
            )
            section = f'''<section id="resources" class="landing-section landing-resources" aria-label="Digital resources and publications"><div class="section-inner"><div class="resource-gateways"><article class="resource-gateway" aria-labelledby="resources-title"><header class="gateway-heading"><p class="eyebrow">Datasets, collections &amp; tools</p><h2 id="resources-title">Digital resources</h2></header><div class="gateway-detail-grid"><div class="gateway-media"><div class="gateway-visual gateway-network" data-archive-graph><canvas role="img" aria-label="A deep, slowly moving network connecting text, audio, images and film archives"></canvas></div></div><div class="gateway-copy"><p>Digital folklore archives, collections, and tools.</p><a class="text-link" href="{BASE}resources/digital-resources/">View all digital resources {icon("arrow-right")}</a></div></div></article><article class="resource-gateway" aria-labelledby="publications-title"><header class="gateway-heading"><p class="eyebrow">Books &amp; research</p><h2 id="publications-title">Publications</h2></header><div class="gateway-detail-grid"><div class="gateway-media"><div class="gateway-visual gateway-book"><img src="{BASE}visions-and-traditions-full.png" alt="Visions and Traditions book cover" width="663" height="1024" loading="lazy"></div></div><div class="gateway-copy"><p>Visions and Traditions. Knowledge Production and Tradition Archives</p><a class="text-link" href="{BASE}publications/">Explore publications {icon("arrow-right")}</a></div></div></article></div></div></section>'''
            content = (
                content[: oldsection.start()] + section + content[oldsection.end() :]
            )
        if current in [
            "resources/digital-resources/index.html",
            "resources/datasets/index.html",
        ]:
            start = content.index(
                '<div class="resource-directory" data-resource-directory>'
            )
            end = content.find('<div class="dataset-downloads">', start)
            if end < 0:
                end = content.index("</main>", start)
            content = (
                content[:start]
                + gallery(
                    "full",
                    dataset_rows
                    if current == "resources/datasets/index.html"
                    else rows,
                    "datasets"
                    if current == "resources/datasets/index.html"
                    else "archives",
                )
                + content[end:]
            )
            if current == "resources/datasets/index.html":
                content = content.replace(
                    "<title>Digital resources", "<title>Datasets"
                ).replace("<h1>Digital resources</h1>", "<h1>Datasets</h1>")
                content = re.sub(
                    r'<div class="prose catalogue-intro">.*?</div>',
                    '<div class="prose catalogue-intro"><p>Folklore corpora and reusable research data.</p></div>',
                    content,
                    count=1,
                    flags=re.S,
                )
                content = content.replace(
                    "data/digital-resources.json", "data/folklore-datasets.json"
                ).replace("data/digital-resources.csv", "data/folklore-datasets.csv")
        content = content.replace(
            BASE + "review.css" + '"',
            BASE
            + "review.css?v="
            + hashlib.sha256((DEST / "review.css").read_bytes()).hexdigest()[:10]
            + '"',
        )
        dest = DEST / current
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_html(dest, clean_link_labels(content))
    (DEST / "SOURCE.md").write_text(
        "Catalogue pattern adapted from digitalhumanities.lv ResourceDirectory.astro, verified in GitHub Desktop (digitalhumanities.lv repository, main branch). Original component read only. Static adaptation uses existing Tradition Archives catalogue dataset, including the requested SLS resources. New scan candidates are not silently published.\nReference component: "
        + "work/ResourceDirectory.reference.astro"
        + "\n"
    )
    print("Built visual catalogue preview with", len(rows), "records.")
