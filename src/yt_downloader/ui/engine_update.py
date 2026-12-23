"""Non-blocking yt-dlp update controller, separate from signed application updates."""
from __future__ import annotations

from datetime import datetime
import errno
from importlib import metadata
import threading
import time
from urllib.parse import urlsplit
import re

from packaging.version import Version
from PySide6.QtCore import QThreadPool, QTimer, Signal, Slot
import requests

from yt_downloader.engines.catalog import EngineCatalog, EngineError
from yt_downloader.engines.store import BUILTIN, EngineManager
from yt_downloader.engines.installer import install
from yt_downloader.ui.quick_state import ViewState


def extractor_failure(error):
    try:
        host = (urlsplit(error.context.url or '').hostname or '').lower()
    except ValueError:
        return False
    return (error.code == 'TEMPORARY_EXTRACTOR_ERROR'
            and (host in ('youtu.be', 'youtube.com') or host.endswith('.youtube.com'))
            and re.search(r'(?:unable to extract|signature extraction failed|nsig extraction failed|'
                          r'challenge solving failed|player response.*(?:invalid|missing))',
                          error.technical_message or '', re.I) is not None)


class EngineUpdateService(ViewState):
    _result = Signal(object)
    _progress = Signal(str, int)
    confirm = Signal()
    restart = Signal()

    def __init__(self, window):
        self.window = window
        self.settings = window.settings_page
        self.manager = None
        self.catalog = None
        self.cancelled = threading.Event()
        self.limit = 20
        self.query = self.channel = ''
        self._cache = {}
        self._selection = None
        self._closed = False
        self._blocked = lambda: True
        self._automatic = False
        super().__init__(window, active=self.settings.state['ytdlpVersion'], origin=BUILTIN,
                         busy=False, phase='', percent=0, rows=[], more=False, error='',
                         available='', target='', pending='', previous='', last='', badge=False,
                         blocked=True, downgrade=False, cached=False, notice=False)
        self._result.connect(self._finished)
        self._progress.connect(self._report)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.guard = QTimer(self)
        self.guard.setInterval(500)
        self.guard.timeout.connect(self._guard)
        self.settings.changed.connect(self._badge)

    def configure(self, data, network, blocked, manager=None):
        self.manager = manager or EngineManager(data)
        self._blocked = blocked
        self.network = network
        try:
            self.builtin = metadata.version('yt-dlp')
        except metadata.PackageNotFoundError:
            self.builtin = self.state['active']
        self.sync()

    def sync(self):
        state = self.manager.state
        active = state['active']
        self._cache = {BUILTIN: BUILTIN}
        for field in ('active', 'previous', 'pending'):
            key = state[field]
            version = self.manager.version(key)
            if version:
                self._cache[version] = key
        last = state.get('last_check')
        current = self.manager.version(active)
        self.current = Version(self.builtin if current == BUILTIN else current or self.builtin)
        available = state.get('available', '')
        try:
            if not available or Version(available) <= self.current or available in state['failed']:
                available = ''
        except (ValueError, TypeError):
            available = ''
        self.update(active=self.settings.state['ytdlpVersion'] if active == BUILTIN else current,
                    origin=BUILTIN if active == BUILTIN else ('nightly' if self.current.is_devrelease else 'stable'),
                    pending=self.manager.version(state['pending']), previous=self.manager.version(state['previous']),
                    last=datetime.fromtimestamp(last).strftime('%Y-%m-%d  %H:%M') if last else '',
                    available=available if not state['pending'] else '',
                    error='recovered' if state.get('recovered') else '')
        self._badge()
        if self.state['pending']:
            self._guard()
            self.guard.start()
        else:
            self.guard.stop()
        self._rows()

    def _badge(self):
        if self.manager:
            enabled = (not self.settings.state['engine_version_locked'] and
                       self.settings.state['engine_channel'] == self.manager.state.get('checked_channel'))
            self.update(badge=bool(self.state['pending'] or (enabled and self.state['available'])))

    def _guard(self):
        self.update(blocked=bool(self._blocked()))

    @Slot()
    def requestRestart(self):
        self._guard()
        if self.state['pending'] and not self.state['blocked'] and not self.state['busy']:
            self.restart.emit()

    @Slot()
    def tick(self):
        self.timer.start(60000)
        if self.manager.due(time.time(), self.settings.state):
            self._check(True)

    @Slot()
    def checkNow(self):
        self._check(False)

    @Slot(str)
    def changeChannel(self, channel):
        if channel in ('stable', 'nightly') and not self.state['busy']:
            self.settings.edit('engine_channel', channel)
            self.update(available='', target='', notice=False)
            self._check(False, True)

    @Slot()
    def history(self):
        if not self.catalog and not self.state['busy'] and self.manager and not self.state['pending']:
            self._check(False, history=True)

    def _check(self, automatic, switch=False, history=False):
        if not self.manager or self.state['busy'] or self._closed or (automatic and self._selection):
            return
        channel = self.settings.state['engine_channel']
        self._automatic = automatic
        self.cancelled.clear()
        self.update(busy=True, phase='checking', percent=0, error='', notice=False)
        def work():
            catalog = EngineCatalog(self.network, self.cancelled)
            catalog.refresh()
            latest = catalog.latest(channel, self.manager.state['failed'])
            return catalog, channel, latest, switch, history
        self._run('check', work)

    def _run(self, kind, fn):
        def task():
            result, error = None, ''
            try:
                result = fn()
            except EngineError as exc:
                error = str(exc)
            except requests.RequestException:
                error = 'network'
            except OSError as exc:
                error = 'disk' if exc.errno == errno.ENOSPC else 'storage'
            except Exception:
                error = 'integrity'
            if not self._closed:
                self._result.emit((kind, result, 'cancelled' if self.cancelled.is_set() else error))
        QThreadPool.globalInstance().start(task)

    @Slot(str, int)
    def _report(self, phase, percent):
        if self._state['busy']:
            self.update(phase=phase, percent=percent)

    @Slot(object)
    def _finished(self, outcome):
        if self._closed:
            return
        kind, result, error = outcome
        automatic = self._automatic
        self._automatic = False
        self.update(busy=False, phase='', percent=0)
        try:
            if error:
                self._selection = None
                if error == 'cancelled':
                    return
                if kind == 'check' and automatic:
                    self.manager.save(retry_after=time.time() + 3600)
                if kind == 'install' and error in ('probe', 'dependency', 'integrity'):
                    self.manager.reject(self.state['target'], error)
                    self.sync()
                self.update(error=error)
                self._rows()
                return
            if kind == 'check':
                self.catalog, channel, latest, switch, history = result
                key = str(latest.version) if latest else ''
                available = key if latest and latest.version > self.current else ''
                notify = self.manager.checked(channel, available, compatible=key)
                self.sync()
                if not latest:
                    self.update(error='dependency')
                elif switch and latest.version != self.current and not self.state['pending']:
                    self.choose(key, False)
                elif available and not history and (not automatic or (notify and self.state['badge'])):
                    self.update(notice=True)
                elif not self.state['pending']:
                    self.update(phase='latest' if not available else '')
                return
            if kind == 'preview':
                self.confirm.emit()
                return
            key, lock = result
            self.manager.stage(key, checked=True)
            self.settings.edit('engine_version_locked', lock)
            if self.settings._autosave_timer.isActive():
                self.settings.save()
            self.update(notice=False)
            self.sync()
        except OSError:
            self.update(error='storage')
        except Exception:
            self.update(error='integrity')

    @Slot(str, str)
    def filter(self, channel, query):
        self.channel, self.query = channel, query.strip()
        self.limit = 20
        self._rows()

    @Slot()
    def more(self):
        self.limit += 20
        self._rows()

    def _rows(self):
        if not self.manager:
            return
        rows = []
        state = self.manager.state
        latest = state.get('compatible', '')
        def add(key, channel, reason=''):
            if self.channel and channel != self.channel:
                return
            label = self.builtin if key == BUILTIN else key
            if self.query and re.sub(r"(?<=\.)0(?=\d)", "", self.query) not in label:
                return
            status = ''
            if key in self._cache:
                status = ('current' if self._cache[key] == state['active'] else
                          'pending' if self._cache[key] == state['pending'] else 'cached')
            elif key in state['failed']:
                status = 'failed'
            elif key == latest:
                status = 'compatible'
            rows.append(dict(key=key, version=label, channel=channel, status=status, reason=reason))
        for key in self._cache:
            add(key, BUILTIN if key == BUILTIN else ('nightly' if Version(key).is_devrelease else 'stable'))
        if self.catalog:
            for release in self.catalog.versions:
                key = str(release.version)
                if key not in self._cache:
                    add(key, release.channel, self.catalog.errors.get(key, ''))
                if len(rows) > self.limit:
                    break
        self.update(rows=rows[:self.limit], more=len(rows) > self.limit)

    @Slot(str, bool)
    def choose(self, key, lock):
        if not self.manager or self.state['busy'] or self.state['pending']:
            return
        cached = self._cache.get(key)
        release = next((r for r in self.catalog.versions if str(r.version) == key), None) if self.catalog else None
        if not cached and not release:
            # A persisted notification needs fresh trusted metadata before confirmation.
            self._check(False, True)
            return
        if cached == self.manager.state['active']:
            return
        self._selection = (release, cached, lock or key == BUILTIN or self.settings.state['engine_version_locked'])
        self.update(target=key, downgrade=Version(self.builtin if key == BUILTIN else key) < self.current,
                    cached=bool(cached), error='', notice=False)
        if cached or key in self.catalog.matched:
            self.confirm.emit()
        else:
            self.cancelled.clear()
            self.update(busy=True, phase='checking')
            self._run('preview', lambda: self.catalog.resolve(release))

    @Slot()
    def decline(self):
        self._selection = None

    @Slot()
    def apply(self):
        if not self._selection or self.state['busy'] or self.state['pending']:
            return
        release, cached, lock = self._selection
        self._selection = None
        self.cancelled.clear()
        self.update(busy=True, phase='verify' if cached else 'downloading', percent=0)
        self._run('install', lambda: (install(self.manager, self.catalog, release, cached,
                                              self.cancelled, self._progress.emit), lock))

    @Slot()
    def cancel(self):
        self.cancelled.set()

    @Slot()
    def later(self):
        self.update(notice=False)

    @Slot()
    def openSettings(self):
        self.window._select_page(3)
        self.settings.selectCategory(5)
        self.update(notice=False)

    def close(self):
        self._closed = True
        self.cancel()
        self.timer.stop()
        self.guard.stop()
