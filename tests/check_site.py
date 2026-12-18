"""Static output validation, including live IDs and real (non-template) anchors."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import argparse


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = Counter()
        self.links = []
        self.h1 = 0
        self.mains = 0
        self.template_depth = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self.template_depth += 1
        if a.get("id") and not self.template_depth:
            self.ids[a["id"]] += 1
        if not self.template_depth:
            if tag == "h1":
                self.h1 += 1
            if tag == "main":
                self.mains += 1
        # Template media and destination URLs are validated too, but inert icon anchors are not live DOM.
        for attr in ("src", "href"):
            if a.get(attr):
                self.links.append((tag, attr, a[attr], bool(self.template_depth)))

    def handle_endtag(self, tag):
        if tag == "template":
            self.template_depth -= 1


def check_site(root):
    root = Path(root).resolve()
    pages = {p: Page(p.read_text()) for p in root.rglob("*.html")}
    errors = []
    checked = 0
    for path, page in pages.items():
        if page.h1 != 1:
            errors.append(f"{path.relative_to(root)}: {page.h1} H1 headings")
        if page.mains != 1:
            errors.append(f"{path.relative_to(root)}: {page.mains} main regions")
        for key, count in page.ids.items():
            if count > 1:
                errors.append(
                    f"{path.relative_to(root)}: duplicate live ID {key}: {count}"
                )
        for tag, attr, url, in_template in page.links:
            u = urlparse(url)
            if u.scheme or u.netloc:
                continue
            target = (
                (
                    (root / unquote(u.path).lstrip("/"))
                    if u.path.startswith("/")
                    else (path.parent / unquote(u.path))
                ).resolve()
                if u.path
                else path
            )
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                errors.append(f"{path.relative_to(root)}: missing {url}")
                continue
            if u.fragment and target in pages and u.fragment not in pages[target].ids:
                errors.append(f"{path.relative_to(root)}: missing live anchor {url}")
            checked += 1
    print(f"Checked {len(pages)} pages and {checked} local URLs/anchors")
    for error in errors:
        print(error)
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "outputs/traditionarchives-site",
    )
    raise SystemExit(bool(check_site(parser.parse_args().output)))
