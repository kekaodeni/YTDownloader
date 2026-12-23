"""Updater isolation, rollback and failure paths, all offline by default."""
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo

from packaging.version import Version
import pytest
import requests

from conftest import find_item, click_item, run_frames
from yt_downloader.core.errors import AppError, ErrorContext
from yt_downloader.engines import catalog, installer
from yt_downloader.engines.catalog import EngineCatalog, EngineError, Release, releases
from yt_downloader.engines.store import BUILTIN, EngineManager, verified, write_pair
from yt_downloader.engines.bootstrap import WheelFinder
from yt_downloader.services.network_policy import NetworkPolicy
from yt_downloader.services.settings_service import SettingsService
from yt_downloader.ui.engine_update import extractor_failure


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wheel(name='yt-dlp', version='2026.10.1.dev0', extra='', dependency='yt-dlp-ejs==0.9.0'):
    package = name.replace('-', '_')
    dist = package + '-' + version
    data = io.BytesIO()
    metadata = f'Name: {name}\nVersion: {version}\nRequires-Python: >=3.10\n'
    if name == 'yt-dlp':
        metadata += f'Requires-Dist: {dependency}; extra == "default"\n'
    raw = metadata.encode()
    with ZipFile(data, 'w') as z:
        z.writestr(dist + '.dist-info/WHEEL', 'Root-Is-Purelib: true\n')
        z.writestr(dist + '.dist-info/METADATA', raw)
        z.writestr(package + '/__init__.py', 'example = True')
        if extra:
            z.writestr(extra, 'bad')
    blob = data.getvalue()
    if isinstance(extra, str) and '\\' in extra:
        blob = blob.replace(extra.replace('\\','/').encode(), extra.encode())
    fn = dist + '-py3-none-any.whl'
    return Release(name, Version(version), fn, 'https://files.pythonhosted.org/packages/ab/12/' + fn,
                   len(blob), digest(blob), digest(raw)), blob


def pair(**options):
    engine, a = wheel(**options)
    solver, b = wheel('yt-dlp-ejs', '0.9.0')
    return (engine, solver), (a, b)


def cache(manager, version):
    folder = manager.root / 'new'
    folder.mkdir(parents=True)
    key = write_pair(folder, *pair(version=version))
    manager.versions.mkdir(exist_ok=True)
    folder.replace(manager.folder(key))
    return key


def test_index_pure_python_only():
    def item(v, **updates):
        r, _ = wheel(version=v)
        return dict({'filename': r.filename, 'url': r.url, 'size': r.size,
                     'hashes': {'sha256': r.digest}, 'core-metadata': {'sha256': r.metadata_hash}}, **updates)
    index = dict(name='yt-dlp', files=[item('2026.1.1'), item('2026.1.1.1.dev0'), item('2026.1.2rc1'),
        item('2026.2.1', yanked='security'), item('2026.2.2', url='https://files.pythonhosted.org.example/xx'),
        item('2026.3.1', **{'requires-python': '>=99'}), item('2026.4.1', size=999999999)])
    results = releases(index, 'yt-dlp')
    assert [(r.channel, r.reason) for r in results] == [('stable','python'), ('nightly',''), ('stable','')]
    assert results[1].version > results[2].version


@pytest.mark.parametrize('extra', ['../outside.py', 'yt_dlp/../bad.py', 'yt_dlp/a.dll', 'yt_dlp/setup.py',
    'yt_dlp/a.pyc', 'yt_dlp/.pth', 'foo.py', 'yt_dlp/X.exe', 'C:/boot.py', 'yt_dlp/__INIT__.py',
    r'yt_dlp\x.py', 'yt_dlp/script:ads.py', 'yt_dlp-2026.10.1.dev0.data/scripts/evil'])
def test_reject_unsafe_members(tmp_path, extra):
    with pytest.raises(EngineError):
        write_pair(tmp_path, *pair(extra=extra))


def test_reject_symlink(tmp_path):
    f = ZipInfo('yt_dlp/symlink.py')
    f.external_attr = 0o120777 << 16
    with pytest.raises(EngineError):
        write_pair(tmp_path, *pair(extra=f))


@pytest.mark.parametrize('dependency', ['yt-dlp-ejs==0.1.0', 'otherpackage==1', 'certifi>=9999', 'yt-dlp-ejs @ https://example.org/x '])
def test_unavailable_dependencies(tmp_path, dependency):
    with pytest.raises(EngineError, match='dependency'):
        write_pair(tmp_path, *pair(dependency=dependency))


def test_bad_sha256(tmp_path):
    (engine, solver), blobs = pair()
    with pytest.raises(EngineError, match='integrity'):
        write_pair(tmp_path, (replace(engine, digest='0'*64), solver), blobs)


def test_staged_pair_crash_and_offline_rollback(tmp_path):
    m = EngineManager(tmp_path)
    a = cache(m, '2026.10.1')
    m.stage(a)
    assert m.state['active'] == BUILTIN
    assert m.start() == a
    m.healthy()
    b = cache(m, '2026.10.2.dev0')
    m.stage(b)
    assert m.start() == b and m.state['trial']
    other = EngineManager(tmp_path)
    assert other.start() == a
    assert other.state['failed']['2026.10.2.dev0'] == 'probe'
    other.stage(BUILTIN)
    assert other.start() == BUILTIN
    assert other.state['previous'] == a
    other.stage(a)
    assert other.start() == a


@pytest.mark.parametrize('damage', ['modified', 'removed', 'state', 'missing'])
def test_corrupt_runtime_recovers(tmp_path, damage):
    m = EngineManager(tmp_path)
    a = cache(m, '2026.10.3')
    m.stage(a)
    m.start()
    m.healthy()
    if damage == 'state':
        m.path.write_bytes(b'{')
    elif damage == 'modified':
        (m.folder(a) / 'yt_dlp_ejs.whl').write_bytes(b'changed')
    elif damage == 'missing':
        (m.folder(a) / 'pair.json').unlink()
    else:
        (m.folder(a) / 'yt_dlp.whl').unlink()
    m = EngineManager(tmp_path)
    assert m.start() == BUILTIN
    assert m.state['recovered']


def test_wheel_import_is_scoped(tmp_path):
    key = write_pair(tmp_path, *pair())
    assert verified(tmp_path, key)
    finder = WheelFinder(tmp_path)
    assert finder.find_spec('yt_dlp') is not None
    assert finder.find_spec('requests') is None and finder.find_spec('sys') is None
    assert str(tmp_path) not in sys.path


def test_auto_check_and_reminder_cooldown(tmp_path):
    m = EngineManager(tmp_path)
    settings = dict(engine_channel='nightly', engine_auto_check=True, engine_version_locked=False)
    assert m.due(100000, settings)
    assert m.checked('nightly','2026.1.2',100000)
    assert not m.checked('nightly','2026.1.2',100001)
    assert not m.due(186400, settings)
    assert m.due(186401, settings)
    assert not m.due(186401, dict(settings, engine_version_locked=True))
    assert not m.due(186401, dict(settings, engine_auto_check=False))
    m.save(retry_after=200000)
    assert not m.due(186401, settings)


def test_cancel_and_disk_space(tmp_path, monkeypatch):
    cancel = threading.Event()
    c = EngineCatalog(NetworkPolicy('direct'), cancel)
    cancel.set()
    with pytest.raises(EngineError, match='cancelled'):
        c.refresh()
    cancel.clear()
    (engine, solver), _ = pair()
    c.matched[str(engine.version)] = solver
    m = EngineManager(tmp_path)
    monkeypatch.setattr(installer.shutil, 'disk_usage', lambda path: SimpleNamespace(free=0))
    with pytest.raises(EngineError, match='disk'):
        installer.install(m, c, engine, '', cancel, lambda *args: None)
    assert not m.state['pending']


def test_no_redirect_or_credential_fallback(monkeypatch):
    c = EngineCatalog(NetworkPolicy('custom', 'http://localhost:8000'), threading.Event())
    assert c.session.trust_env is False and c.session.proxies['https'] == 'http://localhost:8000'
    def get(url, **kwargs):
        assert kwargs['allow_redirects'] is False and kwargs['timeout']
        raise requests.Timeout()
    monkeypatch.setattr(c.session, 'get', get)
    with pytest.raises(requests.Timeout):
        c.refresh()


@pytest.mark.parametrize('code,site,message,want', [
    ('TEMPORARY_EXTRACTOR_ERROR', 'youtu.be', 'Signature extraction failed', True),
    ('TEMPORARY_EXTRACTOR_ERROR', 'www.youtube.com', 'Unable to extract player', True),
    ('TEMPORARY_EXTRACTOR_ERROR', 'youtube.com', 'This video is unavailable', False),
    ('TEMPORARY_EXTRACTOR_ERROR', 'notyoutube.com', 'Unable to extract player', False),
    ('COOKIE_INVALID', 'youtube.com', 'Unable to extract player', False),
    ('GEO_RESTRICTED', 'youtube.com', 'Unable to extract player', False),
    ('NETWORK_ERROR', 'youtube.com', 'Unable to extract player', False)])
def test_extractor_action_only_for_known_errors(code, site, message, want):
    assert extractor_failure(AppError(code, '', message, ErrorContext(url='https://'+site+'/x'))) is want


def test_history_confirmation_and_restart_guard(quick_window, qapp, tmp_path):
    w = quick_window
    w._select_page(3)
    w.settings_page.selectCategory(5)
    service = w.engines
    blocked = [True]
    service.configure(tmp_path, NetworkPolicy(), lambda: blocked[0])
    cat = EngineCatalog(NetworkPolicy(), service.cancelled)
    cat.versions = [wheel(version=f'2027.1.{i}')[0] for i in range(30,0,-1)]
    cat.matched[str(cat.versions[0].version)] = wheel('yt-dlp-ejs','0.9.0')[0]
    service._finished(('check',(cat,'stable',cat.versions[0],False,True),''))
    run_frames(qapp, 400)
    click_item(w,find_item(w,'engineManage'))
    run_frames(qapp)
    assert find_item(w,'engineHistory').property('visible')
    assert len(service.state['rows']) == 20
    service.more()
    assert len(service.state['rows']) == 31
    service.filter('stable', '2027.1.30')
    assert len(service.state['rows']) == 1
    service.choose('2027.1.30', True)
    run_frames(qapp)
    assert find_item(w,'engineConfirm').property('visible')
    assert not service.manager.state['pending']
    events = []
    service.restart.connect(lambda: events.append(1))
    service.update(pending='2027.1.30')
    service.requestRestart()
    assert not events
    blocked[0] = False
    service.requestRestart()
    assert events == [1]

def test_old_settings_and_update_options_roundtrip(tmp_path):
    path = tmp_path / "settings.json"
    service = SettingsService(path, default_download_directory=tmp_path)
    path.write_text(json.dumps(dict(schema_version=7, download_directory=str(tmp_path), auto_check_updates=False)))
    old = service.load()
    assert old.engine_channel == 'nightly' and old.engine_auto_check and not old.engine_version_locked
    service.save(replace(old, engine_auto_check=False, engine_version_locked=True, engine_channel="stable"))
    saved = service.load()
    assert saved.engine_channel == 'stable' and saved.engine_version_locked and not saved.engine_auto_check
    assert not saved.auto_check_updates and saved.download_directory == str(tmp_path)
    with pytest.raises(ValueError):
        service.save(replace(old, engine_channel='master'))


def test_atomic_write_failure_cannot_mark_pending(tmp_path, monkeypatch):
    manager = EngineManager(tmp_path)
    key = cache(manager, '2026.12.7')
    manager.save(last_check=12345)
    def deny(*args):
        raise PermissionError()
    monkeypatch.setattr(Path, 'replace', deny)
    with pytest.raises(PermissionError):
        manager.stage(key)
    assert not manager.state['pending']
    disk = EngineManager(tmp_path)
    assert disk.state['active'] == BUILTIN and not disk.state['pending']


def test_untrusted_state_cannot_select_other_paths(tmp_path):
    m = EngineManager(tmp_path)
    m.save(active='../outside')
    new = EngineManager(tmp_path)
    assert new.start() == BUILTIN and new.state['recovered']


def test_check_is_serial_and_auto_reminders_respect_lock(quick_window, tmp_path, monkeypatch):
    service = quick_window.engines
    service.configure(tmp_path, NetworkPolicy('direct'), lambda: False)
    tasks = []
    monkeypatch.setattr(service, '_run', lambda kind, fn: tasks.append(kind))
    service.settings.edit('engine_version_locked', True)
    service.tick()
    assert not tasks
    service.checkNow()
    service.checkNow()
    assert tasks == ['check']
    service.cancel()
    assert service.cancelled.is_set()
    service._finished(('check',None,'cancelled'))
    assert not service.state['busy'] and not service.state['error']


def test_rejected_candidate_does_not_replace_current(tmp_path,monkeypatch):
    manager = EngineManager(tmp_path)
    key = cache(manager, '2026.9.1')
    manager.stage(key)
    manager.start()
    manager.healthy()
    cancel = threading.Event()
    cat = EngineCatalog(NetworkPolicy(),cancel)
    (a,b),(blob1,blob2) = pair()
    cat.matched[str(a.version)] = b
    def fetch(url, limit, progress):
        blob = blob1 if url == a.url else blob2
        progress(len(blob))
        return blob
    def reject(*args):
        raise EngineError('probe')
    monkeypatch.setattr(cat,'read',fetch)
    monkeypatch.setattr(installer,'probe',reject)
    statuses=[]
    with pytest.raises(EngineError,match='probe'):
        installer.install(manager,cat,a,'',cancel,lambda phase,pct:statuses.append((phase,pct)))
    assert statuses[-3:] == [('downloading',100),('verify',100),('probe_busy',100)]
    assert manager.state['active']==key and not manager.state['pending']
    assert not list((manager.root/'staging').iterdir())


def test_exactly_three_cached_pairs_retained(tmp_path):
    m=EngineManager(tmp_path)
    keys=[]
    for day in range(1,5):
        key=cache(m, f'2026.11.{day}')
        keys.append(key)
        m.stage(key)
        if day < 4:
            m.start()
            m.healthy()
    assert {entry.name for entry in m.versions.iterdir()} == set(keys[-3:])
