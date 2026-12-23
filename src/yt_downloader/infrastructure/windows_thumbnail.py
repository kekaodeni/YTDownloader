"""Windows Shell thumbnail verification and cache refresh helpers."""

from __future__ import annotations

from io import BytesIO
import ctypes
from ctypes import wintypes
import logging
import os
from pathlib import Path
import uuid

from PIL import Image, ImageChops, ImageStat
from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QImage


logger = logging.getLogger(__name__)
_ISHELL_ITEM_IMAGE_FACTORY = "bcc18b79-ba16-442f-80c4-8a59c30c463b"
_ISHELL_ITEM = "43826d1e-e718-42ee-bc55-a1e261c37bfe"
_LOCAL_THUMBNAIL_CACHE = "50ef4544-ac9f-4a8e-b21b-8a26180db13f"
_ITHUMBNAIL_CACHE = "f676c15d-596a-4ce2-8234-33996f445db1"
_WTS_FORCEEXTRACTION = 0x4
_SIIGBF_BIGGERSIZEOK = 0x00000001
_SIIGBF_THUMBNAILONLY = 0x00000008
_SHCNE_UPDATEITEM = 0x00002000
_SHCNF_PATHW = 0x0005
_RPC_E_CHANGED_MODE = -2147417850


class _GUID(ctypes.Structure):
    _fields_ = (
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    )

    @classmethod
    def parse(cls, value: str) -> "_GUID":
        return cls.from_buffer_copy(uuid.UUID(value).bytes_le)


class _SIZE(ctypes.Structure):
    _fields_ = (("cx", ctypes.c_long), ("cy", ctypes.c_long))


class _BitmapInfoHeader(ctypes.Structure):
    _fields_ = (
        ("size", wintypes.DWORD), ("width", wintypes.LONG), ("height", wintypes.LONG),
        ("planes", wintypes.WORD), ("bit_count", wintypes.WORD),
        ("compression", wintypes.DWORD), ("image_size", wintypes.DWORD),
        ("x_pixels_per_meter", wintypes.LONG), ("y_pixels_per_meter", wintypes.LONG),
        ("colors_used", wintypes.DWORD), ("colors_important", wintypes.DWORD),
    )


def _read_bitmap(bitmap: ctypes.c_void_p) -> QImage | None:
    """Copy the Shell bitmap into owned, top-down RGB pixels before releasing it."""
    gdi = ctypes.windll.gdi32
    gdi.CreateCompatibleDC.restype = wintypes.HDC
    dc = wintypes.HDC(gdi.CreateCompatibleDC(None))
    if not dc:
        return None
    try:
        info = _BitmapInfoHeader(size=ctypes.sizeof(_BitmapInfoHeader))
        if not gdi.GetDIBits(dc, bitmap, 0, 0, None, ctypes.byref(info), 0):
            return None
        width, height = info.width, abs(info.height)
        if width <= 0 or not height:
            return None
        # The same thumbnail can be top-down when fresh and bottom-up when
        # cached. Request a fixed scan order from GDI instead of guessing it.
        target = _BitmapInfoHeader(size=info.size, width=width, height=-height, planes=1, bit_count=32)
        image = QImage(width, height, QImage.Format.Format_RGB32)
        if image.isNull():
            return None
        pixels = ctypes.c_ubyte.from_buffer(image.bits())
        rows = gdi.GetDIBits(dc, bitmap, 0, height, ctypes.byref(pixels), ctypes.byref(target), 0)
        return image if rows == height else None
    finally:
        gdi.DeleteDC(dc)


def _method(obj, index, *argtypes):
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)(table[index])


def refresh_thumbnail(path: Path, size: int = 256) -> bool:
    """Ask Windows to regenerate this file's thumbnail, including a cached failure."""
    if os.name != "nt" or not path.is_file():
        return False
    ole = ctypes.windll.ole32
    hr = ole.CoInitializeEx(None, 2)
    if hr < 0 and hr != _RPC_E_CHANGED_MODE:
        return False
    hr_init_ok = hr in (0, 1)
    ptr = ctypes.c_void_p
    cache, item, bitmap = ptr(), ptr(), ptr()
    try:
        hr = ole.CoCreateInstance(ctypes.byref(_GUID.parse(_LOCAL_THUMBNAIL_CACHE)), None, 1,
                                  ctypes.byref(_GUID.parse(_ITHUMBNAIL_CACHE)), ctypes.byref(cache))
        if hr < 0 or not cache.value:
            return False
        hr = ctypes.windll.shell32.SHCreateItemFromParsingName(
            ctypes.c_wchar_p(str(path.absolute())), None, ctypes.byref(_GUID.parse(_ISHELL_ITEM)),
            ctypes.byref(item))
        if hr < 0 or not item.value:
            return False
        get_thumbnail = _method(cache, 3, ptr, ctypes.c_uint, ctypes.c_uint, ptr, ptr, ptr)
        hr = get_thumbnail(cache, item, size, _WTS_FORCEEXTRACTION, ctypes.byref(bitmap), None, None)
        if hr < 0:
            logger.info("Thumbnail refresh for %s failed (HRESULT 0x%08X)", path.suffix, hr & 0xFFFFFFFF)
        return hr >= 0 and bool(bitmap.value)
    finally:
        for obj in (bitmap, item, cache):
            if obj.value:
                _method(obj, 2)(obj)
        if hr_init_ok:
            ole.CoUninitialize()


def _shell_image(path: Path, size: int = 256) -> QImage | None:
    if os.name != "nt" or not path.is_file():
        return None
    path = path.absolute()
    ole32 = ctypes.windll.ole32
    shell32 = ctypes.windll.shell32
    gdi32 = ctypes.windll.gdi32
    initialized = int(ole32.CoInitializeEx(None, 0x2))
    should_uninitialize = initialized in {0, 1}
    if initialized < 0 and initialized != _RPC_E_CHANGED_MODE:
        logger.warning("CoInitializeEx failed with HRESULT 0x%08X", initialized & 0xFFFFFFFF)
        return None
    factory = ctypes.c_void_p()
    iid = _GUID.parse(_ISHELL_ITEM_IMAGE_FACTORY)
    shell32.SHCreateItemFromParsingName.argtypes = (
        ctypes.c_wchar_p,
        ctypes.c_void_p,
        ctypes.POINTER(_GUID),
        ctypes.POINTER(ctypes.c_void_p),
    )
    shell32.SHCreateItemFromParsingName.restype = ctypes.c_long
    try:
        result = int(shell32.SHCreateItemFromParsingName(str(path), None, ctypes.byref(iid), ctypes.byref(factory)))
        if result < 0 or not factory.value:
            logger.info("Shell thumbnail factory unavailable for %s (HRESULT 0x%08X)", path.suffix, result & 0xFFFFFFFF)
            return None
        vtable = ctypes.cast(factory, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        get_image_type = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            _SIZE,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_void_p),
        )
        release_type = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
        get_image = get_image_type(vtable[3])
        release = release_type(vtable[2])
        bitmap = ctypes.c_void_p()
        try:
            result = int(get_image(
                factory,
                _SIZE(size, size),
                _SIIGBF_THUMBNAILONLY | _SIIGBF_BIGGERSIZEOK,
                ctypes.byref(bitmap),
            ))
            if result < 0 or not bitmap.value:
                logger.info("Shell provider did not return a thumbnail (HRESULT 0x%08X)", result & 0xFFFFFFFF)
                return None
            try:
                return _read_bitmap(bitmap)
            finally:
                gdi32.DeleteObject(bitmap)
        finally:
            release(factory)
    finally:
        if should_uninitialize:
            ole32.CoUninitialize()


def _qimage_png(image: QImage) -> bytes:
    encoded = QByteArray()
    buffer = QBuffer(encoded)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        return b""
    return bytes(encoded)


def _content_crop(image: Image.Image) -> Image.Image:
    converted = image.convert("RGBA")
    alpha = converted.getchannel("A")
    bounds = alpha.getbbox()
    return converted.crop(bounds) if bounds else converted


def _difference_hash(image: Image.Image) -> int:
    small = _content_crop(image).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = list(small.get_flattened_data())
    value = 0
    for row in range(8):
        offset = row * 9
        for column in range(8):
            value = (value << 1) | int(pixels[offset + column] > pixels[offset + column + 1])
    return value


def images_visually_similar(first: Image.Image, second: Image.Image) -> bool:
    hash_distance = (_difference_hash(first) ^ _difference_hash(second)).bit_count()
    first_small = _content_crop(first).convert("RGB").resize((32, 32), Image.Resampling.LANCZOS)
    second_small = _content_crop(second).convert("RGB").resize((32, 32), Image.Resampling.LANCZOS)
    difference = ImageChops.difference(first_small, second_small)
    rms = sum(ImageStat.Stat(difference).rms) / (3 * 255)
    return rms <= 0.18 or (hash_distance <= 18 and rms <= 0.30)


def compare_shell_thumbnail(media_path: Path, reference_image: Path) -> tuple[bool | None, bytes]:
    """Compare and display the same Explorer bitmap without a second shell request."""
    shell = _shell_image(media_path)
    if shell is None:
        return None, b""
    encoded = _qimage_png(shell)
    if not encoded:
        return None, b""
    with Image.open(BytesIO(encoded)) as shell_image, Image.open(reference_image) as reference:
        return images_visually_similar(shell_image, reference), encoded


def shell_thumbnail_matches(media_path: Path, reference_image: Path) -> bool | None:
    return compare_shell_thumbnail(media_path, reference_image)[0]


def notify_shell_updated(path: Path) -> None:
    if os.name != "nt":
        return
    shell32 = ctypes.windll.shell32
    shell32.SHChangeNotify(
        _SHCNE_UPDATEITEM,
        _SHCNF_PATHW,
        ctypes.c_wchar_p(str(path.absolute())),
        None,
    )
