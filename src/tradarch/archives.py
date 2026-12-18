"""Build the directory from the supplied source pages, keeping their descriptions."""

import json, re, unicodedata
from html import escape
from .source_parser import Tree

# City centres, not institution entrances. The public UI explicitly labels this precision.
CITIES = {
    "belarus": [("Minsk", 53.90, 27.56)],
    "canada": [("Edmonton", 53.55, -113.49)],
    "denmark": [("Copenhagen", 55.68, 12.57)],
    "estonia": [("Tartu", 58.38, 26.73)],
    "finland": [("Helsinki", 60.17, 24.94)],
    "france": [("Mâcon", 46.31, 4.83)],
    "greece": [("Athens", 37.98, 23.73)],
    "iceland": [("Reykjavík", 64.15, -21.94)],
    "ireland": [("Dublin", 53.35, -6.26)],
    "israel": [("Haifa", 32.79, 34.99)],
    "italy": [("Rome", 41.90, 12.50)],
    "latvia": [("Riga", 56.95, 24.11)],
    "lithuania": [("Vilnius", 54.69, 25.28)],
    "netherlands": [("Amsterdam", 52.37, 4.90)],
    "norway": [("Oslo", 59.91, 10.75)],
    "sweden": [("Lund", 55.70, 13.19)],
    "uk": [("Aberdeen", 57.15, -2.09), ("London", 51.51, -0.13)],
    "us": [("Boston", 42.36, -71.06), ("Orono", 44.88, -68.67)],
}


def normal(s):
    return "".join(
        c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
    ).lower()


def build_archives(
    site, sources, paths, sections, clean, rel, page_link, write_page, icon
):
    key_map = json.loads((sources.parent / "archive_keys.json").read_text())
    entries = []
    countries = {}
    country_groups = {}
    for path in paths:
        if not path.startswith("/archives/"):
            continue
        code = path.rsplit("/", 1)[1]
        tree = Tree(
            (sources / (path.strip("/").replace("/", "__") + ".html")).read_text()
        )
        country = tree.root.find(lambda n: n.tag == "h1").text().strip()
        countries[code] = country.removeprefix("The ")
        groups = []
        current = None
        for section in sections(tree):
            headings = [
                n for n in section.walk() if n.tag in ("h1", "h2") and n.text().strip()
            ]
            title = headings[0] if len(headings) == 1 else None
            if (
                title
                and section.text().strip() == title.text().strip()
                and title.text().strip().isupper()
            ):
                raw = title.text().strip()
                slug = re.sub("[^a-z0-9]+", "-", normal(raw)).strip("-")
                name = raw.title()
                name = re.sub(
                    r"\b(Of|The|And|At|For|In)\b", lambda m: m[0].lower(), name
                )
                name = name[0].upper() + name[1:]
                current = {
                    "id": slug,
                    "name": name,
                    "original_name": raw,
                    "country": countries[code],
                    "country_code": code,
                    "path": path,
                    "sections": [],
                    "title_section": section,
                    "title_node": title,
                }
                current["key"] = key_map[slug]["key"]
                current["link_kind"] = key_map[slug]["kind"]
                current["link_source"] = key_map[slug]["source"]
                if code == "netherlands":
                    current["name"] = "Meertens Institute"
                groups.append(current)
            elif current and section.text().strip():
                current["sections"].append(section)
        if not groups:
            raise ValueError("No archive entries extracted: " + path)
        for i, item in enumerate(groups):
            text = " ".join(s.text() for s in item["sections"])
            labels = {"Collections", "Web", "Address", "Email", "Database"}
            native = next(
                (
                    n.text().strip()
                    for s in item["sections"]
                    for n in s.walk()
                    if n.tag == "h3"
                    and n.text().strip()
                    and n.text().strip() not in labels
                ),
                "",
            )
            item["native_name"] = native
            locations = CITIES[code]
            location = locations[min(i, len(locations) - 1)]
            item["locations"] = [
                {
                    "city": location[0],
                    "lat": location[1],
                    "lng": location[2],
                    "precision": "city",
                }
            ]
            if code == "finland" and "Vaasa" in text:
                item["locations"].append(
                    {"city": "Vaasa", "lat": 63.10, "lng": 21.62, "precision": "city"}
                )
            item["search"] = normal(
                item["name"]
                + " "
                + native
                + " "
                + item["country"]
                + " "
                + text
                + " "
                + " ".join(l["city"] for l in item["locations"])
            )
            entries.append(item)
        country_groups[path] = groups
    # Independently sourced additions are kept apart from the migrated descriptions.
    additions_file = sources.parent / "archive-additions.json"
    if additions_file.exists():
        for addition in json.loads(additions_file.read_text()):
            item = {k: v for k, v in addition.items() if k != "content_html"}
            tree = Tree(addition["content_html"])
            item["sections"] = [n for n in tree.root.walk() if n.tag == "section"]
            title_tree = Tree(
                "<section><h2>" + escape(item["original_name"]) + "</h2></section>"
            )
            item["title_section"] = title_tree.root.find(lambda n: n.tag == "section")
            item["title_node"] = title_tree.root.find(lambda n: n.tag == "h2")
            item["search"] = normal(
                item["name"]
                + " "
                + item["native_name"]
                + " "
                + item["country"]
                + " "
                + tree.root.text()
            )
            entries.append(item)
            countries[item["country_code"]] = item["country"]
            country_groups.setdefault(item["path"], []).append(item)
    entries.sort(key=lambda e: re.sub(r"^the ", "", normal(e["name"])))
    public = [
        {
            k: v
            for k, v in e.items()
            if k not in ("sections", "title_section", "title_node", "path")
        }
        | {"url": "#" + e["key"]}
        for e in entries
    ]
    (site / "assets/archives.json").write_text(
        json.dumps(public, ensure_ascii=False, indent=2)
    )
    (site / "assets/archive-links.json").write_text(
        json.dumps(
            {
                e["key"]: {
                    "name": e["name"],
                    "kind": e["link_kind"],
                    "source": e["link_source"],
                }
                for e in entries
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    rows = ""
    for e in entries:
        loc = " / ".join(l["city"] for l in e["locations"])
        key = e["key"]
        body = "".join(clean(s, "/archives") for s in e["sections"])
        if key == "NEG":
            body = re.sub(
                r"<h2([^>]*)>(PO Box 720.*?)</h2>", r"<p\1>\2</p>", body, flags=re.S
            )
        # Imported address lines are separate paragraphs; keep them visually together.
        chunks = re.split(r"(<h[1-6]\b[^>]*>.*?</h[1-6]>)", body, flags=re.S)
        compact = False
        for index, chunk in enumerate(chunks):
            if re.match(r"<h[1-6]\b", chunk):
                label = re.sub(r"<[^>]+>", "", chunk).strip().lower()
                compact = label in (
                    "address",
                    "contact",
                    "contacts",
                    "contact information",
                    "email",
                    "web",
                )
            elif compact:
                chunks[index] = re.sub(
                    r"<p(?=[ >])", '<p class="archive-contact-line"', chunk
                )
        body = "".join(chunks)
        body = re.sub(r'id="([^"]+)"', lambda m: 'id="' + key + "-" + m[1] + '"', body)
        body = re.sub(
            r'href="#([^"]+)"', lambda m: 'href="#' + key + "-" + m[1] + '"', body
        )
        rows += f'''<li class="archive-entry" data-archive-id="{e["id"]}" data-country="{e["country_code"]}" data-search="{escape(e["search"] + " " + key.lower(), quote=True)}">
<details class="archive-record" id="{key}" data-key="{key}"><summary>
<span class="archive-place"><strong>{escape(e["country"])}</strong><span>{escape(loc)}</span></span>
<span class="archive-title"><span class="archive-title-line"><span class="archive-name">{escape(e["name"])}</span><button type="button" class="copy-archive-link" data-copy-archive="{key}" data-copy-tooltip="Copy" aria-label="Copy link to {escape(e["name"], quote=True)}">{icon("link")}</button></span>{f'<span class="archive-native">{escape(e["native_name"])}</span>' if e["native_name"] else ""}</span>
<span class="archive-toggle">{icon("chevron-down")}</span></summary>
<div class="archive-expanded"><span class="sr-only" role="status" aria-live="polite" data-copy-status></span>
<div class="prose archive-description">{body}</div><button type="button" class="collapse-record" data-collapse-archive="{key}">{icon("chevron-down")} Collapse</button></div></details>
</li>'''
    options = "".join(
        f'<option value="{k}">{escape(v)}</option>'
        for k, v in sorted(countries.items(), key=lambda kv: kv[1])
    )
    content = f'''<main class="shell directory" id="main">
<header class="page-heading directory-heading"><p class="eyebrow">SIEF Working Group on Archives</p><h1>Archives <span>&amp; map</span></h1>
<p class="directory-intro">Explore folklore, ethnology and oral history collections across the network.</p></header>
<form class="directory-filters" role="search" aria-label="Find an archive" data-archive-filters>
<div class="search-field"><label for="archive-query">Find an archive</label><input id="archive-query" name="q" type="search" placeholder="Name, place or collection…" autocomplete="off"></div>
<div class="country-field"><label for="archive-country">Country</label><select id="archive-country" name="country"><option value="">All countries</option>{options}</select></div>
<button type="reset" class="filter-reset">Clear filters</button></form>
<div class="directory-toolbar"><div class="view-switch" role="group" aria-label="Directory view"><button type="button" data-view="list" aria-pressed="true">{icon("list")} List</button><button type="button" data-view="map" aria-pressed="false">{icon("map")} Map</button></div>
<p data-result-count role="status" aria-live="polite">{len(entries)} archives · {len(countries)} countries</p></div>
<section class="directory-map-panel" data-map-panel hidden aria-label="Map of archives"><div id="archive-map" class="archive-map" role="region" aria-label="Interactive map. Choose a marker to explore its archives."></div>
<p class="map-note">Drag to move, scroll or pinch to zoom.</p><p data-map-error hidden role="status">The map could not be loaded. All archives remain available in the list below.</p></section>
<div class="archive-list-toolbar"><div class="expand-controls"><button type="button" data-expand-all>{icon("chevrons-up-down")} Expand all</button><button type="button" data-collapse-all>{icon("chevrons-down-up")} Collapse all</button></div></div>
<div class="archive-column-labels"><button type="button" class="archive-sort-heading" data-archive-sort="country" aria-label="Sort by country, A to Z">Country / city {icon("chevrons-up-down")}</button><button type="button" class="archive-sort-heading" data-archive-sort="archive" aria-label="Sort by archive, A to Z">Archive {icon("chevrons-up-down")}</button><span></span></div><span class="sr-only" role="status" data-sort-status></span><ul class="archive-results" data-archive-results>{rows}</ul>
<div class="empty-results" data-empty hidden><h2>No archives found</h2><p>Try another name, place or collection, or clear the country filter.</p><button type="button" data-clear-filters>Clear filters</button></div>
<aside class="directory-contribute"><h2>Is your archive missing?</h2><p>To add an archive or update a listing, <a href="mailto:traditionarchives@gmail.com">send us the details {icon("arrow-up-right")}</a>.</p></aside>
<noscript><p>The full directory is shown above. Enable JavaScript to search, filter or use the map.</p></noscript>
<script src="{rel("/archives", "assets/vendor/leaflet/leaflet.js")}" defer></script><link rel="stylesheet" href="{rel("/archives", "assets/vendor/leaflet/leaflet.css")}">
<script src="{rel("/archives", "assets/js/archives.js")}" defer></script></main>'''
    write_page("/archives", "Archives & map", content)
    for path, groups in country_groups.items():
        country = countries[path.rsplit("/", 1)[1]]
        toc = ""
        if len(groups) > 1:
            toc = (
                '<nav class="archive-local-nav" aria-label="Archives in '
                + escape(country)
                + '">'
                + "".join(
                    f'<a href="#{e["id"]}">{escape(e["name"])} {icon("arrow-up-right")}</a>'
                    for e in groups
                )
                + "</nav>"
            )
        body = ""
        for e in groups:
            title_anchors = clean(e["title_section"], path, e["title_node"])
            if e["title_node"].attrs.get("id"):
                title_anchors += (
                    '<span id="'
                    + escape(e["title_node"].attrs["id"], quote=True)
                    + '"></span>'
                )
            body += (
                f'<article class="archive-profile" id="{e["id"]}">{title_anchors}<h2>{escape(e["name"])}</h2><div class="prose">'
                + "".join(clean(s, path) for s in e["sections"])
                + "</div></article>"
            )
        aliases = {}
        for e in groups:
            aliases[e["id"]] = e["key"]
            aliases[e["key"]] = e["key"]
            for section in [e["title_section"]] + e["sections"]:
                for node in section.walk():
                    if node.attrs.get("id"):
                        aliases[node.attrs["id"]] = e["key"]
        target = page_link(path, "/archives") + "?country=" + path.rsplit("/", 1)[1]
        body += (
            "<script>const keys="
            + json.dumps(aliases)
            + ';let fragment="";try{fragment=decodeURIComponent(location.hash.slice(1))}catch(e){}const target='
            + json.dumps(target)
            + ';location.replace(target+(keys[fragment]?"#"+keys[fragment]:""));</script>'
        )
        write_page(
            path,
            country,
            f'''<main class="shell" id="main"><header class="page-heading"><a class="back-link" href="{page_link(path, "/archives")}">{icon("arrow-left")} Archives &amp; map</a><p class="eyebrow">Archive directory</p><h1>{escape(country)}</h1></header>{toc}{body}</main>''',
        )
    # Preserve the old Map route without maintaining a separate embedded map.
    write_page(
        "/map",
        "Archives & map",
        f'''<main class="shell" id="main"><header class="page-heading"><h1>Archives &amp; map</h1></header><p><a class="text-link" href="{page_link("/map", "/archives")}?view=map">Explore the archive map {icon("arrow-up-right")}</a></p><script>location.replace({json.dumps(page_link("/map", "/archives") + "?view=map")})</script></main>''',
    )
    return len(entries), len(countries)
