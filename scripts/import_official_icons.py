"""Create the standalone provider index from the SVG Icons provenance catalog."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile

REFERENCES = Path(__file__).resolve().parents[1] / 'plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references'
FORMATS = {
    'd1.awsstatic.com': 'svg',
    'arch-center.azureedge.net': 'svg',
    'services.google.com': 'svg',
    'docs.oracle.com': 'oci',
}


AZURE_V25 = (
    'https://arch-center.azureedge.net/icons/Azure_Public_Service_Icons_V25.zip',
    'f293d99252b3638557dd08ccbff9f2529083473d39b373fb2af29a7200351339',
)


def update_azure(archive_path, archives, entries):
    url, archive_digest = AZURE_V25
    if sha256(archive_path.read_bytes()).hexdigest() != archive_digest:
        raise ValueError('Input is not the verified Azure V25 archive')
    with ZipFile(archive_path) as archive:
        names = archive.namelist()
        for variants in entries['azure'].values():
            old_archive, path, digest, kind = variants['default']
            matches = [member for member in names if PurePosixPath(member).name == PurePosixPath(path).name]
            member = path if path in matches else matches[0] if len(matches) == 1 else None
            if member is None:
                continue
            variants['default'] = [archive_digest, member, sha256(archive.read(member)).hexdigest(), kind]
    archives[archive_digest] = url


def import_sources(original, azure_package):

    catalog = json.loads(original.read_text(encoding='utf-8'))
    archives, entries = {}, {}
    for library in ('aws', 'azure', 'gcp', 'oci'):
        for name, variants in catalog[library]['icons'].items():
            for theme, row in variants.items():
                url = row['source']
                parsed = urlsplit(url)
                if parsed.scheme != 'https' or parsed.hostname not in FORMATS or not row.get('archive_sha256'):
                    continue
                kind = FORMATS[parsed.hostname]
                digest = row['preparation']['source_sha256']
                if kind == 'oci':
                    kind = 'oci-stencil' if name != 'ai-data-platform' else 'oci-aidp'
                    if kind == 'oci-aidp':
                        # Hash of the complete official diagram before extracting the AIDP paths.
                        digest = '444e4b871add2cc582fc082b55ae1dab5ad1679594763ee909920e57037a73e7'
                package = row['archive_sha256']
                if archives.setdefault(package, url) != url:
                    raise ValueError('Conflicting official archive URLs')
                entries.setdefault(library, {}).setdefault(name, {})[theme] = [
                    package, row['archive_member'], digest, kind,
                ]
    if azure_package is not None:
        update_azure(azure_package, archives, entries)
    used = {row[0] for library in entries.values() for variants in library.values() for row in variants.values()}
    output = {'archives': {key: value for key, value in archives.items() if key in used}, 'entries': entries}
    content = json.dumps(output, ensure_ascii=False, indent=2)
    (REFERENCES / 'official-icons.json').write_text(content + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original_catalog', type=Path)
    parser.add_argument('--azure-v25', type=Path, help='Verified public Azure V25 ZIP')
    args = parser.parse_args()
    import_sources(args.original_catalog, args.azure_v25)
