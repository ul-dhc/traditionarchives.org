"""In-memory page handoff: render stages never depend on existing output HTML."""

from pathlib import Path

PAGES = {}


def write_html(path, content):
    path = Path(path).resolve()
    PAGES[path] = content
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def read_html(path):
    path = Path(path).resolve()
    if path not in PAGES:
        raise RuntimeError(f"Page was not rendered in this build: {path}")
    return PAGES[path]
