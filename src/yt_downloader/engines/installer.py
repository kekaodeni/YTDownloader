"""Worker-only download and offline validation. The UI thread owns state commits."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from .bootstrap import command
from .store import BUILTIN, PACKAGES, check, safe_folder, verified, write_pair


def probe(folder, key, cancel):
    # The probe uses a private application profile and no media URL or stored credentials.
    with tempfile.TemporaryDirectory(dir=folder.parent) as private:
        dest = Path(private) / 'engines' / 'versions' / key
        dest.mkdir(parents=True)
        for name in ('pair.json', *(n + '.whl' for n in PACKAGES)):
            shutil.copyfile(folder / name, dest / name)
        env = dict(os.environ, YT_DOWNLOADER_DATA_DIR=private, YT_DOWNLOADER_VIDEOS_DIR=private,
                   YTDLP_NO_PLUGINS='1', PYTHONDONTWRITEBYTECODE='1')
        proc = subprocess.Popen(command('--engine-probe', key), env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            deadline = time.monotonic() + 45
            while proc.poll() is None:
                check(not cancel.wait(.08), 'cancelled')
                check(time.monotonic() < deadline, 'probe')
            check(proc.returncode == 0, 'probe')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def install(manager, catalog, release, cached, cancel, progress):
    if cached == BUILTIN:
        return cached
    if cached:
        progress('verify', 0)
        verified(manager.folder(cached), cached)
        progress('probe_busy', 0)
        probe(manager.folder(cached), cached, cancel)
        return cached
    solver = catalog.resolve(release)
    total = release.size + solver.size
    staging = manager.root / 'staging'
    staging.mkdir(parents=True, exist_ok=True)
    check(safe_folder(manager.root) and safe_folder(staging))
    check(shutil.disk_usage(staging).free >= 3 * total + 1024**2, 'disk')
    with tempfile.TemporaryDirectory(dir=staging) as temp:
        folder = Path(temp)
        payload = []
        received = 0
        for item in (release, solver):
            payload.append(catalog.read(item.url, item.size,
                lambda count: progress('downloading', int((received + count) * 100 / total))))
            received += item.size
        progress('verify', 100)
        key = write_pair(folder, (release, solver), payload)
        check(not cancel.is_set(), 'cancelled')
        progress('probe_busy', 100)
        probe(folder, key, cancel)
        check(not cancel.is_set(), 'cancelled')
        manager.versions.mkdir(exist_ok=True)
        dest = manager.folder(key)
        if dest.exists():
            verified(dest, key)
        else:
            folder.replace(dest)
        return key
