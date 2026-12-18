"""Maintain a local dataset and portable CSV export for digital resources."""

import json, csv, re, unicodedata


def prepare_dataset(raw_source, site):
    directory = site / "data"
    directory.mkdir(exist_ok=True)
    target = directory / "digital-resources.json"
    if not target.exists():
        raw = json.loads(raw_source.read_text())
        records = []
        for row in raw["table"]["rows"]:
            cells = [
                str(c.get("f", c.get("v", "")) or "") if c else "" for c in row["c"]
            ] + [""] * 12
            if not cells[1]:
                continue
            split = lambda value: [
                v.strip() for v in value.replace("\\n", " ").split(",") if v.strip()
            ]
            slug = "".join(
                c
                for c in unicodedata.normalize("NFKD", cells[1])
                if not unicodedata.combining(c)
            )
            slug = re.sub("[^a-z0-9]+", "-", slug.lower()).strip("-")
            records.append(
                {
                    "id": slug,
                    "title": cells[1],
                    "subtitle": cells[2],
                    "description": cells[3],
                    "links": split(cells[4]),
                    "countries": split(cells[5]),
                    "types": split(cells[6]),
                    "established": int(float(cells[7]))
                    if re.fullmatch(r"\d+(?:\.0)?", cells[7])
                    else None,
                    "contact": cells[8],
                    "languages": cells[9],
                    "publications": [
                        v.strip() for v in cells[10].split(";;") if v.strip()
                    ],
                    "materials": split(cells[11]),
                    "thumbnail": cells[0],
                }
            )
        assert len({r["id"] for r in records}) == len(records)
        target.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "title": "Digital folklore resources",
                    "source": "https://docs.google.com/spreadsheets/d/1WjKggmVh1iInJS6kambp67f0Myi-0V20Ge0BACZqVvc/edit",
                    "imported_on": "2026-12-16",
                    "license": None,
                    "records": records,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    data = json.loads(target.read_text())
    fields = [
        "id",
        "title",
        "subtitle",
        "description",
        "links",
        "countries",
        "types",
        "established",
        "contact",
        "languages",
        "publications",
        "materials",
        "thumbnail",
    ]
    with (directory / "digital-resources.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in data["records"]:
            writer.writerow(
                {
                    key: " | ".join(row.get(key, []))
                    if isinstance(row.get(key), list)
                    else row.get(key, "")
                    for key in fields
                }
            )
    (directory / "README.md").write_text("""# Digital folklore resources

Initial dataset imported from the public resource list maintained for traditionarchives.org. Original descriptions and contacts are preserved. No new reuse licence is assigned by this export.

`digital-resources.json` is the editable dataset used to build the catalogue. CSV is a generated export. List fields in CSV use ` | ` between values.

Each record has a stable `id`, `title`, `subtitle`, `description`, `links`, `countries`, `types`, `established`, `contact`, `languages`, `publications`, `materials`, and `thumbnail`. `established` may be null. `contact` and `languages` retain the original wording; they have not been independently normalised or reviewed. `thumbnail` records its original source URL.

Institution archive profiles belong to Archives & map. Books and publication descriptions belong to Publications. They are separate collections and are not mixed into this dataset.
""")
    return target
