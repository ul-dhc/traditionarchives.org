"""Render the original public resource spreadsheet as local, accessible HTML."""

from html import escape
import json, re


def clean_link_labels(content):
    def clean_anchor(match):
        # Only text nodes are touched; href and other attributes stay intact.
        parts = re.split(r"(<[^>]+>)", match[2])
        for i in range(0, len(parts), 2):
            parts[i] = re.sub(
                r"((?:https?://|www\.)[^\s<>]+?)/+(?=\s*$)", r"\1", parts[i]
            )
        return match[1] + "".join(parts) + "</a>"

    return re.sub(r"(<a\b[^>]*>)(.*?)</a>", clean_anchor, content, flags=re.S)


def format_text(value, icon):
    html = escape(value.replace("\\n", "\n"))
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)
    html = re.sub(r"\*(.+?)\*", r"<em>\1</em>", html)
    return html.replace("→", icon("arrow-right")).replace("\n", "<br>")


def normalize_record(r):
    record = {
        "thumbnail": r.get("thumbnail", ""),
        "title": r["title"],
        "subtitle": r.get("subtitle", ""),
        "description": r.get("description", ""),
        "links": ", ".join(r.get("links", [])),
        "country": ", ".join(r.get("countries", [])),
        "type": ", ".join(r.get("types", [])),
        "year": str(r["established"]) if r.get("established") else "",
        "contact": r.get("contact", ""),
        "languages": r.get("languages", ""),
        "publications": ";;".join(r.get("publications", [])),
        "materials": ", ".join(r.get("materials", [])),
    }
    for key in ["license", "formats", "genres"]:
        value = r.get(key, "")
        record[key] = ", ".join(value) if isinstance(value, list) else value
    return record


def render_legacy_detail(r, icon):
    text = lambda value: format_text(value, icon)
    html = f"""<div class="resource-record-content"><h5>{text(r["subtitle"])}</h5><p>{text(r["description"])}</p>"""
    links = [v.strip() for v in r["links"].replace("\\n", " ").split(",") if v.strip()]
    html += (
        '<div class="resource-links">'
        + "".join(
            f'<a href="{escape(link, quote=True)}">{escape(link.rstrip("/"))} {icon("arrow-up-right")}</a>'
            for link in links
            if link.startswith(("https://", "http://"))
        )
        + "</div>"
    )
    meta = [
        ("Languages", r["languages"]),
        ("Since", r["year"]),
        ("Country", r["country"]),
        ("Type", r["type"]),
        ("Materials", r["materials"]),
        ("Genres", r.get("genres", "")),
        ("Formats", r.get("formats", "")),
        ("Licence", r.get("license", "")),
    ]
    html += (
        '<dl class="resource-meta">'
        + "".join(
            f"<div><dt>{escape(label)}</dt><dd>{text(value)}</dd></div>"
            for label, value in meta
            if value
        )
        + "</dl>"
    )
    if r["contact"]:
        email = re.sub(r"\s*(\[at\]|\(at\))\s*", "@", r["contact"])
        html += (
            '<p class="resource-contact">'
            + icon("mail")
            + " "
            + (
                f'<a href="mailto:{escape(email, quote=True)}">{text(r["contact"])}</a>'
                if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
                else text(r["contact"])
            )
            + "</p>"
        )
    pubs = [p.strip() for p in r["publications"].split(";;") if p.strip()]
    if pubs:
        html += "<h5>Publications</h5><ul>"
        for publication in pubs:
            value = text(publication)
            value = re.sub(
                r"https?://[^\s<]+",
                lambda m: '<a href="' + m[0] + '">' + m[0] + "</a>",
                value,
            )
            html += "<li>" + value + "</li>"
        html += "</ul>"
    html += "</div>"
    return html


def build_resources(source, site, icon, write_asset=True):
    data = json.loads(source.read_text())
    records = []
    for row in data.get("table", {}).get("rows", []):
        values = [
            str(cell.get("f", cell.get("v", "")) or "") if cell else ""
            for cell in row["c"]
        ]
        values += [""] * (12 - len(values))
        if not values[1]:
            continue
        records.append(
            dict(
                zip(
                    [
                        "thumbnail",
                        "title",
                        "subtitle",
                        "description",
                        "links",
                        "country",
                        "type",
                        "year",
                        "contact",
                        "languages",
                        "publications",
                        "materials",
                    ],
                    values,
                )
            )
        )
    if data.get("schema_version"):
        records.extend(normalize_record(r) for r in data["records"])
    if write_asset:
        (site / "assets/resources.json").write_text(
            json.dumps(
                {
                    "source": "https://docs.google.com/spreadsheets/d/1WjKggmVh1iInJS6kambp67f0Myi-0V20Ge0BACZqVvc/edit",
                    "records": records,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    countries = sorted(
        {v.strip() for r in records for v in r["country"].split(",") if v.strip()}
    )
    types = sorted(
        {v.strip() for r in records for v in r["type"].split(",") if v.strip()}
    )
    options = lambda values: "".join(
        "<option>" + escape(v) + "</option>" for v in values
    )
    html = f"""<div class="resource-directory" data-resource-directory>
<form class="resource-filters" role="search" aria-label="Find a digital resource"><div><label for="resource-query">Find a resource</label><input id="resource-query" name="resource-query" type="search" placeholder="Name, collection or tool…"></div><div><label for="resource-country">Country</label><select id="resource-country"><option value="">All countries</option>{options(countries)}</select></div><div><label for="resource-type">Type</label><select id="resource-type"><option value="">All types</option>{options(types)}</select></div><button type="reset">Clear filters</button></form><p class="resource-count" data-resource-count role="status" aria-live="polite">{len(records)} resources</p>"""
    for r in records:
        search = " ".join(r.values()).lower()
        html += f'''<details class="resource-record" data-resource-record data-country="{escape(r["country"].lower(), quote=True)}" data-type="{escape(r["type"].lower(), quote=True)}" data-search="{escape(search, quote=True)}"><summary><span><strong>{escape(r["title"])}</strong><span>{escape(r["country"])}</span></span>{icon("chevron-down")}</summary>'''
        html += render_legacy_detail(r, icon)
        html += "</details>"
    return html + "</div>"
