"""Validate canonical content before any pages are generated."""

import json
from .config import CONTENT


def validate_content():
    for name in ["digital-resources.json", "folklore-datasets.json"]:
        data = json.loads((CONTENT / name).read_text())
        records = data["records"]
        ids = set()
        for record in records:
            key = record.get("id")
            if not isinstance(key, str) or not key or key in ids:
                raise ValueError(f"{name}: missing or duplicate resource id: {key!r}")
            ids.add(key)
            for field in ["title", "description", "languages"]:
                if not isinstance(record.get(field), str):
                    raise ValueError(f"{name}/{key}: {field} must be text")
            for field in ["countries", "types", "links"]:
                if not isinstance(record.get(field), list) or not all(
                    isinstance(value, str) for value in record[field]
                ):
                    raise ValueError(f"{name}/{key}: {field} must be a list of strings")
            if not record["title"].strip():
                raise ValueError(f"{name}/{key}: title is empty")
