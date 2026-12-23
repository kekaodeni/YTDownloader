"""Pin one verified runtime before any business imports, including spawned helpers."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from zipimport import zipimporter

from yt_downloader.infrastructure.paths import AppPaths
from .store import BUILTIN, PACKAGES, EngineManager, check, verified

SESSION = 'YT_DOWNLOADER_ENGINE_SESSION'


def command(*args):
    return [sys.executable, *([] if getattr(sys, 'frozen', False) else ['-m', 'yt_downloader']), *args]


class WheelFinder:
    def __init__(self, folder):
        self.paths = {name: str(folder / (name + '.whl')) for name in PACKAGES}

    def find_spec(self, fullname, path=None, target=None):
        name, _, _ = fullname.partition('.')
        if name not in self.paths:
            return None
        # Do not allow a missing submodule to be supplied by PyInstaller's bundled engine.
        root = self.paths[name]
        if '.' in fullname:
            root = os.path.join(root, *fullname.split('.')[:-1])
        spec = zipimporter(root).find_spec(fullname)
        if spec is None:
            raise ModuleNotFoundError(fullname, name=fullname)
        return spec


def load_pair(manager, key):
    check(not any(name in sys.modules for name in PACKAGES), 'probe')
    folder = manager.folder(key)
    pair = verified(folder, key)
    sys.meta_path.insert(0, WheelFinder(folder))
    from packaging.version import Version
    from yt_dlp import version
    import yt_dlp_ejs
    check(Version(version._pkg_version) == Version(pair['yt_dlp']['version']), 'probe')
    check(Version(yt_dlp_ejs.version) == Version(pair['yt_dlp_ejs']['version']), 'probe')
    return pair


def load_child():
    key = os.environ.get(SESSION, BUILTIN)
    if key != BUILTIN and not any(isinstance(x, WheelFinder) for x in sys.meta_path):
        load_pair(EngineManager(AppPaths.discover().data), key)


class EngineCompatibilityProbe:
    @staticmethod
    def run(key):
        load_pair(EngineManager(AppPaths.discover().data), key)
        os.environ[SESSION] = key
        from yt_dlp import YoutubeDL
        from yt_dlp.downloader.fragment import FragmentFD
        from yt_dlp.downloader import external
        from yt_dlp.postprocessor import ffmpeg
        from yt_dlp.utils import download_range_func
        from yt_dlp.networking.common import Request
        from yt_dlp_ejs.yt import solver
        from yt_downloader.services import download_service, media_resolver, subtitle_service
        check(all(callable(item) for item in (external.Popen, ffmpeg.Popen, FragmentFD.download_and_append_fragments,
              ffmpeg.FFmpegVideoRemuxerPP, download_range_func, Request)), 'probe')
        check(solver.core() and solver.lib(), 'probe')
        with YoutubeDL({'quiet': True, 'cachedir': False, 'cookiefile': None,
                        'proxy': '', 'noplaylist': True}) as ydl:
            check(ydl.get_info_extractor('Youtube') and
                  ydl.prepare_filename({'id': 'probe', 'title': 'test', 'ext': 'mp4'}), 'probe')


        import multiprocessing
        from yt_downloader.workers.metadata_process import engine_probe_entry
        import yt_dlp.version
        import yt_dlp_ejs
        ctx = multiprocessing.get_context('spawn')
        receive, send = ctx.Pipe(duplex=False)
        child = ctx.Process(target=engine_probe_entry, args=(send,))
        child.start()
        send.close()
        try:
            check(receive.poll(24) and receive.recv() == (yt_dlp.version._pkg_version, yt_dlp_ejs.version), 'probe')
        finally:
            receive.close()
            child.join(timeout=3)
            if child.is_alive():
                child.terminate()
                child.join()


class EngineBootstrap:
    def __init__(self):
        self.manager = EngineManager(AppPaths.discover().data)
        self.lock = None
        self.key = BUILTIN

    def start(self):
        os.environ.pop(SESSION, None)
        # Never change a trial marker from a second activation / unrelated updater.
        try:
            self.manager.root.mkdir(exist_ok=True, parents=True)
            self.lock = (self.manager.root / 'session.lock').open('a+b')
            if os.name == 'nt':
                import msvcrt
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.close()
            return
        try:
            self.key = self.manager.start()
        except OSError:
            self.close()
            return
        if self.key != BUILTIN:
            load_pair(self.manager, self.key)
            os.environ[SESSION] = self.key

    def close(self):
        if self.lock:
            self.lock.close()
            self.lock = None

    def restart(self, args=(), resume_url=""):
        self.close()
        env = os.environ.copy()
        env.pop(SESSION, None)
        if resume_url:
            env['YT_DOWNLOADER_ENGINE_RESUME_URL'] = resume_url
        env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        subprocess.Popen(command(*args), env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


runtime = None
