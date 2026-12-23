"""One opt-in workflow shared by cover editing and Settings."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image

from yt_downloader.infrastructure import cover_setup, windows_thumbnail
from yt_downloader.infrastructure.cover_registry import CoverRegistry
from yt_downloader.infrastructure.cover_setup import SetupError, check_cancel
from yt_downloader.infrastructure.runtime import find_tool
from yt_downloader.services.network_policy import NetworkPolicy
from yt_downloader.updates.http import SecureUpdateHttpClient


@dataclass(frozen=True)
class CoverTarget:
    media: Path
    preview: bytes
    modified: int


def verify_thumbnail(target: CoverTarget | None, event, *, refresh=False):
    """Check a real result or a disposable blue clip with deliberately different artwork."""
    check_cancel(event)
    with tempfile.TemporaryDirectory(prefix="YTDownloader-check-") as folder:
        reference = Path(folder) / "cover.jpg"
        if target:
            media = target.media
            if not target.preview or not media.is_file() or media.stat().st_mtime_ns != target.modified:
                raise SetupError("changed")
            reference.write_bytes(target.preview)
            if refresh:
                for size in (48, 96, 256, 512):
                    windows_thumbnail.refresh_thumbnail(media, size)
                windows_thumbnail.notify_shell_updated(media)
        else:
            media = Path(folder) / "sample.mkv"
            image = Image.new("RGB", (320, 180), "#dd4622")
            image.paste("#ffd571", (0, 0, 320, 58))
            image.save(reference)
            exe = find_tool("ffmpeg")
            if not exe:
                raise SetupError("checkFailed")
            subprocess.run([str(exe), "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                            "color=blue:s=320x180:d=1:r=5", "-c:v", "libx264", "-attach", str(reference),
                            "-metadata:s:t:0", "mimetype=image/jpeg", "-metadata:s:t:0", "filename=cover.jpg",
                            str(media)], capture_output=True, timeout=15, check=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for delay in (0, .35, .65):
            if delay:
                event.wait(delay)
            check_cancel(event)
            match, _ = windows_thumbnail.compare_shell_thumbnail(media, reference)
            if match is True:
                return True
        return False


class ExplorerCovers:
    def __init__(self, registry=None, client=None):
        self.registry = registry or CoverRegistry()
        self.client = client or SecureUpdateHttpClient(NetworkPolicy())

    def run(self, action, target, event, progress):
        check_cancel(event)
        status = self.registry.inspect()
        if action == "restore":
            if not status.restore:
                raise SetupError("conflict")
            progress("restoring", 0)
            self.registry.restore()
            return "restored"
        if status.state in ("blocked", "unsupported"):
            raise SetupError(status.state)
        if action == "check":
            progress("checking", 0)
            return "verified" if verify_thumbnail(target, event) else "mismatch"
        if action not in {"install", "repair"} or status.state == "conflict":
            raise SetupError("conflict")
        if status.state == "missing":
            # Approval to reselect an existing component never allows a download.
            if action != "install":
                raise SetupError("conflict")
            cover_setup.install(self.client, event, progress)
        check_cancel(event)
        progress("applying", 0)

        def verify():
            progress("checking", 0)
            try:
                return verify_thumbnail(target, event, refresh=True)
            except (OSError, subprocess.SubprocessError) as exc:
                raise SetupError("checkFailed") from exc

        self.registry.enable(verify)
        return "verified"
