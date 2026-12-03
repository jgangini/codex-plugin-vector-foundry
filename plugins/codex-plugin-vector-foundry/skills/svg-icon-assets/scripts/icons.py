"""Search and export bundled SVG assets offline. Python standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import unicodedata
import xml.etree.ElementTree as ET
from cloud_catalog import PROVIDERS, search as search_cloud
from svg_prepare import MAX_BYTES, geometry, validate_svg

SKILL = Path(__file__).resolve().parents[1]

def checked_path(path):
    path = Path(path).absolute()
    for parent in (path, *path.parents):
        if parent.is_symlink() or (parent.exists() and getattr(parent.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)):
            raise ValueError('Linked paths are not supported')
    return path

def bundled_path(value):
    relative = PurePosixPath(value)
    if relative.is_absolute() or not relative.parts or '..' in relative.parts or '\\' in value or ':' in value:
        raise ValueError('Unsafe bundled path')
    target = checked_path(SKILL.joinpath(*relative.parts))
    if not target.is_relative_to(SKILL.resolve()):
        raise ValueError('Resource leaves the skill')
    return target

def write_once(path, data):
    checked_path(path)
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError('Existing output differs; choose another output directory')
        return
    with path.open('xb') as stream:
        stream.write(data)

def normalized(text):
    return re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFKD', text).encode('ascii','ignore').decode().lower()).strip()

def select_asset(catalog, library, name, theme):
    entry = catalog[library]
    variants = entry['icons'].get(name)
    if variants is None:
        raise ValueError('Unknown icon; use search for an exact identifier')
    chosen = theme if theme in variants else ('default' if 'default' in variants else None)
    if chosen is None:
        raise ValueError('Requested theme is unavailable')
    return entry, variants[chosen], chosen

def source_bytes(record, pack):
    if 'file' in record:
        path = bundled_path(record['file'])
    else:
        name = record.get('pack_file')
        if not pack or not name:
            source = record.get('source')
            guidance = f' Official source: {source}' if source else ''
            raise ValueError('SVG requires an authorized local asset pack.' + guidance)
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*\.svg', name):
            raise ValueError('Unsafe asset pack filename')
        path = checked_path(Path(pack) / name)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('Expected a local SVG file under the size limit')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('Asset hash does not match the catalog')
    validate_svg(data)
    return data


def validate_candidate(path):
    candidate = checked_path(path)
    if not candidate.is_file() or candidate.stat().st_size > MAX_BYTES:
        raise ValueError('Expected a local SVG file under the size limit')
    data = candidate.read_bytes()
    text = data.decode('utf-8-sig')
    declaration = re.match(r'<\?xml\s+([^?]*)\?>', text)
    if declaration:
        encoding = re.search(r'\bencoding\s*=\s*[\x22\x27]([^\x22\x27]+)', declaration[1])
        if encoding and encoding[1].lower() != 'utf-8':
            raise ValueError('Candidate must use UTF-8')
        text = text[declaration.end():]
    if '\x00' in text or '<?' in text:
        raise ValueError('Candidate contains null bytes or processing instructions')
    root = validate_svg(data)
    if not geometry(root):
        raise ValueError('SVG has no supported vector shape elements')
    return {'validation': 'PASS', 'sha256': hashlib.sha256(data).hexdigest(),
            'bytes': len(data), 'viewBox': root.get('viewBox')}


def fetch_icon(args, catalog):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', args.name):
        raise ValueError('Unsafe icon identifier')
    if args.color and (args.library != 'lucide' or not re.fullmatch(r'#[0-9a-fA-F]{6}', args.color)):
        raise ValueError('Only Lucide supports an explicit six-digit color')
    entry, source, variant = select_asset(catalog, args.library, args.name, args.theme)
    data = source_bytes(source, args.asset_pack)
    root = validate_svg(data)
    if args.color:
        root.set('color', args.color)
    root.set('width', str(args.size or (24 if args.library == 'lucide' else 48)))
    root.set('height', str(args.size or (24 if args.library == 'lucide' else 48)))
    root.set('preserveAspectRatio', 'xMidYMid meet')
    rendered = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    validate_svg(rendered)
    filename = f'{args.library}-{args.name}' + (f'-{variant}' if variant != 'default' else '') + '.svg'
    if args.library != 'lucide':
        rendered = data
    record = dict(source, library=args.library, name=args.name, theme=variant, file=filename, bundled_sha256=source['sha256'], sha256=hashlib.sha256(rendered).hexdigest(), color=args.color)
    out = checked_path(args.out)
    manifest_path = checked_path(out / 'icons-manifest.json')
    manifest = json.loads(manifest_path.read_text('utf-8')) if manifest_path.exists() else {'version':2, 'icons':[]}
    previous = next((item for item in manifest['icons'] if item['file'] == filename), None)
    if previous is not None and previous != record:
        raise ValueError('Existing provenance differs; choose another output directory')
    files = [(out / filename, rendered)]
    for value in entry['license_files']:
        files.append((out / 'licenses' / Path(value).name, bundled_path(value).read_bytes()))
    # Inspect all destination files before writing any of them.
    for path, content in files:
        checked_path(path)
        if path.exists() and path.read_bytes() != content:
            raise FileExistsError('Existing output differs; choose another output directory')
    out.mkdir(parents=True, exist_ok=True)
    for path, content in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_once(path, content)
    if previous is None:
        manifest['icons'].append(record)
        temporary = checked_path(out / '.icons-manifest.tmp')
        with temporary.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
        os.replace(temporary, manifest_path)
    return record

def search_catalog(catalog, query, library=None, limit=40):
    terms = normalized(query).split()
    if not terms:
        raise ValueError('Query must contain an icon name or alias')
    result = []
    for lib, entry in catalog.items():
        if library and lib != library:
            continue
        for name, variants in entry['icons'].items():
            first = next(iter(variants.values()))
            haystack = normalized(' '.join([lib,name,first['label'],first.get('category',''),*first.get('aliases',[])]))
            if all(t in haystack for t in terms):
                result.append({'library':lib,'name':name,'label':first['label'],'variants':list(variants),'status':first['status'],'contrast':first['preparation']['contrast'],
                    'availability':'bundled' if 'file' in first else 'local_pack' if 'pack_file' in first else 'source',
                    'source':first.get('source')})
    result.sort(key=lambda r:(r['status'] != 'current', r['library'], r['name']))
    return {'matches':len(result),'returned':min(limit,len(result)),'icons':result[:limit]}

def audit(catalog, library=None, pack=None):
    count = 0
    indexed_only = 0
    for lib, entry in catalog.items():
        if library and lib != library:
            continue
        for variants in entry['icons'].values():
            for record in variants.values():
                if 'file' in record or (pack and 'pack_file' in record):
                    source_bytes(record, pack)
                    count += 1
                else:
                    indexed_only += 1
        for notice in entry['license_files']:
            bundled_path(notice).read_bytes()
    return {'validation':'PASS','svg_variants':count,'index_only_variants':indexed_only,'network_required':False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    search = sub.add_parser('search')
    search.add_argument('query')
    search.add_argument('--library')
    search.add_argument('--limit', type=int, default=40)
    fetch = sub.add_parser('fetch')
    fetch.add_argument('--library', required=True)
    fetch.add_argument('--name', required=True)
    fetch.add_argument('--theme', choices=['light','dark'], default='light')
    fetch.add_argument('--out', required=True)
    fetch.add_argument('--color')
    fetch.add_argument('--size', type=int)
    fetch.add_argument('--asset-pack', type=Path, help='Authorized Whiteboard SVG catalog directory')
    verify = sub.add_parser('audit')
    verify.add_argument('--library')
    verify.add_argument('--asset-pack', type=Path)
    for kind in ('service', 'region'):
        lookup = sub.add_parser(kind)
        lookup.add_argument('query')
        lookup.add_argument('--provider', choices=PROVIDERS)
        lookup.add_argument('--limit', type=int, default=20)
    candidate = sub.add_parser('validate')
    candidate.add_argument('path', type=Path)
    sub.add_parser('libraries')
    args = parser.parse_args()
    if args.command in ('service', 'region', 'validate'):
        if args.command == 'validate':
            result = validate_candidate(args.path)
        else:
            if not 1 <= args.limit <= 500:
                parser.error('Limit must be between 1 and 500')
            result = search_cloud(args.command, args.query, normalized, args.provider, args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    catalog = json.loads((SKILL/'references/local-catalog.json').read_text('utf-8'))
    if getattr(args,'library',None) and args.library not in catalog:
        parser.error('Unknown library; use libraries')
    if args.command == 'fetch' and args.size is not None:
        if not 1 <= args.size <= 4096 or args.library != 'lucide':
            parser.error('Only Lucide supports sizes between 1 and 4096')
    if args.command == 'search' and not 1 <= args.limit <= 500:
        parser.error('Limit must be between 1 and 500')
    if args.command == 'search':
        result = search_catalog(catalog,args.query,args.library,args.limit)
    elif args.command == 'fetch':
        result = fetch_icon(args,catalog)
    elif args.command == 'audit':
        result = audit(catalog, args.library, args.asset_pack)
    else:
        result = {lib:{'icons':len(entry['icons']),'variants':sum(len(i) for i in entry['icons'].values())} for lib,entry in catalog.items()}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, ET.ParseError, KeyError) as error:
        print(f'Icon operation failed: {error}',file=sys.stderr)
        raise SystemExit(1)
