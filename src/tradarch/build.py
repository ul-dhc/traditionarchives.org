"""Reproducible build orchestration; output files are never canonical inputs."""

import shutil, csv, json
from .config import ROOT, OUTPUT, CONTENT
from .pages import PAGES


def build():
    from .validation import validate_content

    validate_content()
    PAGES.clear()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "public", OUTPUT, dirs_exist_ok=True)
    shutil.copytree(ROOT / "src/assets", OUTPUT, dirs_exist_ok=True)
    (OUTPUT / "data").mkdir(exist_ok=True)
    for name in ["digital-resources.json", "folklore-datasets.json"]:
        shutil.copyfile(CONTENT / name, OUTPUT / "data" / name)
    fields = [
        "id",
        "title",
        "subtitle",
        "description",
        "links",
        "countries",
        "types",
        "languages",
        "materials",
        "genres",
        "formats",
        "license",
        "institutions",
        "verified_on",
    ]
    records = json.loads((CONTENT / "folklore-datasets.json").read_text())["records"]
    with (OUTPUT / "data/folklore-datasets.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    key: " | ".join(record[key])
                    if isinstance(record.get(key), list)
                    else record.get(key, "")
                    for key in fields
                }
            )
    from . import base_site, review_layout, catalogue, photos

    base_site.build()
    review_layout.build()
    catalogue.build()
    photos.build()
    print(f"Built {len(PAGES)} pages from canonical sources: {OUTPUT}")
