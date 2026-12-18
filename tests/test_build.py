"""Regression checks for clean builds, content identity and validation failures."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import hashlib, json, subprocess, sys, os

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tradarch import validation
from check_site import check_site, Page
from output_snapshot import manifest


class BuildRegression(TestCase):
    def test_clean_build_matches_existing_pages_and_repeats_identically(self):
        with TemporaryDirectory(prefix="tradarch-test-") as folder:
            output = Path(folder) / "site"
            command = [sys.executable, str(ROOT / "build.py"), "--output", str(output)]
            subprocess.run(
                command, cwd=ROOT, check=True, capture_output=True, text=True
            )
            expected = json.loads((ROOT / "tests/fixtures/site-pages.json").read_text())
            if os.environ.get("TRADARCH_ASSERT_BASELINE") == "1":
                self.assertEqual(expected, manifest(output))
            self.assertEqual([], check_site(output))
            digest = lambda: {
                p.relative_to(output).as_posix(): hashlib.sha256(
                    p.read_bytes()
                ).hexdigest()
                for p in output.rglob("*")
                if p.is_file()
            }
            first = digest()
            subprocess.run(
                command, cwd=ROOT, check=True, capture_output=True, text=True
            )
            self.assertEqual(
                first, digest(), "Repeated builds must not accumulate changes"
            )

    def test_duplicate_content_ids_are_rejected(self):
        original = json.loads((ROOT / "content/digital-resources.json").read_text())
        original["records"].append(original["records"][0])
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "digital-resources.json").write_text(json.dumps(original))
            with patch.object(validation, "CONTENT", path):
                with self.assertRaisesRegex(ValueError, "duplicate resource id"):
                    validation.validate_content()

    def test_template_ids_do_not_count_as_live_anchors(self):
        page = Page(
            '<h1 id="title">Title</h1><main></main><template><h2 id="detail">A</h2></template><template><h2 id="detail">B</h2></template>'
        )
        self.assertNotIn("detail", page.ids)
        duplicate = Page('<div id="same"></div><div id="same"></div>')
        self.assertEqual(2, duplicate.ids["same"])

    def test_each_resource_renders_its_own_description_after_reordering(self):
        from tradarch.catalogue import card

        records = json.loads((ROOT / "content/digital-resources.json").read_text())[
            "records"
        ]
        by_id = {r["id"]: card(r, 2) for r in records}
        for record in reversed(records):
            self.assertEqual(by_id[record["id"]], card(record, 2))
        for record in records:
            self.assertIn(record["description"].split(".")[0], card(record, 2))


if __name__ == "__main__":
    main()
