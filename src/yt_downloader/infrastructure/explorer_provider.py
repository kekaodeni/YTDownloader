"""Read-only checks for the Windows thumbnail and property handler chain."""
from enum import StrEnum
import os
import re

ICAROS_THUMBNAIL = "{c5aec3ec-e812-4677-a9a7-4fee1f9aa000}"
ICAROS_PROPERTY = "{0c08e3bb-d10b-4cc9-b1b3-701f5be9d6ec}"
THUMBNAIL = "{e357fccd-a995-4576-b01f-234630154e96}"
_PROPERTY_THUMBNAIL = "{9dbd2c50-62ad-11d0-b806-00c04fd706ec}"
_BLOCKED = r"Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked"
_HANDLERS = r"Software\Microsoft\Windows\CurrentVersion\PropertySystem\PropertyHandlers"


class IcarosStatus(StrEnum):
    NONE = ""
    BLOCKED = "blocked"
    FALLBACK = "fallback"


def _read(root, key, name=""):
    import winreg

    try:
        with winreg.OpenKey(getattr(winreg, root), key) as handle:
            value, _ = winreg.QueryValueEx(handle, name)
            return str(value).strip().lower()
    except OSError:
        return None


def is_blocked(clsid):
    # The existence of the value matters even when its description is empty.
    return os.name == "nt" and any(
        _read(root, _BLOCKED, clsid) is not None
        for root in ("HKEY_LOCAL_MACHINE", "HKEY_CURRENT_USER")
    )


def icaros_status(extension: str) -> IcarosStatus:
    if os.name != "nt" or not re.fullmatch(r"\.[a-z0-9]+", extension.lower()):
        return IcarosStatus.NONE
    extension = extension.lower()
    thumbnail = _read("HKEY_CLASSES_ROOT", rf"{extension}\ShellEx\{THUMBNAIL}")
    if thumbnail == ICAROS_THUMBNAIL and is_blocked(ICAROS_THUMBNAIL):
        return IcarosStatus.BLOCKED
    if thumbnail == _PROPERTY_THUMBNAIL:
        # Windows' own thumbnail handler delegates to a separate property reader.
        reader = _read("HKEY_LOCAL_MACHINE", rf"{_HANDLERS}\{extension}")
        if reader == ICAROS_PROPERTY and is_blocked(ICAROS_PROPERTY):
            return IcarosStatus.BLOCKED
        if (extension == ".mkv" and is_blocked(ICAROS_THUMBNAIL)
                and _read("HKEY_CLASSES_ROOT", rf"CLSID\{ICAROS_THUMBNAIL}\InprocServer32")):
            return IcarosStatus.FALLBACK
    return IcarosStatus.NONE
