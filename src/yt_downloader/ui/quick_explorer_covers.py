"""Shared, single-flight Explorer cover setup for Settings and the cover editor."""
from __future__ import annotations

import logging
from pathlib import Path
import threading

from PySide6.QtCore import QThreadPool, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices

from yt_downloader.infrastructure.cover_setup import SetupError, VERSION
from yt_downloader.infrastructure.runtime import resource_path
from yt_downloader.services.explorer_covers import ExplorerCovers
from yt_downloader.ui.quick_dialogs import DialogSession
from yt_downloader.ui.quick_state import ViewState
from yt_downloader.workers.function_worker import FunctionWorker

logger = logging.getLogger(__name__)


class SupportSession(DialogSession):
    def __init__(self, owner):
        self.owner = owner
        super().__init__(owner.dialogs, kind="coverSupport", modal=True, title="")

    @Slot()
    def reject(self):
        if self.owner.state["busy"]:
            self.owner.cancel()
        else:
            self.close()


class CoverSupportPresenter(ViewState):
    progressed = Signal(str, int)

    def __init__(self, parent):
        super().__init__(parent, status="unchecked", version="", packageVersion=VERSION, canRestore=False, busy=False,
                         action="", outcome="", step="", percent=0, cancellable=False)
        self.dialogs = parent.dialogs
        self.service = ExplorerCovers()
        self._session = self._editor = self._worker = None
        self._cancel = threading.Event()
        self._dismissed = False
        self.preference = None
        self.progressed.connect(self._progress)

    def configure(self, data: Path, client):
        self.service.client = client
        self.preference = data / "cover-support-dismissed"

    @Slot()
    def refresh(self):
        if self._state["busy"]:
            return
        status = self.service.registry.inspect()
        self.update(status=status.state, version=status.version, canRestore=status.restore, outcome="")

    def offer(self, editor, automatic=False):
        if automatic and (self._dismissed or not self.preference or self.preference.exists()):
            return
        self._open("setup", editor)

    @Slot(str)
    def open(self, action):
        if action in {"setup", "restore"}:
            self._open(action, None)

    def _open(self, action, editor):
        if self._state["busy"] or self._session:
            return
        self.refresh()
        status = self._state["status"]
        if action == "restore":
            if not self._state["canRestore"]:
                return
        elif status in {"blocked", "unsupported", "conflict"}:
            if not editor:
                self.update(outcome=status)
                return
            action = ""
        else:
            action = "install" if status == "missing" else "repair"
        self._editor = editor
        self.update(action=action, step="", percent=0, outcome="" if action else status)
        self._session = SupportSession(self)
        self._session.closed.connect(self._dismiss)
        self._session.show()

    def _dismiss(self):
        if self._editor is not None or self._state["outcome"] == "restored":
            self._dismissed = True
            if self.preference:
                try:
                    self.preference.touch()
                except OSError:
                    logger.warning("Could not remember the cover support prompt preference")
        self._session = self._editor = None
        self.update(action="")

    @Slot()
    def license(self):
        directory = resource_path("third_party_licenses")
        if not directory.is_dir():
            directory = resource_path("licenses")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory / "Icaros-3.3.6.txt")))

    @Slot()
    def check(self):
        if not self._session:
            self._start("check")

    @Slot()
    def accept(self):
        if self._session and self._session.state["open"] and not self._state["outcome"]:
            self._start(self._state["action"])

    def _start(self, action):
        if self._worker or self._state["busy"]:
            return
        event = self._cancel = threading.Event()
        target = self._editor.cover_target if self._editor else None
        self.update(busy=True, step="checking", outcome="", cancellable=True)
        service = self.service

        def run():
            try:
                return service.run(action, target, event, self.progressed.emit)
            except SetupError as exc:
                return str(exc)

        worker = self._worker = FunctionWorker(run)
        worker.signals.result.connect(self._completed)
        worker.signals.error.connect(self._error)
        worker.signals.finished.connect(self._finished)
        QThreadPool.globalInstance().start(worker)

    @Slot(str, int)
    def _progress(self, step, percent):
        if self._worker:
            cancellable = not self._cancel.is_set() and (step == "download" or (step == "checking" and not self._session))
            self.update(step=step, percent=percent, cancellable=cancellable)
            if self._session:
                self._session.update(closeEnabled=cancellable)

    @Slot()
    def cancel(self):
        if self._state["cancellable"]:
            self._cancel.set()
            self.update(cancellable=False)
            if self._session:
                self._session.update(closeEnabled=False)

    @Slot(object)
    def _completed(self, outcome):
        status = self.service.registry.inspect()
        if status.state == "blocked" and outcome not in {"restored", "cancelled"}:
            outcome = "blocked"
        if self._editor and self._editor.state["open"] and outcome == "verified":
            self._editor.update(message="封面已写入视频，Windows Explorer 已识别该封面。",
                                explorerPreview="", icaros="", explorerNeedsSupport=False)
        self.update(status=status.state, version=status.version, canRestore=status.restore,
                    outcome=outcome)

    @Slot(object)
    def _error(self, error):
        logger.warning("Cover support operation failed: %s", error.code)
        self._completed("installFailed" if self._session else "checkFailed")

    @Slot()
    def _finished(self):
        self._worker = None
        self.update(busy=False, step="", cancellable=False)
        if self._session:
            self._session.update(closeEnabled=True)
