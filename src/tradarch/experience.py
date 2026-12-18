"""A concise front page and complete, separate events and publication collections."""

from html import escape
from pathlib import Path
import json
from .source_parser import Tree, Node
from .landing import (
    _inner,
    _outer,
    _plain,
    _heading,
    _anchors,
    _dedupe_about,
    _demote,
    _without_article_heading,
    _rebase_board,
    _dedupe_ids,
)
import re
from datetime import date


def build_experience(home, board, *, SOURCES, sections, clean, icon, page_link):
    def read(name):
        return Tree((Path(SOURCES) / (name + ".html")).read_text())

    def title(anchor, label):
        return (
            f'<header class="landing-heading"><h2 id="{anchor}-title">{label}</h2>'
            + (
                '<a class="text-link section-all-events" href="news/">All events '
                + icon("arrow-right")
                + "</a>"
                if anchor == "news"
                else ""
            )
            + "</header>"
        )

    def section(anchor, label, body):
        return f'<section id="{anchor}" class="landing-section landing-{anchor}" aria-labelledby="{anchor}-title"><div class="section-inner">{title(anchor, label)}<div class="section-body">{body}</div></div></section>'

    def more(label, body, anchor="", prose=True):
        return (
            f'<details class="section-more"'
            + (f' id="{anchor}"' if anchor else "")
            + f'><summary>{label}{icon("chevron-down")}</summary><div class="section-more-content'
            + (" prose" if prose else "")
            + f'">{body}</div></details>'
        )

    def link(label, url):
        return f'<a class="text-link" href="{url}">{label}{icon("arrow-right")}</a>'

    # Build the event archive in its own page context and preserve original IDs.
    stories = []
    intro = ""
    for source in sections(read("news")):
        heading = _heading(source)
        label = _plain(heading) if heading else ""
        if label.upper() == "NEWS":
            intro += clean(source, "", heading)
            continue
        html = clean(source, "/news")
        if heading:
            stories.append({"title": label, "heading": heading, "html": html})
        elif stories:
            stories[-1]["html"] += html
        elif _plain(source):
            intro += clean(source, "")
    # New notices are separate from the preserved original website texts.
    updates = Path(SOURCES).parent / "news-updates.json"
    authored = []
    if updates.exists():
        additions = []
        authored = json.loads(updates.read_text())["items"]
        for item in authored:
            heading = Tree(
                '<h2 id="'
                + escape(item["id"], quote=True)
                + '">'
                + escape(item["title"])
                + "</h2>"
            ).root.find(lambda n: n.tag == "h2")
            body = (
                _outer(heading)
                + '<p class="news-meta">'
                + escape(item.get("meta", ""))
                + "</p><p>"
                + escape(item["summary"])
                + "</p>"
            )
            art = item.get("image") or {}
            if art.get("asset"):
                body += (
                    '<figure class="news-event-art'
                    + (" news-event-photo" if art.get("kind") == "photograph" else "")
                    + '"><img src="'
                    + escape(art["asset"] if art["asset"].startswith("/") else "../assets/images/" + art["asset"], quote=True)
                    + '" alt="'
                    + escape(art.get("alt") or item["title"], quote=True)
                    + '" loading="lazy">'
                    + ("<figcaption>" + escape(art["credit"]) + "</figcaption>" if art.get("credit") else "")
                    + "</figure>"
                )
            body += "".join(
                "<p>" + escape(p) + "</p>" for p in item.get("paragraphs", [])
            )
            if item.get("sessions"):
                body += (
                    '<h3>Archive-related sessions</h3><ul class="congress-sessions">'
                )
                for session in item["sessions"]:
                    body += (
                        '<li><a href="'
                        + escape(session["url"], quote=True)
                        + '">'
                        + escape(session["code"] + ": " + session["title"])
                        + " "
                        + icon("arrow-up-right")
                        + "</a><p>"
                        + escape(session["convenors"])
                        + "</p></li>"
                    )
                body += "</ul>"
            body += (
                '<div class="text-links">'
                + "".join(
                    '<a class="text-link" href="'
                    + escape(a["url"], quote=True)
                    + '">'
                    + escape(a["label"])
                    + icon("arrow-up-right")
                    + "</a>"
                    for a in item.get("links", [])
                )
                + "</div>"
            )
            additions.append(
                {
                    "title": item["title"],
                    "heading": heading,
                    "html": body,
                    "meta": item.get("meta", ""),
                    "excerpt": item["summary"],
                }
            )
        stories = additions + stories
    metadata = json.loads((Path(SOURCES).parent / "news-metadata.json").read_text())

    for item in authored:
        metadata[item["id"]] = {
            "slug": item.get("slug") or item["id"],
            "tags": item.get("tags", []),
            "published_on": item.get("published_on", ""),
            "title_label": item.get("title_label", ""),
            "homepage": item.get("homepage", True),
        }

    def news_categories(key):
        return "|".join(metadata[key].get("tags", []))

    def news_info(key):
        info = metadata[key]
        if info.get("published_on"):
            day = date.fromisoformat(info["published_on"])
            label = f"{day.day} {day:%B %Y}"
            stamp = f'<time datetime="{info["published_on"]}">{label}</time>'
        else:
            stamp = ""
        tag = "".join(
            '<span class="news-tag" data-category="'
            + escape(label.lower().replace(" ", "-"))
            + '">'
            + escape(label)
            + "</span>"
            for label in info.get("tags", [])
        )
        return '<div class="news-dateline">' + tag + stamp + "</div>"

    def news_title(key, text):
        label = metadata[key].get("title_label")
        return (
            '<span class="news-title-label">' + escape(label) + "</span> "
            if label
            else ""
        ) + escape(text)

    def copy_news(anchor):
        return (
            f'<button type="button" class="news-copy-link" data-news-link="{anchor}" data-copy-tooltip="Copy" aria-label="Copy link to this news item">'
            + icon("link")
            + "</button>"
        )

    for story in stories:
        key = story["heading"].attrs["id"]
        story["key"] = key
        story["anchor"] = metadata[key]["slug"]
    previews = ""
    for i, story in enumerate(
        [story for story in stories if metadata[story["key"]].get("homepage", True)][:4]
    ):
        content = Tree(story["html"])
        paragraphs = [
            n for n in content.root.walk() if n.tag == "p" and len(_plain(n)) > 60
        ]
        meta = ""
        if paragraphs and _plain(paragraphs[0]).startswith("International Conference"):
            meta = _plain(paragraphs[0])
            paragraphs = paragraphs[1:]
        paragraph = paragraphs[0] if paragraphs else None
        excerpt = _plain(paragraph) if paragraph else ""
        meta = story.get("meta", meta)
        excerpt = story.get("excerpt", excerpt)
        if len(excerpt) > 215:
            excerpt = excerpt[:212].rsplit(" ", 1)[0] + "…"
        anchor = story["anchor"]
        previews += (
            f'<article class="news-preview">'
            + news_info(story["key"])
            + f'<div class="news-title-row"><h3><a href="news/#{anchor}">{news_title(story["key"], story["title"])}</a></h3>'
            + copy_news("news/#" + anchor)
            + "</div>"
            + (f'<p class="news-meta">{escape(meta)}</p>' if meta else "")
            + f"<p>{escape(excerpt)}</p>{link('Read more', 'news/#' + anchor)}</article>"
        )
    news = f'<div class="news-preview-grid">{previews}</div><p class="sr-only" data-news-copy-status role="status" aria-live="polite"></p>'
    # Full descriptions live in the event archive, rather than twenty-five homepage rows.
    category_order = [
        "CFP",
        "Conference",
        "Workshop",
        "Webinar",
        "Online exhibition",
        "Award",
    ]
    counts = {
        label: sum(label in row.get("tags", []) for row in metadata.values())
        for label in category_order
    }
    filters = (
        '<div class="news-tools" data-news-tools hidden><div class="news-filters" role="group" aria-label="Filter news by category"><button type="button" class="news-filter" data-news-filter="all" aria-pressed="true">All <span>'
        + str(len(metadata))
        + "</span></button>"
    )
    for label in category_order:
        if counts[label]:
            filters += (
                '<button type="button" class="news-filter" data-news-filter="'
                + label
                + '" data-category="'
                + label.lower().replace(" ", "-")
                + '" aria-pressed="false">'
                + label
                + " <span>"
                + str(counts[label])
                + "</span></button>"
            )
    filters += (
        '</div><p class="news-filter-count" data-news-filter-count role="status" aria-live="polite">'
        + str(len(metadata))
        + " entries</p></div>"
    )
    events = (
        '<main class="shell collection-page" id="main"><header class="page-heading"><p class="eyebrow">From the network</p><h1>News &amp; events</h1></header>'
        + filters
        + '<div class="event-archive">'
    )
    for story in stories:
        anchor = story["anchor"]
        key = story["key"]
        body = _without_article_heading(story["html"], story["heading"])
        body = body.replace(
            'alt=""', 'alt="' + escape(story["title"], quote=True) + '"'
        )
        if metadata[key].get("original_date"):
            body = re.sub(
                r"<p[^>]*>\s*" + re.escape(metadata[key]["original_date"]) + r"\s*</p>",
                "",
                body,
            )
        events += (
            f'<details class="event-record" data-news-categories="{news_categories(key)}" id="{anchor}"><summary><div class="news-summary-text">'
            + news_info(key)
            + f'<div class="news-title-row"><h2>{news_title(key, story["title"])}</h2>'
            + copy_news("#" + anchor)
            + f'</div></div>{icon("chevron-down")}</summary><div class="prose"><span class="news-legacy-anchor" id="{key}"></span>'
            + body
            + "</div></details>"
        )
    for file, anchor in [
        ("tradition-archives-meet-digital-humanities", "workshop-1"),
        ("tradition-archives-meet-digital-humanities-2nd-workshop", "workshop-2"),
    ]:
        tree = read(file)
        heading = tree.root.find(lambda n: n.tag == "h1")
        body = "".join(clean(s, "/news", heading) for s in sections(tree))
        key = anchor
        anchor = metadata[key]["slug"]
        events += (
            f'<details class="event-record" data-news-categories="{news_categories(key)}" id="{anchor}"><summary><div class="news-summary-text">'
            + news_info(key)
            + f'<div class="news-title-row"><h2>{escape(_plain(heading))}</h2>'
            + copy_news("#" + anchor)
            + f'</div></div>{icon("chevron-down")}</summary><div class="prose"><span class="news-legacy-anchor" id="{key}"></span>{_anchors(heading)}{body}</div></details>'
        )
    events += '</div><p class="sr-only" data-news-copy-status role="status" aria-live="polite"></p></main>'
    # About: retain its real introduction and reveal the full mission on demand.
    about_tree = read("about")
    _dedupe_about(about_tree)
    about_sources = list(sections(about_tree))
    first_para = next(
        (
            n
            for s in about_sources
            for n in s.walk()
            if n.tag == "p" and len(_plain(n)) > 200
        ),
        None,
    )
    about_intro = clean(first_para, "") if first_para else intro
    about_body = "".join(clean(s, "") for s in about_sources)
    about = (
        '<div class="about-intro prose">'
        + about_intro
        + "</div>"
        + more("More about the working group", _demote(about_body), "about-more")
    )
    # Three chairs remain visible. The seven further people are one deliberate expansion.
    board_tree = Tree(_rebase_board(board))
    board_sections = [
        n
        for n in board_tree.root.children
        if isinstance(n, Node) and n.tag == "section"
    ]
    chairs = _outer(board_sections[0])
    members = "".join(_outer(n) for n in board_sections[1:])
    board_body = chairs + more("View all board members", members, "board-more", False)
    board_body = re.sub(
        r'(<img\b[^>]*class="person-photo"[^>]*>)',
        r'<div class="portrait-frame">\1</div>',
        board_body,
    )
    resource_paths = f"""<div class="resource-paths"><article class="resource-path"><p class="eyebrow">Datasets, collections &amp; tools</p><h3>Digital resources</h3><p>Digital folklore archives, collections, and tools.</p>{link("Explore digital resources", "resources/digital-resources/")}</article><article class="resource-path"><p class="eyebrow">Books &amp; research</p><h3>Publications</h3><p>Visions and Traditions. Knowledge Production and Tradition Archives</p>{link("Explore publications", "publications/")}</article></div>"""
    contacts = "".join(clean(s, "") for s in sections(read("contacts")))
    resource_paths = resource_paths.replace(
        '<article class="resource-path">',
        '<article class="resource-path resource-path-digital"><div class="resource-visual resource-visual-digital" data-archive-graph><canvas role="img" aria-label="A deep, slowly moving network connecting text, audio, images and film archives"></canvas></div>',
        1,
    )
    resource_paths = resource_paths.replace(
        '<article class="resource-path">',
        '<article class="resource-path resource-path-publications"><div class="resource-visual resource-visual-book"><img src="assets/images/visions-and-traditions.png" alt="Visions and Traditions book cover" width="1080" height="986" loading="lazy"></div>',
        1,
    )
    if "mailto:traditionarchives@gmail.com" not in contacts:
        contacts = contacts.replace(
            "traditionarchives@gmail.com",
            '<a href="mailto:traditionarchives@gmail.com">traditionarchives@gmail.com</a>',
        )

    def contact_icons(match):
        opening, href, body = match.groups()
        name = (
            "mail"
            if href.startswith("mailto:")
            else "globe"
            if href.startswith(("https://", "http://"))
            else None
        )
        if not name:
            return match[0]
        return (
            opening.replace("<a ", '<a class="contact-link" ', 1)
            + icon(name)
            + body
            + "</a>"
        )

    contacts = re.sub(
        r'(<a\b[^>]*href="([^"]*)"[^>]*>)(.*?)</a>', contact_icons, contacts, flags=re.S
    )
    # Remove the old news teaser, so homepage news occurs only once.
    tree = Tree(home)
    main = tree.root.find(lambda n: n.tag == "main")
    for node in list(main.children):
        if (
            isinstance(node, Node)
            and node.tag == "section"
            and "network-news" in node.attrs.get("class", "").split()
        ):
            main.children.remove(node)
    hero = '<div class="landing-hero-wrap shell">' + _inner(main) + "</div>"
    landing = (
        '<main class="landing" id="main">'
        + hero
        + section("news", "News", news)
        + section("about", "About", about)
        + section("board", "Board", board_body)
        + section("resources", "Resources", resource_paths)
        + section("contacts", "Contacts", '<div class="prose">' + contacts + "</div>")
        + "</main>"
    )
    # Publications have their own route and are deliberately separate from the dataset.
    book_tree = read("resources__books")
    books = "".join(clean(s, "/publications") for s in sections(book_tree))
    publication = (
        '<main class="shell collection-page" id="main"><header class="page-heading"><p class="eyebrow">Books &amp; research</p><h1>Publications</h1></header><div class="publication-content prose">'
        + books
        + "</div></main>"
    )
    return _dedupe_ids(landing), _dedupe_ids(events), _dedupe_ids(publication)
