import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/codex-plugin-vector-foundry'
SKILL = PLUGIN / 'skills/svg-icon-assets'
CLI = SKILL / 'scripts/icons.py'
CLOUD_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M1 1h14v14H1z"/></svg>'


class VectorFoundryTests(unittest.TestCase):
    def command(self, *args, expected=0):
        result = subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        return json.loads(result.stdout) if expected == 0 else result.stderr

    def test_manifests_align(self):
        portable = json.loads((PLUGIN / 'plugin.json').read_text(encoding='utf-8'))
        codex = json.loads((PLUGIN / '.codex-plugin/plugin.json').read_text(encoding='utf-8'))
        registry = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text(encoding='utf-8'))
        entry = registry['plugins'][0]
        self.assertEqual((ROOT / entry['source']['path']).resolve(), PLUGIN.resolve())
        self.assertEqual(entry['name'], portable['name'])
        self.assertEqual(codex['name'], portable['name'])
        self.assertEqual(codex['version'], portable['version'])
        self.assertEqual(codex['interface'], portable['extensions']['com.openai']['interface'])

    def test_service_lookup_resolves_oci_and_other_clouds(self):
        cases = (
            ('Oracle Object Storage', 'oci', 'oci:object-storage'),
            ('SQS', 'aws', 'aws:sqs'),
            ('Azure Blob Storage', 'azure', 'azure:blob-storage'),
            ('BigQuery', 'gcp', 'gcp:bigquery'),
        )
        for query, provider, service_id in cases:
            with self.subTest(query=query):
                result = self.command('service', query, '--provider', provider)
                self.assertEqual(result['status'], 'exact')
                self.assertEqual(result['results'][0]['id'], service_id)
        self.assertEqual(self.command('service', 'tiny purple foundry robot')['status'], 'not_found')

    def test_location_keeps_commercial_and_government_regions_distinct(self):
        result = self.command('region', 'Chicago', '--provider', 'oci')
        self.assertEqual(result['status'], 'candidates')
        self.assertEqual({row['id'] for row in result['results']}, {'us-chicago-1', 'us-gov-chicago-1'})
        result = self.command('region', 'us-central1-a', '--provider', 'gcp')
        self.assertEqual(result['results'][0]['kind'], 'zone')
        self.assertEqual(result['results'][0]['region'], 'us-central1')

    def test_icon_lookup_distinguishes_bundled_and_indexed_files(self):
        icon = self.command('search', 'Amazon API Gateway', '--library', 'aws')['icons'][0]
        self.assertEqual(icon['availability'], 'official')
        self.assertIn('awsstatic.com', icon['source'])
        audit = self.command('audit')
        self.assertEqual(audit['svg_variants'], 1896)
        self.assertEqual(audit['index_only_variants'], 3418 + 2630)

    def test_reicon_index_is_pinned_and_searchable_offline(self):
        source = SKILL / 'references' / 'reicon-index.json'
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         '542608a04b017b88430e7f5609f30f789063727f36135fa346ee924988c8a88f')
        libraries = self.command('libraries')
        self.assertEqual(libraries['reicon']['icons'], 2630)
        result = self.command('search', 'sort down', '--library', 'reicon')
        icon = next(icon for icon in result['icons'] if icon['name'] == 'sort-down')
        self.assertEqual(icon['availability'], 'source')
        self.assertEqual(icon['source'], 'https://reicon.dev/icon/sort-down')
        results = self.command('search', 'security badge', '--library', 'reicon')['icons']
        self.assertIn('shield-check', {icon['name'] for icon in results})
        audit = self.command('audit', '--library', 'reicon')
        self.assertEqual((audit['svg_variants'], audit['index_only_variants']), (0, 2630))

    def test_reicon_fetch_links_to_the_reviewable_source_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'reicon-export'
            error = self.command('fetch', '--library', 'reicon', '--name', 'sort-down',
                                 '--offline', '--out', target, expected=1)
            self.assertIn('reference catalog', error)
            self.assertIn('https://reicon.dev/icon/sort-down', error)
            self.assertFalse(target.exists())

    def test_service_icons_resolve_to_indexed_names(self):
        references = SKILL / 'references'
        services = json.loads((references / 'boardCloudServices.json').read_text(encoding='utf-8'))
        icons = json.loads((references / 'local-catalog.json').read_text(encoding='utf-8'))
        ids = {f'{library}:{name}' for library, index in icons.items() for name in index['icons']}
        self.assertEqual({row['icon'] for row in services if row.get('icon')} - ids, set())
        self.assertIn('pack_file', icons['oci']['icons']['document-understanding']['default'])

    def test_bundled_export_writes_svg_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = self.command('fetch', '--library', 'lucide', '--name', 'workflow', '--out', tmp)
            asset = Path(tmp) / record['file']
            self.assertEqual(record['sha256'], hashlib.sha256(asset.read_bytes()).hexdigest())
            self.assertTrue((Path(tmp) / 'licenses/lucide-LICENSE.txt').is_file())
            self.assertTrue((Path(tmp) / 'icons-manifest.json').is_file())

    def test_external_pack_requires_the_recorded_hash(self):
        sys.path.insert(0, str(CLI.parent))
        from icons import source_bytes
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'sample.svg'
            svg = CLOUD_SVG.encode()
            file.write_bytes(svg)
            record = {'pack_file': file.name, 'sha256': hashlib.sha256(svg).hexdigest()}
            self.assertEqual(source_bytes(record, tmp), svg)
            with self.assertRaisesRegex(ValueError, 'authorized local asset pack'):
                source_bytes(record, None)
            file.write_bytes(svg + b' ')
            with self.assertRaisesRegex(ValueError, 'hash does not match'):
                source_bytes(record, tmp)

    def test_candidate_validation_rejects_external_active_and_empty_svgs(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'draft.svg'
            file.write_text(CLOUD_SVG, encoding='utf-8')
            self.assertEqual(self.command('validate', file)['validation'], 'PASS')
            data = b'\xef\xbb\xbf' + CLOUD_SVG.encode()
            file.write_bytes(data)
            self.assertEqual(self.command('validate', file)['sha256'], hashlib.sha256(data).hexdigest())
            file.write_bytes(CLOUD_SVG.encode('utf-16-le'))
            self.assertIn('Icon operation failed', self.command('validate', file, expected=1))
            for content in (
                '<?xml-stylesheet type="text/css" href="/style.css"?>' + CLOUD_SVG,
                CLOUD_SVG.replace('<path', '<path onclick="alert(1)"'),
                CLOUD_SVG.replace('<path', '<path fill="url(https://example.org/asset)"'),
                CLOUD_SVG.replace('<path d="M1 1h14v14H1z"/>', ''),
            ):
                file.write_text(content, encoding='utf-8')
                with self.subTest(content=content):
                    self.assertIn('Icon operation failed', self.command('validate', file, expected=1))
