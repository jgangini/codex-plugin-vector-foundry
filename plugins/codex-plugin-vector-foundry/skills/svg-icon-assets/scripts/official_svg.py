"""Fetch and extract verified provider packages without executing their contents."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

from svg_prepare import MAX_BYTES

MAX_ARCHIVE = 32 * 1024 * 1024
SOURCES = {
    'aws': ('d1.awsstatic.com', 'https://aws.amazon.com/architecture/icons/'),
    'azure': ('arch-center.azureedge.net', 'https://learn.microsoft.com/en-us/azure/architecture/icons/'),
    'gcp': ('services.google.com', 'https://cloud.google.com/icons'),
    'oci': ('docs.oracle.com', 'https://docs.oracle.com/en-us/iaas/Content/General/Reference/graphicsfordiagrams.htm'),
}


def digest(data):
    return sha256(data).hexdigest()


def verify_url(url, host):
    address = urlsplit(url)
    if (address.scheme != 'https' or address.netloc != host or
            not address.path.lower().endswith('.zip') or address.query or address.fragment):
        raise ValueError('Unexpected official archive URL')


class ProviderRedirect(HTTPRedirectHandler):
    def __init__(self, host):
        self.host = host

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        verify_url(newurl, self.host)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, host):
    verify_url(url, host)
    opener = build_opener(ProviderRedirect(host))
    with opener.open(Request(url, headers={'User-Agent': 'Vector-Foundry'}), timeout=20) as response:
        verify_url(response.url, host)
        data = response.read(MAX_ARCHIVE + 1)
    if len(data) > MAX_ARCHIVE:
        raise ValueError('Official archive exceeds the size limit')
    return data


def archive_bytes(url, expected, host, cache, checked_path, offline):
    verify_url(url, host)
    if not re.fullmatch(r'[0-9a-f]{64}', expected):
        raise ValueError('Invalid official archive digest')
    path = checked_path(Path(cache) / (expected + '.zip'))
    if path.exists():
        if not path.is_file() or path.stat().st_size > MAX_ARCHIVE:
            raise ValueError('Invalid cached official archive')
        data = path.read_bytes()
        if digest(data) == expected:
            return data
        if offline:
            raise ValueError('Cached official archive hash does not match')
    if offline:
        raise ValueError('Official archive is not cached')
    data = download(url, host)
    if digest(data) != expected:
        raise ValueError('Official archive changed; use the provider page to review the latest package')
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return data


def archive_member(archive, member):
    info = archive.getinfo(member)
    if (info.is_dir() or info.file_size > MAX_BYTES or
            ((info.external_attr >> 16) & 0o170000) == 0o120000):
        raise ValueError('Invalid file in the official archive')
    with archive.open(info) as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Official file exceeds the size limit')
    return data


def extract(data, member, expected, kind):
    with ZipFile(BytesIO(data)) as archive:
        if kind == 'oci-stencil':
            from oci_official import stencil_svg
            library = archive_member(archive, 'OCI Style Guide for Drawio/OCI Library.xml')
            return stencil_svg(library, member, expected), 'converted-vector'
        icon = archive_member(archive, member)
    if kind == 'oci-aidp':
        from oci_official import aidp_svg
        return aidp_svg(icon, expected), 'extracted-vector'
    if kind != 'svg' or digest(icon) != expected:
        raise ValueError('Official SVG does not match its recorded hash')
    return icon, 'original-svg'


def fetch_official(library, source, cache, checked_path, offline=False):
    host, documentation = SOURCES[library]
    try:
        data = archive_bytes(source['url'], source['archive_sha256'], host, cache, checked_path, offline)
        icon, derivation = extract(data, source['member'], source['source_sha256'], source['kind'])
    except (BadZipFile, KeyError, ValueError, OSError) as error:
        raise ValueError(f'{error}. Official library: {documentation}') from error
    return icon, {
        'origin': 'official', 'derivation': derivation, 'source': source['url'],
        'source_page': documentation, 'archive_member': source['member'],
        'archive_sha256': source['archive_sha256'], 'source_sha256': source['source_sha256'],
    }
