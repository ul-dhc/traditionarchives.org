"""Small standard-library templates. Values must be escaped by the renderer."""

from functools import lru_cache
from pathlib import Path
from string import Template
from .config import ROOT


@lru_cache(maxsize=None)
def load_template(name):
    text = (ROOT / "src/templates" / name).read_text().rstrip("\n")
    # Newlines between tags are for source readability, not additional rendered whitespace.
    return Template(text.replace(">\n<", "><"))


def render_template(name, **context):
    return load_template(name).substitute(context)
