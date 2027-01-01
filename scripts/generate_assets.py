"""Package the approved icon artwork for Windows, Qt and the browser companion.

Regenerating icons never changes extension manifests, IDs or permissions.
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Include fractional Windows scaling, e.g. 16 → 20 / 24 and 24 → 30 / 36.
WINDOWS_SIZES = (16, 20, 24, 28, 30, 32, 36, 40, 44, 48, 56, 60, 64, 72, 80, 96, 128, 256)
EXTENSION_SIZES = (16, 32, 48, 128)


def write_extension_icons(ico: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for size in EXTENSION_SIZES:
        # Read the exact ICO frame. Resizing the default 256px frame softens
        # the smallest icon twice, especially on the narrow browser toolbar.
        with Image.open(ico) as icon:
            icon.size = (size, size)
            icon.save(destination / f"icon{size}.png", format="PNG")


def package_icons(assets: Path, extension_icons: Path) -> None:
    master = assets / "app-icon-master.png"
    if not master.is_file():
        raise FileNotFoundError("Missing approved app-icon-master.png")
    with Image.open(master) as source:
        if source.width != source.height or source.width < 1024 or "A" not in source.getbands():
            raise ValueError("Use a square transparent master of at least 1024 pixels")
        image = source.convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)
    image.save(assets / "app-icon.png")
    ico = assets / "app.ico"
    image.save(ico, sizes=[(n, n) for n in WINDOWS_SIZES])
    write_extension_icons(ico, extension_icons)


if __name__ == "__main__":
    package_icons(ROOT / "assets", ROOT / "browser-extension" / "shared" / "icons")
    print(ROOT / "assets" / "app.ico")
