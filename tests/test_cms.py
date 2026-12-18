"""Exercise content written by the CMS rather than mirroring its configuration."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json, os, shutil, subprocess, sys
ROOT = Path(__file__).resolve().parents[1]

class CmsPublishing(TestCase):
    def test_new_news_upload_and_resource_reach_rendered_site(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            content = root / 'content'
            shutil.copytree(ROOT / 'content', content)
            path = content / 'news-updates.json'
            data = json.loads(path.read_text())
            data['items'].insert(0, {
                'id': 'cms-test-notice', 'title': 'CMS integration test',
                'meta': 'An event date', 'summary': 'A newly authored notice.',
                'paragraphs': ['A full paragraph.'], 'tags': ['Workshop'],
                'published_on': '2026-12-18',
                'image': {'asset': '/assets/images/bergen-kyrre-kverndokk-2026.png', 'alt': 'Opening', 'credit': 'Caption'},
            })
            # Optional CMS image fields can be omitted or explicitly cleared.
            for suffix, image in [('upload-only', {'asset': '/assets/images/bergen-kyrre-kverndokk-2026.png'}), ('cleared', None)]:
                data['items'].append({
                    'id': 'cms-image-' + suffix, 'title': 'Optional image ' + suffix,
                    'summary': 'A notice with optional image metadata.', 'image': image,
                })
            path.write_text(json.dumps(data))
            path = content / 'digital-resources.json'
            data = json.loads(path.read_text())
            record = dict(data['records'][0], id='cms-test-resource', title='New resource from CMS', image='/assets/images/bergen-kyrre-kverndokk-2026.png')
            data['records'].append(record)
            path.write_text(json.dumps(data))
            output = root / 'site'
            subprocess.run([sys.executable, 'build.py', '--output', str(output)], cwd=ROOT, env={**os.environ, 'TRADARCH_CONTENT': str(content)}, check=True, capture_output=True)
            news = (output / 'previews/resource-catalogue/news/index.html').read_text()
            self.assertIn('id="cms-test-notice"', news)
            self.assertIn('18 December 2026', news)
            self.assertIn('src="/assets/images/bergen-kyrre-kverndokk-2026.png"', news)
            self.assertIn('alt="Optional image upload-only"', news)
            self.assertIn('id="cms-image-cleared"', news)
            self.assertNotIn('<figcaption></figcaption>', news)
            catalogue = (output / 'previews/resource-catalogue/resources/digital-resources/index.html').read_text()
            self.assertIn('New resource from CMS', catalogue)
            self.assertIn('src="/assets/images/bergen-kyrre-kverndokk-2026.png"', catalogue)
