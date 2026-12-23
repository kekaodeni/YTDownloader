import ctypes
import os
import struct

from PIL import Image
import pytest

from yt_downloader.infrastructure.windows_thumbnail import images_visually_similar


def test_visual_thumbnail_comparison_tolerates_small_overlay_but_rejects_different_frame() -> None:
    reference = Image.new("RGB", (320, 180), "#1267B0")
    overlay = reference.copy()
    for x in range(280, 310):
        for y in range(140, 170):
            overlay.putpixel((x, y), (255, 255, 255))
    different = Image.new("RGB", (320, 180), "#D13438")

    assert images_visually_similar(reference, overlay)
    assert not images_visually_similar(reference, different)


@pytest.mark.skipif(os.name != "nt", reason="Windows GDI bitmap")
@pytest.mark.parametrize("top_down", [False, True])
def test_shell_bitmap_keeps_row_order_after_handle_is_released(top_down: bool) -> None:
    from yt_downloader.infrastructure.windows_thumbnail import _read_bitmap

    gdi = ctypes.WinDLL("gdi32")
    gdi.CreateDIBSection.restype = ctypes.c_void_p
    # A 54 x 96 portrait thumbnail, just like the small Explorer cache entry.
    width, height = 54, 96
    header = struct.pack("<IiiHHIIiiII", 40, width, -height if top_down else height,
                         1, 32, 0, 0, 0, 0, 0, 0)
    pixels = ctypes.c_void_p()
    bitmap = ctypes.c_void_p(gdi.CreateDIBSection(None, header, 0, ctypes.byref(pixels), None, 0))
    assert bitmap.value
    try:
        red = b"\x00\x00\xff\x00" * (width * height // 2)
        blue = b"\xff\x00\x00\x00" * (width * height // 2)
        data = red + blue if top_down else blue + red
        ctypes.memmove(pixels, data, len(data))
        image = _read_bitmap(bitmap)
    finally:
        gdi.DeleteObject(bitmap)

    assert image is not None
    assert (image.width(), image.height()) == (width, height)
    assert image.pixelColor(0, 0).getRgb() == (255, 0, 0, 255)
    assert image.pixelColor(width - 1, height - 1).getRgb() == (0, 0, 255, 255)
