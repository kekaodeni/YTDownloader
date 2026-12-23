import multiprocessing
import os
import sys
from pathlib import Path


_frozen_dll_handles = []


def _configure_frozen_dll_search_path() -> None:
    """Register PyInstaller's native dependency directories before Qt loads."""
    if not getattr(sys, "frozen", False):
        return
    root = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    for directory in (root, root / "PySide6", root / "shiboken6"):
        if not directory.is_dir():
            continue
        try:
            _frozen_dll_handles.append(os.add_dll_directory(str(directory)))
        except (AttributeError, OSError):
            pass


def main():
    _configure_frozen_dll_search_path()
    args = sys.argv[1:]
    if "--multiprocessing-fork" in args:
        from yt_downloader.engines.bootstrap import load_child
        load_child()
    multiprocessing.freeze_support()
    if "--self-test" in args:
        from yt_downloader.cli_self_test import main as run
    elif "--notification-self-test" in args:
        from yt_downloader.cli_notification_self_test import main as run
    elif "--metadata-helper-self-test-child" in args:
        from yt_downloader.cli_metadata_self_test import run_helper_child as run
    elif "--metadata-process-self-test" in args:
        from yt_downloader.cli_metadata_self_test import main as run
    elif "--engine-probe" in args:
        from yt_downloader.engines.bootstrap import EngineCompatibilityProbe
        try:
            EngineCompatibilityProbe.run(args[args.index("--engine-probe") + 1])
            return 0
        except Exception:
            if not getattr(sys, "frozen", False):
                import traceback
                traceback.print_exc()
            return 1
    else:
        from yt_downloader.engines import bootstrap
        runtime = bootstrap.runtime = bootstrap.EngineBootstrap()
        try:
            if "--update-health-check" not in args:
                runtime.start()
            from yt_downloader.app import main as run
        except Exception:
            if runtime.key == bootstrap.BUILTIN:
                raise
            runtime.manager.recover()
            runtime.restart(args)
            return 0
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
