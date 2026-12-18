"""Compose the long Living Record homepage without writing HTML files.

Integration::
    content = build_landing(home_content, board_content, SOURCES=SOURCES,
                            sections=sections, clean=clean, icon=icon,
                            page_link=page_link)
    write_page('', 'Home', content)

Include assets/css/landing.css after site.css and assets/js/landing.js (defer)
on the homepage. All imported source text is retained; only exact duplicate
About paragraphs and redundant page titles are removed. Original anchors survive.
"""

from html import escape
from pathlib import Path
from urllib.parse import urlparse
import posixpath
import re

from .source_parser import Tree, Node, VOID


def _outer(node):
    if isinstance(node, str):
        return escape(node)
    if node.tag == "root":
        return _inner(node)
    attrs = "".join(
        " " + key + ("" if value is None else '="' + escape(value, quote=True) + '"')
        for key, value in node.attrs.items()
    )
    return (
        "<"
        + node.tag
        + attrs
        + ">"
        + ("" if node.tag in VOID else _inner(node) + "</" + node.tag + ">")
    )


def _inner(node):
    return "".join(_outer(child) for child in node.children)


def _main_content(source):
    tree = Tree(source)
    main = tree.root.find(lambda n: n.tag == "main")
    return _inner(main) if main else source


def _plain(node):
    def text(n):
        if isinstance(n, str):
            return n
        if n.tag == "br":
            return " "
        return "".join(text(c) for c in n.children)

    return " ".join(text(node).split())


def _anchors(node):
    return "".join(
        '<span id="' + escape(n.attrs["id"], quote=True) + '"></span>'
        for n in node.walk()
        if n.attrs.get("id")
    )


def _heading(node):
    return node.find(lambda n: n.tag in ("h1", "h2", "h3", "h4") and _plain(n))


def _demote(html, amount=1):
    return re.sub(
        r"<(/?)h([1-6])(\b)",
        lambda m: "<" + m[1] + "h" + str(min(6, int(m[2]) + amount)) + m[3],
        html,
    )


def _without_article_heading(html, heading):
    """Remove only the summary heading from the *assembled* article HTML.

    Content-only sections appended after the primary section must survive too.
    The heading's existing ID is on the enclosing details element.
    """
    tree = Tree(html)
    anchor = heading.attrs.get("id")
    found = tree.root.find(
        lambda n: (
            n.tag in ("h1", "h2", "h3", "h4")
            and (
                (anchor and n.attrs.get("id") == anchor)
                or (not anchor and _plain(n) == _plain(heading))
            )
        )
    )
    if found and found.parent:
        index = found.parent.children.index(found)
        # Child IDs can be legitimate legacy targets independently of the title.
        aliases = [
            Node("span", [("id", n.attrs["id"])], found.parent)
            for n in found.walk()
            if n is not found and n.attrs.get("id")
        ]
        found.parent.children[index : index + 1] = aliases
    return _inner(tree.root)


def _visible(html):
    root = Tree(html).root
    return bool(_plain(root) or root.find(lambda n: n.tag in ("img", "iframe")))


def _dedupe_about(tree):
    seen = set()
    for node in list(tree.root.walk()):
        if node.tag != "p":
            continue
        value = _plain(node)
        if not value:
            continue
        if value in seen and node.parent:
            index = node.parent.children.index(node)
            aliases = [
                Node("span", [("id", n.attrs["id"])], node.parent)
                for n in node.walk()
                if n.attrs.get("id")
            ]
            node.parent.children[index : index + 1] = aliases
        else:
            seen.add(value)


def _rebase_board(source):
    tree = Tree(_main_content(source))
    for n in tree.root.walk():
        for attr in ("src", "href"):
            value = n.attrs.get(attr, "")
            if value.startswith("../"):
                n.attrs[attr] = posixpath.normpath(posixpath.join("about/board", value))
    # Keep the actual people sections, not the standalone page heading.
    blocks = [
        n
        for n in tree.root.children
        if isinstance(n, Node)
        and n.tag == "section"
        and "board-section" in n.attrs.get("class", "").split()
    ]
    if blocks:
        return _demote("".join(_outer(n) for n in blocks))
    # A caller may pass people markup only.
    return _demote(_inner(tree.root))


def _dedupe_ids(html):
    tree = Tree(html)
    seen = set()
    for n in tree.root.walk():
        anchor = n.attrs.get("id")
        if anchor in seen:
            n.attrs.pop("id", None)
        elif anchor:
            seen.add(anchor)
    return _inner(tree.root)


def build_landing(
    current_home_content,
    board_content,
    *,
    SOURCES,
    sections,
    clean,
    icon,
    page_link=None,
):
    """Return the complete long-homepage <main>, preserving approved hero/copy.

    `current_home_content` and `board_content` accept full documents or main HTML.
    `clean(node, current_path, skip=None)` and `sections(tree)` are the existing
    builder callbacks. `icon(name)` must return the local Lucide SVG markup.
    The optional page_link callback is accepted for integration compatibility;
    cleaning already routes links using the builder's current implementation.
    """
    sources = Path(SOURCES)

    def read(name):
        return Tree((sources / (name + ".html")).read_text())

    def blocks(name, skip_title=False, dedupe=False):
        tree = read(name)
        if dedupe:
            _dedupe_about(tree)
        first = tree.root.find(lambda n: n.tag == "h1") if skip_title else None
        return tree, [(s, clean(s, "", first)) for s in sections(tree)]

    def section_header(anchor, title):
        return (
            '<header class="landing-heading"><h2 id="'
            + anchor
            + '-title">'
            + escape(title)
            + "</h2></header>"
        )

    def disclosure(title, body, anchor="", aliases=""):
        attr = ' id="' + escape(anchor, quote=True) + '"' if anchor else ""
        return (
            '<details class="landing-disclosure"'
            + attr
            + "><summary><h3>"
            + escape(title)
            + "</h3>"
            + icon("chevron-down")
            + "</summary>"
            + '<div class="landing-disclosure-content prose">'
            + aliases
            + body
            + "</div></details>"
        )

    approved = _main_content(current_home_content)
    # A build called a second time must not append a second landing.
    approved = approved.split("<!-- landing-content:start -->", 1)[0]
    existing_landing = re.search(
        r'<section\b(?=[^>]*\bclass="[^"]*\blanding-section\b)[^>]*>', approved
    )
    if existing_landing:
        approved = approved[: existing_landing.start()]
    result = [approved, "<!-- landing-content:start -->"]

    # NEWS: full first two articles, every remaining article available in-place.
    news_tree = read("news")
    news_sources = list(sections(news_tree))
    intro_html = ""
    stories, news_aliases = [], ""
    for source in news_sources:
        heading = _heading(source)
        title = _plain(heading) if heading else ""
        if title.upper() == "NEWS":
            intro_html += clean(source, "", heading)
            news_aliases += _anchors(heading)
            continue
        html = clean(source, "")
        if not _visible(html):
            news_aliases += html
            continue
        if heading:
            stories.append((source, heading, title, html))
        elif stories:
            # Do not lose content-only sections belonging to an article.
            old = stories[-1]
            stories[-1] = (*old[:3], old[3] + html)
        else:
            intro_html += html
    result += [
        '<section id="news" class="landing-section landing-news" aria-labelledby="news-title">',
        section_header("news", "News"),
        news_aliases,
    ]
    for index, (source, heading, title, html) in enumerate(stories):
        if index < 2:
            result.append(
                '<article class="landing-story landing-story-open"><div class="prose">'
                + _demote(html)
                + "</div></article>"
            )
        else:
            anchor = heading.attrs.get("id", "")
            body = _demote(_without_article_heading(html, heading))
            result.append(disclosure(title, body, anchor))

    # Full workshop documents live here too; their old routes can redirect.
    for source_name, anchor, fallback in [
        (
            "tradition-archives-meet-digital-humanities",
            "workshop-1",
            "Tradition Archives Meet Digital Humanities",
        ),
        (
            "tradition-archives-meet-digital-humanities-2nd-workshop",
            "workshop-2",
            "Tradition Archives Meet Digital Humanities 2nd workshop on March 4, 2025",
        ),
    ]:
        tree = read(source_name)
        first = tree.root.find(lambda n: n.tag == "h1" and _plain(n))
        title = _plain(first) if first else fallback
        body = "".join(clean(s, "", first) for s in sections(tree))
        result.append(
            disclosure(title, _demote(body), anchor, _anchors(first) if first else "")
        )
    result.append("</section>")

    # ABOUT stays fully expanded. Only exactly repeated paragraphs are removed.
    about_tree, about_blocks = blocks("about", skip_title=True, dedupe=True)
    about_first = about_tree.root.find(lambda n: n.tag == "h1")
    about_body = (_anchors(about_first) if about_first else "") + "".join(
        html for _, html in about_blocks
    )
    result += [
        '<section id="about" class="landing-section landing-about" aria-labelledby="about-title">',
        section_header("about", "About"),
        '<div class="landing-about-copy prose">'
        + intro_html
        + _demote(about_body)
        + "</div></section>",
    ]

    result += [
        '<section id="board" class="landing-section landing-board" aria-labelledby="board-title">',
        section_header("board", "Board"),
        _rebase_board(board_content),
        "</section>",
    ]

    # Resources are genuine page content, not links to another local route.
    resources_tree = read("resources")
    resource_aliases = "".join(_anchors(s) for s in sections(resources_tree))
    result += [
        '<section id="resources" class="landing-section landing-resources" aria-labelledby="resources-title">',
        section_header("resources", "Resources"),
        resource_aliases,
    ]
    for name, anchor, title in [
        ("resources__books", "books", "Books"),
        ("resources__digital-resources", "digital-resources", "Digital Resources"),
    ]:
        tree, source_blocks = blocks(name)
        result += [
            '<section id="'
            + anchor
            + '" class="landing-resource landing-resource-'
            + anchor
            + '">',
            '<h3 class="landing-resource-title">' + title + "</h3>",
            '<div class="prose">',
        ]
        for source, html in source_blocks:
            result.append(_demote(html, 2))
            # Google Sites custom embeds have data-url on a parent, not iframe src.
            # Use only the existing source URL, keeping the live resource list.
            for node in source.walk():
                embed = node.attrs.get("data-url", "")
                if (
                    embed.startswith("https://")
                    and "embeds.googleusercontent.com/" in embed
                ):
                    result.append(
                        '<div class="landing-embed"><iframe src="'
                        + escape(embed, quote=True)
                        + '" title="Digital folklore archives, collections, and tools" loading="lazy"'
                        ' referrerpolicy="no-referrer" sandbox="allow-scripts allow-same-origin allow-popups"></iframe></div>'
                    )
        result.append("</div></section>")
    result.append("</section>")

    _, contacts_blocks = blocks("contacts")
    contacts_body = "".join(html for _, html in contacts_blocks)
    contacts_body = (
        '<p class="working-group-contact"><a class="text-link working-group-link" href="https://www.siefhome.org/wg/arch/">SIEF Working Group on Archives '
        + icon("arrow-up-right")
        + "</a></p>"
        + contacts_body
    )
    # Add a mailto affordance to the unchanged existing email text if absent.
    if "mailto:traditionarchives@gmail.com" not in contacts_body:
        contacts_body = contacts_body.replace(
            "traditionarchives@gmail.com",
            '<a href="mailto:traditionarchives@gmail.com">traditionarchives@gmail.com</a>',
        )
    result += [
        '<section id="contacts" class="landing-section landing-contacts" aria-labelledby="contacts-title">',
        section_header("contacts", "Contacts"),
        '<div class="prose">' + _demote(contacts_body) + "</div></section>",
    ]
    result.append("<!-- landing-content:end -->")
    combined = '<main class="shell landing" id="main">' + "".join(result) + "</main>"
    # A prior route + old heading fragment may have been combined by the caller.
    combined = re.sub(
        r'(href="[^"]*#[^"]*)#([^"\s]+)',
        lambda m: m[1].split("#", 1)[0] + "#" + m[2],
        combined,
    )
    return _dedupe_ids(combined)
