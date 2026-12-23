"""On-disk engine pairs. Wheels are never unpacked, installed by pip or added to sys.path."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import zipfile

from packaging.version import Version
from .catalog import DIGEST, MAX_WHEEL, EngineError, check, dependencies

BUILTIN = 'builtin'
PACKAGES = ('yt_dlp', 'yt_dlp_ejs')


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def read_json(path):
    check(path.stat().st_size < 256 * 1024 and not path.is_symlink())
    result = json.loads(path.read_bytes())
    check(type(result) is dict)
    return result


def safe_folder(folder):
    return folder.is_dir() and not folder.is_symlink() and not getattr(folder, 'is_junction', lambda: False)()


def validate_wheel(path, package, record):
    check(not path.is_symlink() and 0 < path.stat().st_size <= MAX_WHEEL)
    check(sha256(path.read_bytes()).hexdigest() == record['sha256'])
    version = Version(record['version'])
    name = package.replace('_', '-')
    prefix = f'{package}-{version}'
    with zipfile.ZipFile(path) as wheel:
        check(len(wheel.filelist) <= 4000)
        total = 0
        seen = set()
        for item in wheel.infolist():
            entry = item.filename
            total += item.file_size
            check(total <= 64 * 1024**2 and item.file_size <= 8 * 1024**2)
            check(stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG))
            check(entry == item.orig_filename and entry.casefold() not in seen and len(entry) < 300)
            seen.add(entry.casefold())
            check(not any(c in entry for c in '\\:\0') and
                  all(part and part == part.rstrip(' .') for part in entry.split('/')))
            if entry.startswith(package + '/'):
                check(entry.endswith(('.py', '.js')) and entry != package + '/setup.py')
            elif entry.startswith(prefix + '.dist-info/'):
                check(entry.split('.dist-info/', 1)[1] in (
                    'WHEEL', 'METADATA', 'RECORD', 'entry_points.txt', 'licenses/LICENSE', 'LICENSE'))
            else:
                check(package == 'yt_dlp' and entry.startswith(prefix + '.data/data/share/') and
                      entry.rsplit('/', 1)[-1] in ('yt-dlp', 'README.txt', 'yt-dlp.fish', 'yt-dlp.1', '_yt-dlp'))
        check(package + '/__init__.py' in seen)
        check(b'Root-Is-Purelib: true' in wheel.read(prefix + '.dist-info/WHEEL'))
        blob = wheel.read(prefix + '.dist-info/METADATA')
        check(sha256(blob).hexdigest() == record['metadata'])
        return dependencies(blob, name, version)


def verified(folder, key):
    check(safe_folder(folder) and DIGEST.fullmatch(key))
    manifest = folder / 'pair.json'
    pair = read_json(manifest)
    check(sha256(manifest.read_bytes()).hexdigest() == key and set(pair) == set(PACKAGES))
    engine, solver = PACKAGES
    spec = validate_wheel(folder / (engine + '.whl'), engine, pair[engine])
    validate_wheel(folder / (solver + '.whl'), solver, pair[solver])
    check(Version(pair[solver]['version']) in spec, 'dependency')
    return pair


def write_pair(folder, releases, blobs):
    pair = {}
    for package, release, data in zip(PACKAGES, releases, blobs, strict=True):
        check(release.name == package.replace('_', '-') and len(data) == release.size)
        pair[package] = dict(version=str(release.version), sha256=release.digest, metadata=release.metadata_hash)
        (folder / (package + '.whl')).write_bytes(data)
    path = folder / 'pair.json'
    atomic_json(path, pair)
    key = sha256(path.read_bytes()).hexdigest()
    verified(folder, key)
    return key


class EngineManager:
    def __init__(self, data):
        self.root = Path(data) / 'engines'
        self.path = self.root / 'state.json'
        self.versions = self.root / 'versions'
        self.state = dict(active=BUILTIN, previous='', pending='', trial=False, failed={})
        if self.path.is_file():
            try:
                state = read_json(self.path)
                for field in ('active', 'previous', 'pending'):
                    check(state[field] in ('', BUILTIN) or DIGEST.fullmatch(state[field]))
                check(state['active'] and isinstance(state.get('failed'), dict))
                for field in ('last_check', 'last_notice', 'retry_after'):
                    check(type(state.get(field, 0)) in (int, float) and 0 <= state.get(field, 0) < 10**11)
                for field in ('active_version', 'available', 'checked_channel', 'notified'):
                    check(isinstance(state.get(field, ''), str))
                check(type(state.get('trial')) is bool)
                self.state.update(state)
            except Exception:
                self.state['recovered'] = True

    def save(self, **changes):
        updated = {**self.state, **changes}
        atomic_json(self.path, updated)
        self.state = updated

    def folder(self, key):
        check(DIGEST.fullmatch(key))
        check(safe_folder(self.root) and safe_folder(self.versions))
        return self.versions / key

    def version(self, key):
        if not key or key == BUILTIN:
            return key
        try:
            return str(Version(read_json(self.folder(key) / 'pair.json')['yt_dlp']['version']))
        except Exception:
            return ''

    def stage(self, key, *, checked=False):
        check(key != self.state['active'])
        if key != BUILTIN and not checked:
            verified(self.folder(key), key)
        failures = dict(self.state['failed'])
        failures.pop(self.version(key), None)
        self.save(pending=key, failed=failures, recovered=False, available='')
        self.prune()

    def reject(self, version, reason):
        failed = {**self.state['failed'], version: reason}
        self.save(failed=dict(list(failed.items())[-32:]))

    def recover(self):
        active = self.state['active']
        previous = self.state['previous'] or BUILTIN
        failed = dict(self.state['failed'])
        failed[self.version(active) or self.state.get('active_version', '')] = 'probe'
        self.save(active=previous, previous='', pending='', trial=False, failed=failed,
                  active_version=self.version(previous), recovered=True)

    def start(self):
        if self.state.get('trial'):
            self.recover()
        pending = self.state['pending']
        if pending:
            self.save(active=pending, active_version=self.version(pending), previous=self.state['active'],
                      pending='', trial=pending != BUILTIN)
        for _ in range(2):
            key = self.state['active']
            if key == BUILTIN:
                return key
            try:
                verified(self.folder(key), key)
                return key
            except Exception:
                self.recover()
        return BUILTIN

    def healthy(self):
        if self.state['trial']:
            self.save(trial=False)
        self.prune()

    def prune(self):
        if not safe_folder(self.root) or not safe_folder(self.versions):
            return
        keep = {self.state[k] for k in ('active', 'previous', 'pending')}
        try:
            folders = list(self.versions.iterdir())
        except OSError:
            return
        for folder in folders:
            if folder.name not in keep and DIGEST.fullmatch(folder.name) and safe_folder(folder):
                # Never recurse through a user-controlled tree.
                for name in ('pair.json', 'yt_dlp.whl', 'yt_dlp_ejs.whl'):
                    try:
                        (folder / name).unlink(missing_ok=True)
                    except OSError:
                        pass
                try:
                    folder.rmdir()
                except OSError:
                    pass

    def due(self, now, settings):
        return (settings['engine_auto_check'] and not settings['engine_version_locked']
                and not self.state['pending'] and now >= self.state.get('retry_after', 0)
                and (self.state.get('checked_channel') != settings['engine_channel']
                     or now - self.state.get('last_check', 0) >= 86400))

    def checked(self, channel, available, now=None, *, compatible=""):
        now = now or time.time()
        notify = bool(available and (available != self.state.get('notified')
                      or now - self.state.get('last_notice', 0) >= 86400))
        self.save(last_check=now, checked_channel=channel, retry_after=0,
                  available=available, compatible=compatible, recovered=False, **(dict(notified=available, last_notice=now) if notify else {}))
        return notify
