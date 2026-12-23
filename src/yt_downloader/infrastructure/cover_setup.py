"""Opt-in component download. Elevation is confined to installing a fixed, verified package."""
from __future__ import annotations

import ctypes
from ctypes import wintypes as w
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from .explorer_provider import ICAROS_THUMBNAIL, is_blocked
from .runtime import resource_path

VERSION = "3.3.6"
URL = f"https://github.com/Xanashi/Icaros/releases/download/v{VERSION}/Icaros_v{VERSION}.zip"
SHA256 = "18854b445420e7167b5f54696009c9ffbc0e7917da9d9a686eac71ea3c81d47a"
SIZE = 11554104


class SetupError(Exception):
    """Only the localizable reason is exposed to the user."""


def check_cancel(event):
    if event.is_set():
        raise SetupError("cancelled")


def download(client, path, event, progress):
    check_cancel(event)
    progress("download", 0)
    sha = hashlib.sha256()
    size = 0
    started = time.monotonic()
    try:
        stream = client.open_stream(URL, (10, 12))
        try:
            with path.open("xb") as out:
                for block in stream.iter_content(128 * 1024):
                    check_cancel(event)
                    if time.monotonic() - started > 180:
                        raise SetupError("network")
                    size += len(block)
                    if size > SIZE:
                        raise SetupError("integrity")
                    out.write(block)
                    sha.update(block)
                    progress("download", int(100 * size / SIZE))
        finally:
            stream.close()
    except SetupError:
        raise
    except Exception as exc:
        raise SetupError("network") from exc
    if size != SIZE or sha.hexdigest() != SHA256:
        raise SetupError("integrity")


class _ExecuteInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", w.DWORD), ("mask", w.ULONG), ("hwnd", w.HWND),
        ("verb", w.LPCWSTR), ("file", w.LPCWSTR), ("params", w.LPCWSTR),
        ("directory", w.LPCWSTR), ("show", ctypes.c_int), ("instance", w.HINSTANCE),
        ("idList", w.LPVOID), ("className", w.LPCWSTR), ("classKey", w.HKEY),
        ("hotKey", w.DWORD), ("icon", w.HANDLE), ("process", w.HANDLE),
    ]


def _elevate(helper: Path, archive: Path):
    # Only the installer asks for elevation. It accepts no destination/registry arguments.
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    info = _ExecuteInfo(cbSize=ctypes.sizeof(_ExecuteInfo), mask=0x40 | 0x100,
                        verb="runas", file=str(helper), directory=str(helper.parent),
                        params=subprocess.list2cmdline(["--install", str(archive)]), show=1)
    ole = ctypes.windll.ole32
    init = ole.CoInitializeEx(None, 2)
    try:
        if not shell.ShellExecuteExW(ctypes.byref(info)) or not info.process:
            raise SetupError("cancelled" if ctypes.get_last_error() == 1223 else "installFailed")
        handle = w.HANDLE(info.process)
        try:
            code = w.DWORD()
            if kernel.WaitForSingleObject(handle, -1) or not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                raise SetupError("installFailed")
            if code.value:
                raise SetupError({4: "integrity", 5: "blocked", 6: "conflict"}.get(code.value, "installFailed"))
        finally:
            kernel.CloseHandle(handle)
    finally:
        if init in (0, 1):
            ole.CoUninitialize()


def install(client, event, progress):
    if is_blocked(ICAROS_THUMBNAIL):
        raise SetupError("blocked")
    if not getattr(sys, "frozen", False):
        raise SetupError("packageRequired")
    import _cover_setup_identity

    helper = resource_path("tools", "cover", "CoverSetup.exe")
    if not helper.is_file() or hashlib.sha256(helper.read_bytes()).hexdigest() != _cover_setup_identity.SHA256:
        raise SetupError("integrity")
    with tempfile.TemporaryDirectory(prefix="YTDownloader-cover-") as temp:
        archive = Path(temp) / "Icaros.zip"
        download(client, archive, event, progress)
        check_cancel(event)
        if is_blocked(ICAROS_THUMBNAIL):
            raise SetupError("blocked")
        progress("authorization", 0)
        check_cancel(event)
        _elevate(helper, archive)
