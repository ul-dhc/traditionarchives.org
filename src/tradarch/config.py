"""Canonical source and output locations; no generator reads maintained code from output."""

from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
CONTENT = Path(os.environ.get("TRADARCH_CONTENT", ROOT / "content")).resolve()
IMPORTED = CONTENT / "imported"
ICONS = Path(__file__).parent / "icons"
OUTPUT = Path(
    os.environ.get("TRADARCH_OUTPUT", ROOT / "outputs/traditionarchives-site")
).resolve()
