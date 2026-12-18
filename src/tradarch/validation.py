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
    news = json.loads((CONTENT / "news-updates.json").read_text())["items"]
    seen = set()
    from datetime import date
    import re
    for item in news:
        key = item.get("id", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) or key in seen:
            raise ValueError(f"news-updates.json: invalid or duplicate news id: {key!r}")
        seen.add(key)
        for field in ["title", "summary"]:
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"news/{key}: {field} is required")
        if item.get("published_on"):
            date.fromisoformat(item["published_on"])
    board = json.loads((CONTENT / "board.json").read_text())["members"]
    if not any(p.get("role") == "Co-Chair" for p in board):
        raise ValueError("board.json: at least one Co-Chair is required")
    for person in board:
        for field in ["name", "affiliation", "email", "photo"]:
            if not person.get(field):
                raise ValueError(f"board.json: {field} is required")
