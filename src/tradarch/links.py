"""Shared link policy for every renderer."""

import re
from urllib.parse import urlparse


def external_tabs(content):
    def update(match):
        tag = match[0]
        href = re.search(r'\bhref="([^"]*)"', tag)
        if not href:
            return tag
        destination = urlparse(href[1])
        if destination.scheme not in ("http", "https", "") or not destination.hostname:
            return tag
        if destination.hostname in (
            "traditionarchives.org",
            "www.traditionarchives.org",
            "localhost",
            "127.0.0.1",
        ):
            return tag
        tag = re.sub(r'\s+(?:target|rel)="[^"]*"', "", tag)
        return tag[:-1] + ' target="_blank" rel="noopener noreferrer">'

    return re.sub(r"<a\b[^>]*>", update, content)
