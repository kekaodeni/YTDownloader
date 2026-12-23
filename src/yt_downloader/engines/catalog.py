"""PEP 691 indexes and PEP 658 metadata. No pip, arbitrary URLs or redirects."""
from __future__ import annotations

from dataclasses import dataclass
from email.parser import BytesParser
from hashlib import sha256
from importlib import metadata
import json
import platform
import re
from urllib.parse import urlsplit

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version
import requests

ENGINE = 'yt-dlp'
EJS = 'yt-dlp-ejs'
ALLOWED = {'brotli', 'certifi', 'mutagen', 'pycryptodomex', 'requests', 'urllib3', 'websockets', 'curl-cffi'}
MAX_WHEEL = 12 * 1024**2
DIGEST = re.compile('[0-9a-f]{64}')


class EngineError(Exception):
    """Only expose stable, localizable reason codes to the presentation layer."""


def check(ok, reason='integrity'):
    if not ok:
        raise EngineError(reason)


def python_ok(spec):
    return SpecifierSet(spec or '').contains(platform.python_version(), prereleases=True)


@dataclass(frozen=True)
class Release:
    name: str
    version: Version
    filename: str
    url: str
    size: int
    digest: str
    metadata_hash: str
    reason: str = ''

    @property
    def channel(self):
        return 'nightly' if self.version.is_devrelease else 'stable'


def releases(index, name):
    check(name in (ENGINE, EJS) and canonicalize_name(index['name']) == name)
    result = {}
    for item in index['files']:
        filename = item['filename']
        if not filename.endswith('-py3-none-any.whl') or item.get('yanked', False) is not False:
            continue
        try:
            project, version, build, tags = parse_wheel_filename(filename)
            if (project != name or build or version.local or version.pre or version.post is not None
                    or version.epoch or version.is_devrelease and name == EJS):
                continue
            url = urlsplit(item['url'])
            if (url.scheme != 'https' or url.netloc != 'files.pythonhosted.org' or url.query
                    or url.fragment or not re.fullmatch(r'/packages/[0-9a-f/]+/' + re.escape(filename), url.path)):
                continue
            digest = item['hashes']['sha256']
            metadata_hash = (item.get('core-metadata') or item.get('data-dist-info-metadata') or {}).get('sha256', '')
            if not DIGEST.fullmatch(digest) or not 0 < item['size'] <= MAX_WHEEL:
                continue
            reason = '' if python_ok(item.get('requires-python')) else 'python'
            if not DIGEST.fullmatch(metadata_hash):
                reason = 'metadata'
            result[str(version)] = Release(name, version, filename, item['url'], item['size'],
                                           digest, metadata_hash, reason)
        except (AttributeError, ValueError, TypeError, KeyError):
            continue
    return sorted(result.values(), key=lambda x: x.version, reverse=True)


def dependencies(data, name, version):
    info = BytesParser().parsebytes(data, headersonly=True)
    check(canonicalize_name(info['Name']) == name and Version(info['Version']) == version)
    check(python_ok(info['Requires-Python']), 'python')
    ejs = None
    for entry in info.get_all('Requires-Dist', []):
        try:
            req = Requirement(entry)
        except ValueError as exc:
            raise EngineError('dependency') from exc
        if req.marker and not any(req.marker.evaluate({'extra': x}) for x in ('', 'default', 'curl-cffi')):
            continue
        key = canonicalize_name(req.name)
        check(not req.url and not req.extras, 'dependency')
        if name == ENGINE and key == EJS:
            check(ejs is None and req.specifier, 'dependency')
            ejs = req.specifier
        else:
            check(key in ALLOWED, 'dependency')
            try:
                check(metadata.version(key) in req.specifier, 'dependency')
            except metadata.PackageNotFoundError:
                raise EngineError('dependency') from None
    check(name == EJS or ejs is not None, 'dependency')
    return ejs


class EngineCatalog:
    def __init__(self, network, cancel):
        self.cancel = cancel
        self.session = requests.Session()
        self.session.trust_env = False
        snapshot = network.snapshot()
        if snapshot.mode == 'custom':
            self.session.proxies.update(https=snapshot.custom_proxy_url)
        elif snapshot.mode == 'system':
            self.session.proxies.update(snapshot.detected_proxies)
        self.versions = []
        self.solvers = []
        self.matched = {}
        self.errors = {}

    def read(self, url, limit, progress=None):
        check(not self.cancel.is_set(), 'cancelled')
        headers = {'Accept': 'application/vnd.pypi.simple.v1+json'} if url.endswith('/') else {}
        payload = bytearray()
        with self.session.get(url, stream=True, headers=headers, timeout=(6, 12), allow_redirects=False) as response:
            check(response.status_code == 200, 'network')
            check(int(response.headers.get('Content-Length', 0)) <= limit)
            for chunk in response.iter_content(65536):
                check(not self.cancel.is_set(), 'cancelled')
                check(len(payload) + len(chunk) <= limit)
                payload.extend(chunk)
                if progress:
                    progress(len(payload))
        return bytes(payload)

    def refresh(self):
        def index(name):
            return releases(json.loads(self.read(f'https://pypi.org/simple/{name}/', 12 * 1024**2)), name)
        self.versions = index(ENGINE)
        self.solvers = index(EJS)
        check(self.versions and self.solvers, 'metadata')
        self.errors = {str(x.version): x.reason for x in self.versions if x.reason}
        self.matched.clear()

    def _metadata(self, release):
        blob = self.read(release.url + '.metadata', 1024**2)
        check(sha256(blob).hexdigest() == release.metadata_hash)
        return dependencies(blob, release.name, release.version)

    def resolve(self, release):
        key = str(release.version)
        if key in self.errors:
            raise EngineError(self.errors[key])
        if key not in self.matched:
            try:
                spec = self._metadata(release)
                solver = next((x for x in self.solvers if not x.reason and x.version in spec), None)
                check(solver, 'dependency')
                self._metadata(solver)
                self.matched[key] = solver
            except EngineError as exc:
                if str(exc) not in ('cancelled', 'network'):
                    self.errors[key] = str(exc)
                raise
        return self.matched[key]

    def latest(self, channel, failed=()):
        attempts = 0
        for release in self.versions:
            key = str(release.version)
            if release.channel != channel or key in self.errors or key in failed:
                continue
            try:
                self.resolve(release)
                return release
            except EngineError as exc:
                if str(exc) not in ('dependency', 'python'):
                    raise
                attempts += 1
                if attempts == 8:
                    break
        return None
