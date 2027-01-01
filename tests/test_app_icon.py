"""Keep the approved Windows and browser artwork in sync without external access."""
from pathlib import Path
from shutil import copyfile

from PIL import Image

from scripts.generate_assets import EXTENSION_SIZES, WINDOWS_SIZES, package_icons

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BROWSER = ROOT / "browser-extension" / "shared" / "icons"


def _pixels(path, size):
    with Image.open(path) as im:
        if im.format == "ICO":
            im.size = size, size
        assert im.size == (size, size)
        assert im.mode == "RGBA"
        assert im.getpixel((0, 0))[-1] < 10
        assert im.getpixel((size // 2, size // 2))[-1] > 230
        return im.tobytes()


def test_windows_icon_has_native_dpi_frames_shared_with_companion():
    icon = ASSETS / "app.ico"
    with Image.open(icon) as im:
        assert im.info["sizes"] == {(n, n) for n in WINDOWS_SIZES}
        assert {16, 20, 24, 30, 32, 36, 40, 48, 64, 96, 128, 256} <= set(WINDOWS_SIZES)
    for n in WINDOWS_SIZES:
        pixels = _pixels(icon, n)
        if n in EXTENSION_SIZES:
            assert pixels == _pixels(BROWSER / f"icon{n}.png", n)


def test_icon_packaging_reproduces_approved_pixels(tmp_path):
    master = "app-icon-master.png"
    copyfile(ASSETS / master, tmp_path / master)
    package_icons(tmp_path, tmp_path / "icons")
    assert _pixels(tmp_path / "app-icon.png", 1024) == _pixels(ASSETS / "app-icon.png", 1024)
    for n in WINDOWS_SIZES:
        assert _pixels(tmp_path / "app.ico", n) == _pixels(ASSETS / "app.ico", n)
