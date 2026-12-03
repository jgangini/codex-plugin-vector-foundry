"""Import reviewed catalog snapshots from Whiteboard and the original SVG Icons skill."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'plugins/codex-plugin-vector-foundry/skills/svg-icon-assets'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def import_catalogs(original, whiteboard):
    references = SKILL / 'references'
    catalogs = whiteboard / 'src/whiteboard'
    whiteboard_catalog = whiteboard / 'public/board-icons/catalog/icons-manifest.json'
    pack_rows = {row['file']: row for row in read(whiteboard_catalog)['icons']}
    pack_names = {row['sha256']: row['file'] for row in pack_rows.values()}
    original_index = original / 'references/local-catalog.json'
    catalog = read(original_index)
    sources = {
        'icon_index_sha256': hashlib.sha256(original_index.read_bytes()).hexdigest(),
        'whiteboard_icon_manifest_sha256': hashlib.sha256(whiteboard_catalog.read_bytes()).hexdigest(),
    }
    for name in ('boardCloudServices.json', 'boardCloudLocations.json'):
        source = catalogs / name
        shutil.copyfile(source, references / name)
        sources[name] = hashlib.sha256(source.read_bytes()).hexdigest()

    for library, entry in catalog.items():
        for variants in entry['icons'].values():
            for variant in variants.values():
                source = variant.get('source')
                try:
                    public_source = urlsplit(source).scheme == 'https' if source else False
                except ValueError:
                    public_source = False
                selected = {key: variant[key] for key in ('label', 'category', 'aliases', 'status', 'sha256')}
                selected['preparation'] = {'contrast': variant['preparation']['contrast']}
                if public_source:
                    selected['source'] = source
                if library == 'lucide':
                    path = variant['file']
                    selected['file'] = path
                    target = SKILL / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(original / path, target)
                elif variant['sha256'] in pack_names:
                    selected['pack_file'] = pack_names[variant['sha256']]
                variant.clear()
                variant.update(selected)
        # Keep the public index to the fields used by the installed helper.
        for key in set(entry) - {'icons', 'license_files'}:
            del entry[key]

    board_index = read(catalogs / 'boardIconCatalog.json')
    for icon_id, library, label, category, aliases, filename, *_ in board_index:
        _, _, name = icon_id.partition(':')
        if library == 'lucide' or library not in catalog:
            continue
        existing = catalog[library]['icons'].setdefault(name, {})
        original = existing.get('default')
        if existing and (not original or original.get('pack_file')):
            continue
        row = pack_rows[filename]
        record = {
            'label': label, 'category': category, 'aliases': aliases,
            'status': row['status'], 'sha256': row['sha256'], 'pack_file': filename,
            'preparation': {'contrast': row['preparation']['contrast']},
        }
        if row.get('source', '').startswith('https://'):
            record['source'] = row['source']
        existing['default'] = record

    write(references / 'local-catalog.json', catalog)
    write(references / 'catalog-sources.json', sources)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill', type=Path, required=True)
    parser.add_argument('--whiteboard', type=Path, required=True)
    args = parser.parse_args()
    import_catalogs(args.skill, args.whiteboard)
