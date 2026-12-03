import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

SCRIPTS = Path(__file__).resolve().parents[1] / 'plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts'
sys.path.insert(0, str(SCRIPTS))
from icons import checked_path, load_icon_catalog, static_svg
import official_svg

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="16" height="16"/></svg>'


def fixture_package():
    buffer = io.BytesIO()
    with ZipFile(buffer, 'w') as archive:
        archive.writestr('set/service.svg', SVG)
    return buffer.getvalue()


class OfficialSvgTests(unittest.TestCase):
    def test_download_and_offline_reuse_preserve_svg_and_provenance(self):
        data = fixture_package()
        source = {
            'url': 'https://d1.awsstatic.com/fixture.zip',
            'archive_sha256': official_svg.digest(data),
            'member': 'set/service.svg',
            'source_sha256': official_svg.digest(SVG),
            'kind': 'svg',
        }
        with tempfile.TemporaryDirectory() as cache, patch.object(official_svg, 'download', return_value=data) as download:
            vector, origin = official_svg.fetch_official('aws', source, cache, checked_path)
            self.assertEqual(vector, SVG)
            self.assertEqual(origin['derivation'], 'original-svg')
            self.assertEqual(origin['source_sha256'], official_svg.digest(vector))
            self.assertEqual(origin['archive_member'], 'set/service.svg')
            self.assertEqual(official_svg.fetch_official('aws', source, cache, checked_path, offline=True), (vector, origin))
            download.assert_called_once_with(source['url'], 'd1.awsstatic.com')
            (Path(cache) / (source['archive_sha256'] + '.zip')).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Cached official archive hash does not match'):
                official_svg.fetch_official('aws', source, cache, checked_path, offline=True)
            download.assert_called_once()

    def test_rejects_wrong_hosts_and_archive_or_member_hashes(self):
        data = fixture_package()
        host = 'd1.awsstatic.com'
        with tempfile.TemporaryDirectory() as cache, patch.object(official_svg, 'download', return_value=data) as download:
            userinfo_host = '@'.join((host, 'elsewhere.test'))
            for url in ('http://d1.awsstatic.com/test.zip', f'https://{userinfo_host}/test.zip',
                        'https://127.0.0.1/test.zip'):
                with self.assertRaisesRegex(ValueError, 'Unexpected official archive URL'):
                    official_svg.archive_bytes(url, 'a' * 64, host, cache, checked_path, False)
            download.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'Official archive changed'):
                official_svg.archive_bytes('https://d1.awsstatic.com/test.zip', 'a' * 64, host, cache, checked_path, False)
            self.assertFalse(list(Path(cache).iterdir()))
        with self.assertRaisesRegex(ValueError, 'Unexpected official archive URL'):
            official_svg.ProviderRedirect(host).redirect_request(None, None, 302, '', {}, 'https://other.test/redirect.zip')
        with self.assertRaisesRegex(ValueError, 'recorded hash'):
            official_svg.extract(data, 'set/service.svg', 'a' * 64, 'svg')

    def test_static_vendor_vectors_require_safe_xml(self):
        self.assertEqual(static_svg(SVG, allow_dimensions=True).get('width'), '16')
        external = SVG.replace(b'<rect ', b'<rect onload="alert(1)" ')
        for data in (external, b'<?xml-stylesheet href="/external.css"?>' + SVG, SVG.decode().encode('utf-16')):
            with self.assertRaises((UnicodeError, ValueError)):
                static_svg(data, allow_dimensions=True)

    def test_catalog_connects_each_cloud_to_a_verified_official_source(self):
        catalog = load_icon_catalog()
        examples = {
            'aws': ('amazon-api-gateway', 'svg'),
            'azure': ('storage-accounts', 'svg'),
            'gcp': ('bigquery', 'svg'),
            'oci': ('object-storage', 'oci-stencil'),
        }
        for provider, (name, kind) in examples.items():
            record = catalog[provider]['icons'][name]['default']['official']
            self.assertEqual(record['kind'], kind)
            official_svg.verify_url(record['url'], official_svg.SOURCES[provider][0])
        self.assertIn('file', catalog['oci']['icons']['okit-object-storage']['default'])
        self.assertNotIn('official', catalog['oci']['icons']['document-understanding']['default'])
