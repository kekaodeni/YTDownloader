"""Build the deterministic Qt icon bundle from the editable SVG files.

Run with the project's Python after adding or editing an icon. The application
never starts the resource compiler. The executable still has a file fallback.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import PySide6


def compile_icons(assets: Path) -> bytes:
    icons = sorted((assets / 'icons').glob('*.svg'))
    if not icons:
        raise FileNotFoundError('No SVG icons in the asset directory')
    rcc = Path(PySide6.__file__).parent / ('rcc.exe' if os.name == 'nt' else 'Qt/libexec/rcc')
    doc = ET.Element('RCC')
    group = ET.SubElement(doc, 'qresource', prefix='/yt-downloader/icons')
    for path in icons:
        ET.SubElement(group, 'file', alias=path.name).text = path.resolve().as_posix()
    with tempfile.TemporaryDirectory(prefix='yt-icons-') as scratch:
        source = Path(scratch) / 'icons.qrc'
        target = source.with_suffix('.rcc')
        ET.ElementTree(doc).write(source, encoding='utf-8', xml_declaration=True)
        # Format 1 omits machine-specific modification times. These small
        # vector paths are read directly by Qt and do not need decompression.
        result = subprocess.run(
            [str(rcc), '--binary', '--format-version', '1', '--no-compress',
             str(source), '-o', str(target)],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=45,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        if result.returncode or not target.is_file():
            raise RuntimeError(result.stderr.decode('utf-8', 'replace') or 'Qt icon compilation failed')
        return target.read_bytes()


if __name__ == '__main__':
    assets = Path(__file__).resolve().parents[1] / 'assets'
    bundle = compile_icons(assets)
    destination = assets / 'ui-icons.rcc'
    if not destination.exists() or destination.read_bytes() != bundle:
        destination.write_bytes(bundle)
    print(destination.name, len(bundle), 'bytes')
