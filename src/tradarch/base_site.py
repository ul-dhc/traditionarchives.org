from .pages import write_html
from pathlib import Path
from html import escape
from urllib.parse import urlparse, urlunparse, parse_qs
import hashlib, json, posixpath, re, unicodedata, xml.etree.ElementTree as ET, shutil
from .source_parser import Tree, Node
from .archives import build_archives
from .landing import build_landing
from .resources import build_resources, clean_link_labels
from .links import external_tabs
from .experience import build_experience
from .dataset import prepare_dataset

from .config import CONTENT as WORK, OUTPUT as SITE, IMPORTED as SOURCES, ICONS

ASSETS = json.loads((WORK / "assets_manifest.json").read_text())
PATHS = json.loads((SOURCES / "paths.json").read_text())
BASE = "https://www.traditionarchives.org"
LANDING_ROUTES = {
    "about": "about",
    "about/board": "board",
    "contacts": "contacts",
    "resources": "resources",
}
PAGE_ROUTES = {
    "resources/books": "publications",
    "tradition-archives-meet-digital-humanities": "news#workshop-1",
    "tradition-archives-meet-digital-humanities-2nd-workshop": "news#workshop-2",
}


def rel(current, target):
    parent = current.strip("/")
    return posixpath.relpath(target, parent or ".")


def page_link(current, path):
    parts = urlparse(path)
    if parts.netloc and parts.netloc not in (
        "www.traditionarchives.org",
        "traditionarchives.org",
    ):
        return path
    target = parts.path.strip("/")
    if not target:
        return (
            (("" if not current else rel(current, "index.html")) + "#" + parts.fragment)
            if parts.fragment
            else rel(current, "index.html")
        )
    if target in PAGE_ROUTES:
        dest, _, anchor = PAGE_ROUTES[target].partition("#")
        return rel(current, dest + "/index.html") + (
            "#" + (parts.fragment or anchor) if parts.fragment or anchor else ""
        )
    if target in LANDING_ROUTES:
        return (
            (rel(current, "index.html") if current else "")
            + "#"
            + (parts.fragment or LANDING_ROUTES[target])
        )
    if "/" + target not in PATHS and target not in ("credits", "publications"):
        return BASE + parts.path + ("#" + parts.fragment if parts.fragment else "")
    return rel(current, target + "/index.html") + (
        "#" + parts.fragment if parts.fragment else ""
    )


def url_link(current, url):
    parts = urlparse(url)
    if parts.netloc in ("www.google.com", "google.com") and parts.path == "/url":
        url = parse_qs(parts.query).get("q", [url])[0]
        parts = urlparse(url)
    if parts.scheme not in ("", "https", "http", "mailto", "tel"):
        return "#"
    if url.startswith("#"):
        return url
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/") or parts.netloc in (
        "www.traditionarchives.org",
        "traditionarchives.org",
    ):
        return page_link(current, url)
    return url


def icon(name):
    return f'<svg class="lucide" aria-hidden="true" focusable="false"><use href="#icon-{name}"/></svg>'


def link_directions(content):
    def update(match):
        opening, href, body = match.groups()
        if not re.search(r"#icon-arrow-(?:up-)?right", body):
            return match[0]
        destination = urlparse(href)
        external = bool(
            destination.hostname
            and destination.hostname
            not in (
                "traditionarchives.org",
                "www.traditionarchives.org",
                "localhost",
                "127.0.0.1",
            )
        )
        name = (
            "mail"
            if destination.scheme == "mailto"
            else "arrow-up-right"
            if external
            else "arrow-right"
        )
        body = re.sub(r"#icon-arrow-(?:up-)?right", f"#icon-{name}", body)
        return opening + body + "</a>"

    return re.sub(
        r'(<a\b[^>]*\bhref="([^"]*)"[^>]*>)(.*?)</a>', update, content, flags=re.S
    )


def svg_symbols():
    symbols = ""
    for file in sorted((ICONS).glob("*.svg")):
        root = ET.fromstring(file.read_text())
        for node in root.iter():
            node.tag = node.tag.split("}")[-1]
        symbols += (
            f'<symbol id="icon-{file.stem}" viewBox="0 0 24 24">'
            + "".join(ET.tostring(child, encoding="unicode") for child in root)
            + "</symbol>"
        )
    return (
        '<svg class="sr-only" aria-hidden="true" focusable="false"><defs>'
        + symbols
        + "</defs></svg>"
    )


def header(current):
    items = [
        ("News", "/news"),
        ("Archives & map", "/archives"),
        ("Digital Resources", "/resources/digital-resources"),
        ("About", "/about"),
        ("Board", "/about/board"),
        ("Contacts", "/contacts"),
    ]
    active = (
        "/archives"
        if current == "/archives" or current.startswith("/archives/")
        else ""
    )
    nav = "".join(
        f'<a href="{page_link(current, p)}"'
        + (' aria-current="page"' if p == active else "")
        + f">{label}</a>"
        for label, p in items
    )
    return f'''<a href="#main" class="skip-link">Skip to content</a>{svg_symbols()}
<header class="site-header shell">
<a class="brand" href="{page_link(current, "/")}">traditionarchives.org</a>

<button type="button" class="menu-button" data-menu-toggle aria-controls="site-navigation" aria-expanded="false" aria-label="Open navigation">{icon("menu")}</button>
<nav class="site-nav" id="site-navigation" aria-label="Main navigation" data-open="false">{nav}</nav>
<div class="reading-controls" role="group" aria-label="Reading preferences">
<button type="button" class="text-size-button" data-size-toggle aria-label="Increase text size. Current size: default.">A+</button>
<button type="button" class="icon-button" data-theme-toggle aria-label="Light mode. Switch to dark mode." title="Light mode. Switch to dark mode."><svg aria-hidden="true"><use href="#icon-moon"/></svg></button>
</div>
<span class="sr-only" role="status" aria-live="polite" data-reading-status></span>
</header>'''


def footer(current):
    return f'''<footer class="site-footer shell"><div class="footer-affiliation"><a class="sief-logo-link" href="https://www.siefhome.org/" aria-label="SIEF – International Society for Ethnology and Folklore"><img src="{rel(current, "assets/images/sief-logo.png")}" width="160" height="88" alt="SIEF" loading="lazy"></a><p><a class="working-group-link" href="https://www.siefhome.org/wg/arch/">SIEF Working Group on Archives {icon("arrow-up-right")}</a></p></div><nav aria-label="Footer"><a href="{page_link(current, "/about/board")}">Board</a><a class="footer-web-link" href="https://www.facebook.com/groups/1484660308520770">{icon("globe")}Facebook Group</a><a href="#top">Back to top {icon("arrow-up")}</a></nav><p class="footer-credit">Website by <a href="https://dhc.lu.lv/#en" target="_blank" rel="noopener noreferrer">University of Latvia Digital Humanities Center {icon("arrow-up-right")}</a></p></footer>'''


def document(
    current,
    title,
    content,
    description="Tradition archives, folklore archives, ethnographic archives, cultural archives. SIEF Working Group on Archives.",
):
    content = link_directions(content)
    css = rel(current, "assets/css/site.css")
    js = rel(current, "assets/js/site.js")
    html = f'''<!doctype html>
<html lang="en" data-theme="light" id="top"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Tradition Archives</title>
<meta name="description" content="{escape(description, quote=True)}"><meta name="theme-color" content="#fcfbf8">
<link rel="icon" href="{rel(current, "assets/favicon.svg")}?v=green-dot-2" type="image/svg+xml">
<script>try{{var mode=localStorage.getItem('tradition-archives-appearance');if(!['light','dark','high-contrast'].includes(mode)){{var oldTheme=localStorage.getItem('tradition-archives-theme'),oldContrast=localStorage.getItem('tradition-archives-contrast');mode=oldContrast==='high'||(oldContrast===null&&matchMedia('(prefers-contrast: more)').matches)?'high-contrast':oldTheme==='dark'?'dark':'light';if(oldTheme!==null||oldContrast!==null)localStorage.setItem('tradition-archives-appearance',mode)}}document.documentElement.dataset.appearance=mode;document.documentElement.dataset.theme=mode==='light'?'light':'dark';document.documentElement.dataset.contrast=mode==='high-contrast'?'high':'standard'}}catch(e){{}}</script>
<link rel="stylesheet" href="{css}"><script src="{js}" defer></script>
<link rel="stylesheet" href="{rel(current, "assets/css/landing.css")}">
<link rel="stylesheet" href="{rel(current, "assets/css/directions.css")}">
<link rel="stylesheet" href="{rel(current, "assets/css/editorial.css")}">
<script src="{rel(current, "assets/js/landing.js")}" defer></script>
<script src="{rel(current, "assets/js/archive-graph.js")}" defer></script>
</head><body data-direction="a">{header(current)}{content}{footer(current)}</body></html>'''
    # Version local styles so a refreshed preview cannot keep an older layout.
    html = re.sub(
        r'(href="[^"]*assets/css/([^"?]+\.css))"',
        lambda m: (
            m[1]
            + "?v="
            + hashlib.sha256((SITE / "assets/css" / m[2]).read_bytes()).hexdigest()[:10]
            + '"'
        ),
        html,
    )
    html = re.sub(
        r'(src="[^"]*assets/js/([^"?]+\.js))"',
        lambda m: (
            m[1]
            + "?v="
            + hashlib.sha256((SITE / "assets/js" / m[2]).read_bytes()).hexdigest()[:10]
            + '"'
        ),
        html,
    )
    return clean_link_labels(external_tabs(html))


def write_page(current, title, content):
    dest = SITE / current.strip("/") / "index.html" if current else SITE / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    write_html(dest, document(current, title, content))


def link(label, href):
    return f'<a class="text-link" href="{href}">{label} <span class="arrow">{icon("arrow-up-right")}</span></a>'


def home():
    original = Tree((SOURCES / "news.html").read_text())
    intro_section = next(
        n
        for n in original.root.walk()
        if n.tag == "section"
        and "we are known by many names" in " ".join(n.text().split())
    )
    intro = " ".join(intro_section.text().split()).split("Read more")[0].strip()
    content = f'''<main class="shell" id="main">
<section class="home-hero" aria-labelledby="home-title"><h1 class="home-title" id="home-title">Tradition<span>Archives</span></h1>
<div class="hero-copy"><p class="eyebrow"><a class="working-group-link" href="https://www.siefhome.org/wg/arch/">SIEF Working Group on Archives {icon("arrow-up-right")}</a></p><p class="lead">{escape(intro)}</p>
<div class="text-links">{link("Meet the network", page_link("", "/about"))}{link("Explore the map", page_link("", "/archives") + "?view=map")}</div></div></section>
<figure><img class="hero-image" src="assets/images/listening-concept.png" width="1007" height="347" alt="A woman listens as an older woman shares a story, with a recorder on the garden table." fetchpriority="high"><figcaption class="hero-caption">Listening, recording, sharing</figcaption></figure>
<section class="network-news" aria-labelledby="network-title"><h2 id="network-title" class="eyebrow">From the network</h2><div class="news-layout">
<article><h3 class="feature-title"><a href="https://www.hsozkult.de/event/id/event-156963">Tradition Archives<br>in Motion</a></h3><p class="news-meta">2026 · Freiburg, Germany</p><p class="news-summary">New perspectives on digitisation, access and community engagement across the network.</p><div class="text-links">{link("Digital resources", page_link("", "/resources/digital-resources"))}{link("All news", page_link("", "/news"))}</div></article>
<article class="secondary-news"><h3><a href="{page_link("", "/news#h.rbnn20ta1mh4_l")}">From Folklore Collections to Digital Research Infrastructures</a></h3><p class="news-meta">2025 · DARIAH, Göttingen</p>{link("Read more", page_link("", "/news#h.rbnn20ta1mh4_l"))}</article>
</div></section></main>'''
    write_page("", "Home", content)
    return content


ALLOWED = {
    "p",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "a",
    "strong",
    "b",
    "em",
    "i",
    "br",
    "sup",
    "sub",
    "table",
    "thead",
    "tbody",
    "tr",
    "td",
    "th",
    "blockquote",
    "hr",
}
DROP = {"script", "style", "svg", "button", "input", "noscript"}


def clean(n, current, skip=None):
    if isinstance(n, str):
        value = escape(n)
        for glyph, name in [
            ("📍", "map-pin"),
            ("📄", "file-text"),
            ("✉️", "mail"),
            ("🔗", "link"),
            ("→", "arrow-right"),
            ("↗", "arrow-up-right"),
        ]:
            value = value.replace(glyph, icon(name))
        return value
    if n is skip or n.tag in DROP or n.attrs.get("aria-hidden") == "true":
        return ""
    if n.tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not n.text().strip():
        return (
            '<span id="' + escape(n.attrs["id"], quote=True) + '"></span>'
            if n.attrs.get("id")
            else ""
        )
    if n.tag == "img":
        src = n.attrs.get("src", "")
        local = ASSETS.get(src)
        if not local:
            return ""
        alt = escape(n.attrs.get("alt", ""), quote=True)
        return f'<figure><img src="{rel(current, "assets/images/" + local)}" alt="{alt}" loading="lazy" decoding="async"></figure>'
    if n.tag == "iframe":
        return ""
    children = "".join(clean(c, current, skip) for c in n.children)
    if n.tag not in ALLOWED:
        anchor = (
            '<span id="' + escape(n.attrs["id"], quote=True) + '"></span>'
            if n.attrs.get("id")
            else ""
        )
        return anchor + children
    if not children.strip() and n.tag not in ("br", "hr"):
        return ""
    tag = "h2" if n.tag == "h1" else n.tag
    attrs = ""
    if n.attrs.get("id"):
        attrs += ' id="' + escape(n.attrs["id"], quote=True) + '"'
    if tag == "a":
        href = n.attrs.get("href")
        if not href:
            return children
        attrs += ' href="' + escape(url_link(current, href), quote=True) + '"'
        if children.strip() == "Website":
            attrs += ' class="contact-link"'
            children = icon("globe") + children
    if tag in ("td", "th"):
        for attr in ("colspan", "rowspan"):
            if n.attrs.get(attr, "").isdigit():
                attrs += f' {attr}="{n.attrs[attr]}"'
    return (
        f"<{tag}{attrs}>" + children + (f"</{tag}>" if tag not in ("br", "hr") else "")
    )


def sections(tree):
    for section in (n for n in tree.root.walk() if n.tag == "section"):
        if "LB7kq" in section.attrs.get("class", "").split():
            continue
        if (
            section.text()
            .strip()
            .startswith("SIEF Working Group on ArchivesFacebook Group")
        ):
            continue
        yield section


def generic(path, source):
    t = Tree(source)
    first = t.root.find(lambda n: n.tag == "h1")
    title = (
        first.text().strip() if first else path.split("/")[-1].replace("-", " ").title()
    )
    if path == "/news":
        title = "News"
    body = ""
    for s in sections(t):
        result = clean(s, path, first)
        if result.strip():
            body += '<section class="migrated-section">' + result + "</section>"
    if path == "/map":
        body += '<iframe src="https://www.google.com/maps/d/embed?mid=1441n1ZbDofGqHqVqeGQ_NAgDnWk" title="Map of tradition archives around the world" loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe>'
        body += '<p><a href="https://www.google.com/maps/d/viewer?mid=1441n1ZbDofGqHqVqeGQ_NAgDnWk">Open the map in Google My Maps ↗</a></p>'
    content = f'<main class="shell" id="main"><header class="page-heading"><p class="eyebrow">SIEF Working Group on Archives</p><h1>{escape(title)}</h1></header><div class="prose">{body}</div></main>'
    write_page(path, title, content)


def board():
    old = Tree((SOURCES / "about__board.html").read_text())
    portraits = {}
    last_image = None
    for n in old.root.walk():
        if n.tag == "img":
            last_image = ASSETS.get(n.attrs.get("src", ""))
        if n.tag == "h2" and last_image:
            name = n.text().split("(")[0].strip().replace("\xa0", " ")
            portraits[name] = last_image
            last_image = None
    people = [
        (
            "Cliona O’Carroll",
            "Co-Chair",
            "Cork Folklore Project, University College Cork",
            "C.OCarroll@ucc.ie",
            portraits.get("Cliona O'Carroll"),
        ),
        (
            "Susanne Österlund-Pötzsch",
            "Co-Chair",
            "Swedish Literature Society in Finland",
            "susanne.osterlund-potzsch@sls.fi",
            portraits.get("Susanne Österlund-Pötzsch"),
        ),
        (
            "Nicolas Le Bigre",
            "Co-Chair",
            "Elphinstone Institute, University of Aberdeen",
            "n.lebigre@abdn.ac.uk",
            portraits.get("Nicolas Le Bigre"),
        ),
        (
            "Maryna Chernyavska",
            "",
            "University of Alberta",
            "chernyav@ualberta.ca",
            portraits.get("Maryna Chernyavska"),
        ),
        (
            "Kelly Fitzgerald",
            "",
            "University College Dublin",
            "kelly.fitzgerald@ucd.ie",
            portraits.get("Kelly Fitzgerald"),
        ),
        (
            "Tom Fogel",
            "Secretary",
            "Hebrew University",
            "tomfogel@gmail.com",
            portraits.get("Tom Fogel"),
        ),
        (
            "Emese Ilyefalvi",
            "",
            "Department of Folkloristics, Eötvös Loránd University (Budapest)",
            "ilyefalvi.emese@btk.elte.hu",
            portraits.get("Emese Ilyefalvi"),
        ),
        (
            "Johannes Müske",
            "",
            "University of Freiburg",
            "johannes.mueske@zpkm.uni-freiburg.de",
            "johannes-muske.png",
        ),
        (
            "Sanita Reinsone",
            "",
            "University of Latvia",
            "sanita.reinsone@lu.lv",
            "sanita-reinsone.png",
        ),
        (
            "Rita Zara",
            "",
            "Institute of Literature, Folklore and Art, University of Latvia",
            "rita.zara@lulfmi.lv",
            portraits.get("Rita Grīnvalde"),
        ),
    ]
    path = "/about/board"

    def person(p):
        name, role, affiliation, email, photo = p
        assert photo, name + " portrait missing"
        return f'''<article class="person"><img class="person-photo" src="{rel(path, "assets/images/" + photo)}" width="600" height="600" alt="{escape(name)}" loading="lazy"><h3 class="person-name">{escape(name)}</h3>{f'<p class="person-role">{role}</p>' if role else ""}<p class="person-affiliation">{escape(affiliation)}</p><a class="person-email" href="mailto:{email}">{email}</a></article>'''

    content = '<main class="shell" id="main"><header class="page-heading"><p class="eyebrow">SIEF Working Group on Archives</p><h1>Board</h1></header>'
    content += (
        '<section class="board-section" aria-labelledby="chairs-title"><h2 class="eyebrow" id="chairs-title">Co-Chairs</h2><div class="people-grid">'
        + "".join(person(p) for p in people[:3])
        + "</div></section>"
    )
    content += (
        '<section class="board-section" aria-labelledby="members-title"><h2 class="eyebrow" id="members-title">Board members</h2><div class="people-grid">'
        + "".join(person(p) for p in people[3:])
        + "</div></section></main>"
    )
    write_page(path, "Board", content)
    (SITE / "assets/board-sources.json").write_text(
        json.dumps(
            {
                "composition_source": "https://www.siefhome.org/wg/arch/members.shtml",
                "photos_source": BASE + "/about/board",
                "additional_photos": "Johannes Müske and Sanita Reinsone supplied by the site owner in this conversation.",
                "members": [p[:4] for p in people],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return content


def legacy_redirect(path, anchor):
    target = rel(path, "index.html") + "#" + anchor
    title = anchor.replace("-", " ").title()
    script = (
        "const target=new URL("
        + json.dumps(target)
        + ",location.href);if(location.hash)target.hash=location.hash;location.replace(target.href);"
    )
    write_page(
        "/" + path,
        title,
        f'<main class="shell" id="main"><header class="page-heading"><h1>{title}</h1></header><a class="text-link" href="{target}">Continue to {title} {icon("arrow-up-right")}</a><script>{script}</script></main>',
    )


def build():
    home_content = home()
    for path in PATHS:
        if (
            path == "/about/board"
            or path == "/archives"
            or path.startswith("/archives/")
            or path == "/map"
        ):
            continue
        file = SOURCES / (path.strip("/").replace("/", "__") + ".html")
        generic(path, file.read_text())
    board_content = board()
    landing_content, events_content, publications_content = build_experience(
        home_content,
        board_content,
        SOURCES=SOURCES,
        sections=sections,
        clean=clean,
        icon=icon,
        page_link=page_link,
    )
    dataset_file = prepare_dataset(WORK / "digital-resources-data.json", SITE)
    resource_content = build_resources(dataset_file, SITE, icon)
    write_page("", "Home", landing_content)
    write_page("/news", "News & events", events_content)
    write_page("/publications", "Publications", publications_content)
    digital_tree = Tree((SOURCES / "resources__digital-resources.html").read_text())
    digital_intro_node = next(
        (
            n
            for n in digital_tree.root.walk()
            if n.tag == "p" and len(n.text().strip()) > 100
        ),
        None,
    )
    digital_intro = (
        clean(digital_intro_node, "/resources/digital-resources")
        if digital_intro_node
        else ""
    )
    digital_intro = re.sub(r"(Göttingen:)\s*<br\s*/?>\s*", r"\1 ", digital_intro)
    if digital_intro_node:
        digital_intro_node.parent.children.remove(digital_intro_node)
    digital_body = "".join(
        clean(s, "/resources/digital-resources") for s in sections(digital_tree)
    )
    digital_content = (
        '<main class="shell collection-page" id="main"><header class="page-heading"><p class="eyebrow">Datasets, collections &amp; tools</p><h1>Digital resources</h1></header><div class="prose catalogue-intro">'
        + digital_intro
        + "</div>"
        + resource_content
        + '<div class="dataset-downloads"><a href="../../data/digital-resources.json" download>Dataset JSON '
        + icon("arrow-right")
        + '</a><a href="../../data/digital-resources.csv" download>Dataset CSV '
        + icon("arrow-right")
        + "</a></div></main>"
    )
    write_page("/resources/digital-resources", "Digital resources", digital_content)
    for path, anchor in LANDING_ROUTES.items():
        legacy_redirect(path, anchor)
    for path, target in PAGE_ROUTES.items():
        dest = page_link("/" + path, "/" + path)
        write_page(
            "/" + path,
            "Continue",
            '<main class="shell" id="main"><h1>Continue</h1><a href="'
            + dest
            + '">Continue</a><script>location.replace('
            + json.dumps(dest)
            + ")</script></main>",
        )
    print(
        "Archive directory:",
        build_archives(
            SITE, SOURCES, PATHS, sections, clean, rel, page_link, write_page, icon
        ),
    )
    (SITE / "assets/vendor/lucide").mkdir(parents=True, exist_ok=True)
    shutil.copy(ICONS / "LICENSE", SITE / "assets/vendor/lucide/LICENSE")
    (SITE / ".nojekyll").touch()
    (SITE / "assets/image-sources.json").write_text(json.dumps(ASSETS, indent=2))
    (SITE / "assets/favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="28" fill="#246d68"/></svg>'
    )
    print("Created", len(list(SITE.rglob("*.html"))), "HTML pages")
