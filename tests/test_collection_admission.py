"""Atomic collection admission, queued GUI delivery and progress ordering."""
from dataclasses import replace
import sqlite3
import threading
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QTimer

from scripts.verify_quick_ui import sample_video
from yt_downloader.app import AppController
from yt_downloader.core.models import (
    AppSettings, DownloadProgress, PlaylistEntry, PlaylistMetadata, TaskStatus,
)
from yt_downloader.services.history_service import HistoryRepository
from yt_downloader.ui.progress_dispatch import ProgressEventCoalescer
from yt_downloader.ui.quick_download import DownloadPresenter
from yt_downloader.workers.download_queue import DownloadQueueController


@pytest.fixture
def admission(qapp, tmp_path):
    page = DownloadPresenter(str(tmp_path), SimpleNamespace(add=lambda _: 'local-cover'))
    entries = tuple(PlaylistEntry(str(i), i + 1, f'Episode {i}', f'https://example.org/{i}')
                    for i in range(100))
    media = replace(sample_video(), thumbnail_bytes=None, thumbnail_url='https://example.org/test',
                    media_type='playlist', entries=entries, extractor_key='Example',
                    playlist=PlaylistMetadata(id='batch', title='Test', count=len(entries)))
    page.show_video(media)
    page.selectAllEntries(True)
    controller = AppController.__new__(AppController)
    controller.window = SimpleNamespace(download_page=page, cookies=None)
    controller.settings = AppSettings(download_directory=str(tmp_path), use_cookies=False)
    controller.history = HistoryRepository(tmp_path / 'isolated.db')
    controller.queue = DownloadQueueController(None)
    controller.queue.pause()
    controller.queue.task_queued.connect(page.add_task)
    page.collection_download_requested.connect(controller.enqueue_collection)
    refreshed, errors, inserts, busy = [], [], [], []
    controller.show_error = errors.append
    controller.refresh_history = lambda: refreshed.append(threading.get_ident())
    controller.queue.busy_changed.connect(busy.append)
    page.tasks.rowsInserted.connect(lambda _, start, end: inserts.append((start, end)))
    return SimpleNamespace(controller=controller, page=page, media=media, queue=controller.queue,
                           history=controller.history, errors=errors, inserts=inserts, busy=busy,
                           refreshed=refreshed)


def test_batch_admission_is_one_transaction_one_insert_and_keeps_order(admission, monkeypatch, qtbot):
    a = admission
    threads, events = [], []
    started = threading.Event()
    resume = threading.Event()
    store = a.history.upsert_many

    def gate(records):
        threads.append(threading.get_ident())
        started.set()
        assert resume.wait(5)
        store(records)

    monkeypatch.setattr(a.history, 'upsert_many', gate)
    QTimer.singleShot(0, lambda: events.append('tick'))
    a.page.requestDownload()
    try:
        qtbot.waitUntil(lambda: started.is_set() and bool(events))
        assert a.page.state['savingBatch'] and a.queue.is_busy
        assert a.busy == [True]
        assert threads == [threads[0]] and threads[0] != threading.get_ident()
        assert not a.history.list_records() and not a.inserts
        a.page.requestDownload()  # Guard repeated click while the worker is blocked.
        assert a.page.set_thumbnail(a.media.media_key, b'cover')
        assert a.page.video is not a.media
    finally:
        resume.set()
    qtbot.waitUntil(lambda: not a.page.state['savingBatch'])
    assert not a.errors and not a.page.state['panelOpen']
    assert a.inserts == [(0, 99)]
    assert len(threads) == 1
    assert a.refreshed == [threading.get_ident()]
    assert a.queue.pending_count == len(a.history.list_records()) == a.page.taskCount == 100
    assert [req.video.video_id for req in a.queue._pending] == [str(i) for i in range(100)]
    assert [row['id'] for row in a.page.tasks.rows] == [r.task_id for r in reversed(a.queue._pending)]
    assert len({r.batch_id for r in a.history.list_records()}) == 1
    assert a.busy == [True] and a.queue.is_busy


def test_batch_write_failure_rolls_back_and_selection_can_be_retried(admission, monkeypatch, qtbot):
    a = admission
    original = a.history._write_record

    def fail_midway(connection, record):
        if record.title == 'Episode 51':
            raise sqlite3.OperationalError('test write failure')
        original(connection, record)

    monkeypatch.setattr(a.history, '_write_record', fail_midway)
    a.page.requestDownload()
    qtbot.waitUntil(lambda: not a.queue.is_busy)
    assert a.page.state['panelOpen'] and a.page.state['selectedCount'] == 100
    assert not a.history.list_records() and not a.page.cards and not a.inserts
    assert a.busy == [True, False] and len(a.errors) == 1
    assert a.errors[0].code == 'collection_prepare_failed'
    monkeypatch.setattr(a.history, '_write_record', original)
    a.page.requestDownload()
    qtbot.waitUntil(lambda: not a.page.state['savingBatch'])
    assert a.queue.pending_count == 100 and a.inserts == [(0, 99)]


def test_cancel_racing_commit_keeps_the_queue_busy_until_delivery(admission, monkeypatch, qtbot):
    a = admission
    committed, resume = threading.Event(), threading.Event()
    store = a.history.upsert_many

    def gate(records):
        store(records)
        committed.set()
        assert resume.wait(5)

    monkeypatch.setattr(a.history, 'upsert_many', gate)
    a.page.requestDownload()
    try:
        qtbot.waitUntil(committed.is_set)
        a.queue.cancel_all()
        assert a.queue.is_busy and a.page.state['savingBatch']
    finally:
        resume.set()
    qtbot.waitUntil(lambda: not a.queue.is_busy)
    assert not a.inserts and not a.errors and a.page.state['panelOpen']
    assert a.busy == [True, False] and not a.page.state['savingBatch']
    assert len(a.history.list_records()) == 100
    assert {r.status for r in a.history.list_records()} == {TaskStatus.CANCELLED}


def test_late_batch_does_not_close_or_edit_a_new_parse(admission, qtbot):
    a = admission
    a.page.requestDownload()
    a.page.show_video(sample_video())
    a.page.setField('filename', 'Later result')
    qtbot.waitUntil(lambda: not a.page.state['savingBatch'])
    assert a.inserts == [(0, 99)] and a.queue.pending_count == 100
    assert a.page.state['panelOpen'] and a.page.state['filename'] == 'Later result'


def test_progress_bursts_publish_latest_stage_in_order_and_discard_late_values(qapp, qtbot):
    coalescer = ProgressEventCoalescer()
    received = []
    coalescer.dispatched.connect(lambda p: received.append((p.task_id, p.status, p.percent)))
    video, audio = TaskStatus.DOWNLOADING_VIDEO, TaskStatus.DOWNLOADING_AUDIO
    for i in range(80):
        coalescer.push(DownloadProgress('a', video, i))
    assert received == [('a', video, 0)]
    coalescer.push(DownloadProgress('a', audio, 1))
    assert received[-2:] == [('a', video, 79), ('a', audio, 1)]
    coalescer.push(DownloadProgress('a', audio, 30))
    coalescer.push(DownloadProgress('b', video, 1))
    coalescer.push(DownloadProgress('b', video, 23))
    coalescer.discard('a')
    qtbot.waitUntil(lambda: received[-1] == ('b', video, 23))
    assert ('a', audio, 30) not in received
