"""Current-user MKV thumbnail selection. Never writes file-open commands or machine policy."""
from __future__ import annotations

from dataclasses import dataclass
import ctypes
import json
import os
from pathlib import Path
import tempfile

from .cover_setup import SetupError
from .explorer_provider import ICAROS_THUMBNAIL as PROVIDER, THUMBNAIL, icaros_status, IcarosStatus, is_blocked

LEGACY = "{BB2E617C-0920-11d1-9A0B-00C04FC2D6C1}"
KEYS = ((rf"Software\Classes\.mkv\ShellEx\{THUMBNAIL}", ""),
        (rf"Software\Classes\.mkv\ShellEx\{LEGACY}", ""),
        (r"Software\Icaros", "UseCoverArt"))
TARGET = ([PROVIDER, 1], [PROVIDER, 1], [1, 4])
SERVER = rf"CLSID\{PROVIDER}\InprocServer32"


@dataclass(frozen=True)
class Support:
    state: str
    version: str = ""
    restore: bool = False


def _read(root, path, name=""):
    import winreg
    try:
        with winreg.OpenKey(getattr(winreg, root), path) as key:
            return list(winreg.QueryValueEx(key, name))
    except FileNotFoundError:
        return None


def _write(index, entry):
    import winreg
    path, name = KEYS[index]
    if entry is None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    else:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, entry[1], entry[0])


def _version(path):
    api = ctypes.windll.version
    n = api.GetFileVersionInfoSizeW(str(path), None)
    if not n:
        return ""
    data = ctypes.create_string_buffer(n)
    ptr = ctypes.POINTER(ctypes.c_uint32)()
    length = ctypes.c_uint()
    if (api.GetFileVersionInfoW(str(path), 0, n, data)
            and api.VerQueryValueW(data, "\\", ctypes.byref(ptr), ctypes.byref(length))
            and length.value >= 16 and ptr[0] == 0xFEEF04BD):
        return f"{ptr[2] >> 16}.{ptr[2] & 65535}.{ptr[3] >> 16}"
    return ""


def _current():
    return tuple(_read("HKEY_CURRENT_USER", *pair) for pair in KEYS)


def _validate(values):
    if not isinstance(values, (tuple, list)) or len(values) != len(KEYS):
        raise SetupError("conflict")
    for i, item in enumerate(values):
        if item is None:
            continue
        if not isinstance(item, list) or len(item) != 2:
            raise SetupError("conflict")
        if i == 2:
            if item not in ([0, 4], [1, 4]):
                raise SetupError("conflict")
        elif item[1] != 1 or not isinstance(item[0], str) or len(item[0]) > 260:
            raise SetupError("conflict")
    return tuple(values)


def _notify():
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def _replace(before, after):
    changed = []
    try:
        for index, (old, new) in enumerate(zip(before, after)):
            if old != new:
                if _read("HKEY_CURRENT_USER", *KEYS[index]) != old:
                    raise SetupError("conflict")
                _write(index, new)
                changed.append(index)
    except Exception:
        for index in reversed(changed):
            if _read("HKEY_CURRENT_USER", *KEYS[index]) == after[index]:
                _write(index, before[index])
        raise
    finally:
        if changed:
            _notify()


class CoverRegistry:
    def __init__(self, directory=None):
        # One backup per Windows account, independent of the portable app version.
        self.directory = directory or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "YTDownloader" / "shell"
        self.backup = self.directory / "mkv-cover-v1.json"

    def _previous(self, current):
        if self.backup.exists():
            data = json.loads(self.backup.read_text(encoding="utf-8"))
            return _validate(data["before"])
        # Recognize only the exact original setup created by our old desktop utility.
        legacy = self.directory / "icaros-desktop-registration.json"
        if current == TARGET and legacy.is_file():
            rows = json.loads(legacy.read_text(encoding="utf-8")).get("values", [])
            if rows == [dict(key=k, name=n, installed=t[0], before=None) for (k, n), t in zip(KEYS, TARGET)]:
                return (None,) * len(KEYS)
        return None

    def inspect(self):
        if os.name != "nt":
            return Support("unsupported")
        try:
            current = _current()
            saved = self._previous(current)
            restore = saved is not None and any(x == t and x != old for x, t, old in zip(current, TARGET, saved))
            if is_blocked(PROVIDER) or icaros_status(".mkv") == IcarosStatus.BLOCKED:
                return Support("blocked", restore=restore)
            server = _read("HKEY_CLASSES_ROOT", SERVER)
            machine = _read("HKEY_LOCAL_MACHINE", "Software\\Classes\\" + SERVER)
            if server is None and machine is None:
                return Support("missing", restore=restore)
            if not server or server != machine or not isinstance(server[0], str):
                return Support("conflict", restore=restore)
            dll = Path(os.path.expandvars(server[0]))
            if (not dll.is_absolute() or str(dll).startswith("\\\\")
                    or dll.name.lower() != "icarosthumbnailprovider.dll" or not dll.is_file()):
                return Support("conflict", restore=restore)
            selected = _read("HKEY_CLASSES_ROOT", rf".mkv\ShellEx\{THUMBNAIL}")
            active = selected and str(selected[0]).lower() == PROVIDER and current[2] == TARGET[2]
            return Support("active" if active else "inactive", _version(dll), restore)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, SetupError):
            return Support("conflict")

    def enable(self, verify):
        state = self.inspect().state
        if state not in {"active", "inactive"}:
            raise SetupError("blocked" if state == "blocked" else "conflict")
        current = _validate(_current())
        saved = self._previous(current)
        if saved is not None and any(x != old and x != t for x, old, t in zip(current, saved, TARGET)):
            raise SetupError("conflict")
        created = saved is None and current != TARGET
        if created:
            self.directory.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile("w", dir=self.directory, encoding="utf8", delete=False) as f:
                json.dump({"before": current}, f)
                f.flush()
                os.fsync(f.fileno())
            tmp = Path(f.name)
            try:
                tmp.rename(self.backup)  # Windows refuses an existing file.
            finally:
                tmp.unlink(missing_ok=True)
        applied = False
        try:
            _replace(current, TARGET)
            applied = True
            if self.inspect().state != "active" or not verify():
                raise SetupError("mismatch")
        except Exception:
            live = _current()
            if applied:
                _replace(live, tuple(old if x == t else x for x, t, old in zip(live, TARGET, current)))
            if created and _current() == current:
                self.backup.unlink(missing_ok=True)
            raise

    def restore(self):
        current = _current()
        before = self._previous(current)
        if before is None:
            raise SetupError("conflict")
        desired = tuple(old if x == t else x for x, t, old in zip(current, TARGET, before))
        _replace(current, desired)
        if _current() != desired:
            raise SetupError("conflict")
        self.backup.unlink(missing_ok=True)
