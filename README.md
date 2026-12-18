# Tradition Archives

Static website, built with Python's standard library. The approved design, copy, public paths and interactions are preserved. Published through GitHub Pages. Decap CMS editor forms are available under `/admin/`; authentication setup and editor instructions are documented in [docs/CMS.md](docs/CMS.md).

## Build and preview

```sh
python3 build.py
python3 -m http.server 4173 --bind 127.0.0.1 --directory outputs/traditionarchives-site
```

Current reviewed site: <http://127.0.0.1:4173/previews/resource-catalogue/>.
Historical root and preview routes are retained deliberately. The refactor does not move the reviewed site to `/` or change bookmarks.

Build into a new directory to verify that no pre-existing output is required:

```sh
python3 build.py --output /private/tmp/traditionarchives-clean
python3 tests/check_site.py /private/tmp/traditionarchives-clean
python3 tests/output_snapshot.py /private/tmp/traditionarchives-clean
```

## Source of truth

- `content/digital-resources.json`: 22 digital resource records.
- `content/folklore-datasets.json`: 6 datasets.
- `content/news-updates.json`, `news-metadata.json`: authored news (`items`) and preserved editorial metadata.
- `content/board.json`: editable Board members and portraits.
- `content/archive-additions.json`, `archive_keys.json`: archive additions and stable links.
- `content/fieldwork-images.json`: archival-photo pool and source/reuse metadata.
- `content/imported/`: original website snapshots used by the legacy-content adapter. Existing archive descriptions and older news remain here until a separately reviewed structured-content migration.
- `src/templates/`: readable card and catalogue HTML templates; rendering values are escaped by the Python renderers.
- `src/assets/`: maintained CSS and JavaScript. Subdirectories retain existing public asset URLs for compatibility.
- `src/tradarch/`: page rendering, data validation and build orchestration.
- `public/`: static images, fonts/vendor assets, research exhibits and other unchanged files copied to output.
- `outputs/traditionarchives-site/`: generated result. Do not edit it; rebuild from source instead.
- `work/`: historical migration/research tools and thin compatibility entrypoints. These are not a second production implementation.

JSON/CSV exports are generated from canonical content. Import-source files retain their original wording. Data, prose and image attributions were not edited during the refactor.

## Build architecture

`build.py` validates canonical records, copies static assets, renders base/legacy routes, applies the approved layout adapter, renders the final catalogue and assembles the archival-photo homepage. Rendered HTML is passed through an explicit in-memory page registry, never read from a previous build. All steps are invoked by one entrypoint.

The legacy layout adapters remain deliberately bounded modules (`base_site.py`, `review_layout.py`). They preserve the old routes and source-faithful imported HTML. The catalogue renders card/detail content directly from the same canonical record, without positional `zip` matching against generated HTML. It has no dependency on the order of records in an older page.

## Checks

```sh
python3 tests/check_site.py
python3 tests/output_snapshot.py outputs/traditionarchives-site
python3 -m unittest discover -s tests -p 'test_*.py'
```

The page snapshot was recorded before the refactor. Comparison covers all 47 HTML pages, ignoring cache-version hashes, removed duplicate SVG declarations and the internal inline-detail class/hook rename. It does not ignore text, destinations, ordering in generated HTML or other structure changes. Randomized client-side ordering is checked in the browser.

The static checker verifies existing local files/anchors, unique live IDs and one H1/main per page. Template content is not treated as live DOM IDs. See `reports/refactor-verification-2026-12-17.md` for the manual browser checks and scope limits.

Use the source files for future changes. The old `work/build_*.py` entrypoints now forward to the complete build for compatibility.

## GitHub Pages publication

The repository workflow builds and validates the source, then `prepare_pages.py` promotes the reviewed design to the public homepage and adapts root-relative URLs to the Pages base path. The custom domain is `traditionarchives.org`, configured in GitHub Pages settings; Nano manages its DNS. The `www` variant redirects to the apex domain. CMS authentication uses `https://traditionarchives.org` as its allowed origin.

```sh
python3 build.py
python3 prepare_pages.py --base-path /traditionarchives.org/
```
