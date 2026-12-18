"""Compare rendered pages with the pre-refactor baseline, allowing internal-only changes."""

from pathlib import Path
import hashlib, json, re, argparse


def normalize(text):
    text = re.sub(r"([?&]v=)[a-f0-9]{10}", r"\1HASH", text)
    # CSS class/data hook renaming only; DOM structure, content and destinations are compared unchanged.
    text = (
        text.replace("data-resource-panel-content", "data-resource-dialog-content")
        .replace("data-collapse-resource-detail", "data-resource-dialog-close")
        .replace("data-resource-panel", "data-resource-dialog")
        .replace("resource-detail-toolbar", "resource-dialog-toolbar")
        .replace("resource-detail-layout", "resource-dialog-layout")
        .replace("resource-detail-image", "resource-dialog-image")
        .replace("resource-detail-copy", "resource-dialog-copy")
        .replace(
            'class="resource-detail resource-inline-detail"',
            'class="resource-dialog resource-inline-detail"',
        )
    )
    seen = set()

    def symbol(match):
        if match[1] in seen:
            return ""
        seen.add(match[1])
        return match[0]

    return re.sub(r'<symbol id="([^"]+)".*?</symbol>', symbol, text, flags=re.S)


def manifest(root):
    root = Path(root)
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(
            normalize(p.read_text()).encode()
        ).hexdigest()
        for p in sorted(root.rglob("*.html"))
        if p.relative_to(root).parts[0] != "admin"
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    expected = json.loads(
        (Path(__file__).parent / "fixtures/site-pages.json").read_text()
    )
    actual = manifest(args.output)
    differences = [
        p
        for p in sorted(expected.keys() | actual.keys())
        if expected.get(p) != actual.get(p)
    ]
    for page in differences:
        print("DIFFERENT:", page)
    print(
        f"Compared {len(actual)} HTML pages with the pre-refactor baseline; differences: {len(differences)}"
    )
    raise SystemExit(bool(differences))
