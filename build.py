#!/usr/bin/env python3
"""Build the site from canonical source files with one command."""

from pathlib import Path
import argparse, os, sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "outputs/traditionarchives-site"
    )
    args = parser.parse_args()
    os.environ["TRADARCH_OUTPUT"] = str(args.output.resolve())
    from tradarch.build import build

    build()


if __name__ == "__main__":
    main()
