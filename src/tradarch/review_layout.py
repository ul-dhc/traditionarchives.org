"""Preserve the approved layout and historical preview URLs in one build."""

from .pages import read_html, write_html

from pathlib import Path
from urllib.parse import urlparse, urljoin
from html import escape
import re, sys, json
from .source_parser import Tree, Node
from .landing import _outer
from .config import OUTPUT as SITE

REVIEW = "/previews/proportion-review/"
paths = [
    "index.html",
    "news/index.html",
    "archives/index.html",
    "resources/digital-resources/index.html",
    "publications/index.html",
]


def destination(url, current):
    p = urlparse(url)
    if p.scheme or p.netloc or url.startswith("#"):
        return url
    resolved = urljoin("/" + current, url)
    address = urlparse(resolved)
    normalized = address.path.lstrip("/")
    if normalized.endswith("/"):
        normalized += "index.html"
    if normalized in paths:
        normalized = (
            normalized[:-10] if normalized.endswith("index.html") else normalized
        )
        return (
            REVIEW
            + normalized
            + ("?" + address.query if address.query else "")
            + ("#" + address.fragment if address.fragment else "")
        )
    return resolved


def resources(match):
    tree = Tree(match[0])
    article = tree.root.find(lambda n: n.tag == "article")
    visual = next(
        (
            n
            for n in article.children
            if isinstance(n, Node) and "resource-visual" in n.attrs.get("class", "")
        ),
        None,
    )
    copy = Node("div", [("class", "resource-copy")])
    copy.children = [n for n in article.children if n is not visual]
    article.children = ([visual] if visual else []) + [copy]
    return _outer(article)


def publication(match):
    tree = Tree(match[2])
    nodes = tree.root.children
    split = next(
        i
        for i, n in enumerate(nodes)
        if isinstance(n, Node)
        and n.tag == "p"
        and " ".join(n.text().split()).startswith("Visions and Traditions contains")
    )
    intro = nodes[:split]
    for n in intro:
        if isinstance(n, Node) and n.tag == "h3":
            n.tag = "p"
            n.attrs["class"] = "publication-editors"
    cover = (
        '<figure class="review-publication-cover"><img src="'
        + REVIEW
        + 'visions-and-traditions-full.png" width="663" height="1024" alt="Visions and Traditions book cover" loading="lazy"></figure>'
    )
    return (
        match[1]
        + '<section class="publication-intro">'
        + cover
        + '<div class="publication-bibliography">'
        + "".join(_outer(n) for n in intro)
        + '</div></section><div class="publication-description">'
        + "".join(_outer(n) for n in nodes[split:])
        + "</div>"
        + match[3]
    )


def build():
    for current in paths:
        content = read_html(SITE / current)
        # Resolve original file URLs against the original route, then retain preview navigation.
        content = re.sub(
            r'\b(href|src)="([^"]*)"',
            lambda m: (
                m[1] + '="' + escape(destination(m[2], current), quote=True) + '"'
            ),
            content,
        )
        content = content.replace(
            "</head>", '<link rel="stylesheet" href="' + REVIEW + 'review.css"></head>'
        )
        content = content.replace("<body ", '<body data-review="true" ', 1)
        if current == "index.html":
            content = content.replace(
                'src="/assets/js/archive-graph.js"',
                'src="' + REVIEW + 'archive-graph.js"',
            )
            content = re.sub(
                r'<article class="resource-path\b[^>]*>.*?</article>',
                resources,
                content,
                flags=re.S,
            )
            content = content.replace(
                'src="/assets/images/visions-and-traditions.png"',
                'src="' + REVIEW + 'visions-and-traditions-full.png"',
            ).replace('width="1080" height="986"', 'width="663" height="1024"')

            def contacts(match):
                return re.sub(
                    r"<p\b[^>]*>(?:\s|&nbsp;|<br\s*/?>)*</p>", "", match[0], flags=re.I
                )

            content = re.sub(
                r'<section id="contacts".*?</section>', contacts, content, flags=re.S
            )

            def story(match):
                t = Tree(match[0])
                title = t.root.find(lambda n: n.tag == "h3").text()
                return match[0].replace(
                    ">Read more",
                    ' aria-label="'
                    + escape("Read more: " + title, quote=True)
                    + '">Read more',
                )

            content = re.sub(
                r'<article class="news-preview">.*?</article>',
                story,
                content,
                flags=re.S,
            )
        if current == "publications/index.html":
            content = re.sub(
                r'(<div class="publication-content prose">)(.*?)(</div></main>)',
                publication,
                content,
                flags=re.S,
            )
        if current == "resources/digital-resources/index.html":
            content = content.replace("<h5>", "<h3>").replace("</h5>", "</h3>")
        dest = SITE / REVIEW.strip("/") / current
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_html(dest, content)
    print("Built isolated review pages:", len(paths))
