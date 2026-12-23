# -*- mode: python ; coding: utf-8 -*-
import os
import re
import sys
import hashlib
import subprocess
from pathlib import Path
from PySide6.QtCore import QLibraryInfo
from PyInstaller.utils.hooks import collect_all, copy_metadata

root = Path(SPEC).resolve().parent
setup = Path(workpath) / "CoverSetup.exe"
compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
subprocess.run([str(compiler), "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                "/reference:System.IO.Compression.dll", "/out:" + str(setup),
                str(root / "scripts/CoverSetup.cs")], check=True)
# The helper digest travels inside the frozen Python archive, not beside the EXE.
(setup.parent / "_cover_setup_identity.py").write_text(
    "SHA256 = " + repr(hashlib.sha256(setup.read_bytes()).hexdigest()), encoding="ascii")
yt_datas, yt_bins, yt_hidden = collect_all("yt_dlp")
ejs_datas, ejs_bins, ejs_hidden = collect_all("yt_dlp_ejs")
curl_datas, curl_bins, curl_hidden = collect_all("curl_cffi")
for dependency in ('brotli', 'certifi', 'mutagen', 'pycryptodomex', 'requests', 'urllib3', 'websockets', 'curl-cffi', 'yt-dlp', 'yt-dlp-ejs'):
    yt_datas += copy_metadata(dependency)
qt_translations = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))

required = {
    "ffmpeg": root / "vendor" / "tools" / "ffmpeg" / "ffmpeg.exe",
    "ffprobe": root / "vendor" / "tools" / "ffmpeg" / "ffprobe.exe",
    "deno": root / "vendor" / "tools" / "deno" / "deno.exe",
}
missing = [name for name, path in required.items() if not path.is_file()]
if missing:
    raise SystemExit("Missing locked tools: " + ", ".join(missing) + ". Run scripts/prepare_tools.ps1 first.")

datas = yt_datas + ejs_datas + curl_datas + [
    (str(setup), "tools/cover"),
    (str(root / "assets"), "assets"),
    (str(root / "browser-extension" / "shared"), "browser-extension/shared"),
    (str(root / "browser-extension" / "manifests"), "browser-extension/manifests"),
    (str(root / "browser-extension" / "templates"), "browser-extension/templates"),
    (str(root / "browser-extension" / "identity.json"), "browser-extension"),
    (str(root / "browser-extension" / "README.md"), "browser-extension"),
    (str(root / "src" / "yt_downloader" / "ui" / "qml"), "yt_downloader/ui/qml"),
    (str(root / "src" / "yt_downloader" / "ui" / "translations.json"), "yt_downloader/ui"),
    (str(root / "licenses"), "third_party_licenses"),
    (str(root / "README.md"), "."),
    (str(root / "tools.lock.json"), "."),
    (str(qt_translations / "qtbase_zh_CN.qm"), "PySide6/translations"),
]
binaries = yt_bins + ejs_bins + curl_bins + [
    (str(required["ffmpeg"]), "tools/ffmpeg"),
    (str(required["ffprobe"]), "tools/ffmpeg"),
    (str(required["deno"]), "tools/deno"),
]
hiddenimports = yt_hidden + ejs_hidden + curl_hidden + [
    "socks",
    "PySide6.QtQml",
    "PySide6.QtNetwork",
    "PySide6.QtQuick",
    "PySide6.QtQuickControls2",
    "yt_downloader.workers.metadata_process",
]

a = Analysis(
    [str(root / "src" / "yt_downloader" / "__main__.py")],
    pathex=[str(root / "src"), str(setup.parent)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
# The desktop host may prepend unrelated document/PDF runtimes to PATH. Never
# let their native DLLs leak into this standalone application. A host can
# provide a private regex through YT_DOWNLOADER_HOST_RUNTIME_MARKER.
_host_runtime_marker = os.environ.get(
    "YT_DOWNLOADER_HOST_RUNTIME_MARKER",
    r"[\\/]\.cache[\\/](?:host-runtimes|codex-runtimes)[\\/]",
).lower()
a.binaries = type(a.binaries)(
    entry for entry in a.binaries
    if not any(
        re.search(_host_runtime_marker, str(value).lower())
        for value in entry[:2]
    )
)
# QtQuick's PyInstaller hook also collects the web-renderer QML plugins.
# Browser integrations use Native Messaging, no embedded web renderer.
def keep_qt_resource(entry):
    target = entry[0].replace(chr(92), '/').lower()
    return not target.startswith((
        'pyside6/qml/qtwebengine/', 'pyside6/qml/qtwebview/',
        'pyside6/qt6webengine', 'pyside6/qt6webview',
        'pyside6/plugins/webview/', 'pyside6/qtwebengine',
    ))

a.datas = type(a.datas)(entry for entry in a.datas if keep_qt_resource(entry))
a.binaries = type(a.binaries)(entry for entry in a.binaries if keep_qt_resource(entry))
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="YTDownloader",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(root / "assets" / "app.ico"),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="YTDownloader",
)

# Unpacked extensions belong beside the portable executable, not in AppData.
# Both the spec and the build script use the same manifest/resource composer.
sys.path.insert(0, str(root / 'src'))
from yt_downloader.browser_companion.distribution import bundle_portable_extensions
bundle_portable_extensions(root / 'browser-extension', Path(DISTPATH) / 'YTDownloader')
