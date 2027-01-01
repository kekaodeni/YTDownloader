"""V0.8 regressions, including the repeated missing sample in the QQ recordings."""
from dataclasses import replace

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQml import QQmlExpression
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from scripts.verify_quick_ui import sample_video
from test_browser_incoming import send
from test_download_service import _request
from yt_downloader.browser_companion.incoming import IncomingBrowserRequests
from yt_downloader.core.models import DownloadProgress, TaskStatus
from yt_downloader.services.download_speed import DownloadSpeedEstimator
from yt_downloader.ui.quick_download import TaskPresentation
from yt_downloader.ui.progress_dispatch import ProgressEventCoalescer

VIDEO = TaskStatus.DOWNLOADING_VIDEO


def test_display_survives_gaps_decays_on_silence_and_recovers(tmp_path):
    now = [0.0]
    card = TaskPresentation(_request(tmp_path), meter=DownloadSpeedEstimator(clock=lambda: now[0]))
    for i in range(41):
        now[0] = i / 10
        raw = (5, None, 7.6, 4, 6)[i % 5]
        event = DownloadProgress('task-1', VIDEO, 8.1 + i * .005,
                                 (100 + i) * 524288, 1024**3, raw * 1024**2 if raw else None, 420)
        card.progress(event)
        assert card.values['speed'] == '5.0 MB/s'
        assert card.values['percentText'] == '8%'
        assert card.values['progressValue'] == pytest.approx(event.percent)
    assert card.values['etaTime'] != '07:00'
    now[0] += 3
    card.refresh_metrics()
    assert card.values['speed'] == '3.5 MB/s'
    now[0] += 2
    card.refresh_metrics()
    assert card.values['speed'] == '0 B/s'
    assert card.values['etaTime'] == '—'
    now[0] += .5
    card.progress(replace(event, speed=2 * 1024**2, downloaded_bytes=event.downloaded_bytes + 5000))
    assert card.values['speed'] == '2.0 MB/s'
    card.progress(DownloadProgress('task-1', TaskStatus.PAUSED))
    assert not card.values['live'] and card.latest is None
    card.progress(replace(event, status=TaskStatus.DOWNLOADING_AUDIO, speed=1024))
    assert card.values['speed'] == '1.0 KB/s'


def test_dispatch_discards_only_finished_task(qapp):
    events = []
    dispatch = ProgressEventCoalescer()
    dispatch.dispatched.connect(events.append)
    for key in ('one', 'two'):
        dispatch.push(DownloadProgress(key, VIDEO, 1))
        dispatch.push(DownloadProgress(key, VIDEO, 2))
    dispatch.discard('one')
    dispatch.flush()
    assert [(p.task_id, p.percent) for p in events] == [('one', 1), ('two', 1), ('two', 2)]


@pytest.mark.parametrize('width,height', [(1200, 800), (500, 560)])
def test_parse_keeps_queue_stable_then_expands_inline(quick_window, qapp, qtbot, tmp_path, width, height):
    w = quick_window
    w.root.resize(width, height)
    page = w.download_page
    page.set_url(sample_video().url)
    request = _request(tmp_path)
    page.add_task(request)
    run_frames(qapp)
    tasks = find_item(w, 'taskList')
    before = tasks.mapToScene(QPointF()).y()
    page.set_loading(True)
    run_frames(qapp, 200)
    assert find_item(w, 'parseLight').property('shown')
    assert tasks.mapToScene(QPointF()).y() == pytest.approx(before, abs=1)
    page.set_loading(False)
    page.show_video(sample_video())
    run_frames(qapp, 380)
    panel = find_item(w, 'downloadPanel')
    assert panel.property('opened')
    # The inline card and each task share the same scroll gutter.
    assert panel.width() == pytest.approx(tasks.width() - 18, abs=1)
    assert panel.width() == pytest.approx(find_item(w, 'task-' + request.task_id).width(), abs=1)
    assert panel.mapToScene(QPointF()).y() == pytest.approx(tasks.mapToScene(QPointF()).y(), abs=1)
    page.setField('filename', 'my edit')
    page.setAdvancedToggle('advancedExpanded', True)
    run_frames(qapp)
    # The animation advances on frame ticks. A wall-clock delay can end
    # one tick before the last frame on a busy or occluded desktop.
    with qtbot.waitSignal(panel.visibleChanged, timeout=1000):
        QTest.keyClick(w.root, Qt.Key_Escape)
    assert not page.state['panelOpen'] and not panel.isVisible()
    assert find_item(w, 'reopenResult').hasActiveFocus()
    click_item(w, find_item(w, 'reopenResult'))
    run_frames(qapp, 360)
    assert panel.property('opened') and page.state['filename'] == 'my edit'
    assert page.state['advancedExpanded']
    with qtbot.waitSignal(panel.visibleChanged, timeout=1000):
        page.submitted(1)
    assert not panel.isVisible() and panel.height() == 0
    assert page.state['ready']
    page.set_url('https://example.org/new')
    assert not page.state['ready']


def test_browser_waits_until_configuration_is_closed(quick_window, qapp):
    w = quick_window
    page = w.download_page
    page.show_video(sample_video())
    receiver = IncomingBrowserRequests(w)
    urls = []
    page.parse_requested.connect(urls.append)
    send(receiver, 'https://example.org/next')
    run_frames(qapp, 320)
    assert not urls and page.state['panelOpen']
    page.setPanelOpen(False)
    run_frames(qapp)
    assert urls == ['https://example.org/next']
    assert page.tasks.count == 0


def test_two_live_cards_ignore_late_terminal_and_paused_progress(quick_window, tmp_path):
    page = quick_window.download_page
    for key in ['a', 'b']:
        page.add_task(replace(_request(tmp_path), task_id=key))
        page.update_task(DownloadProgress(key, VIDEO, 15, 15, 100, 1024 if key == 'a' else 2048))
    assert page.cards['a'].values['speed'] != page.cards['b'].values['speed']
    page.fail_task('a', TaskStatus.FAILED)
    page.paused_task('b')
    for key in ['a', 'b']:
        page.update_task(DownloadProgress(key, VIDEO, 20, 20, 100, 999))
    page._tick_metrics()
    assert page.task_status('a') == TaskStatus.FAILED
    assert page.task_status('b') == TaskStatus.PAUSED
    assert not page._metrics_timer.isActive()


def test_partial_submission_keeps_only_unqueued_episodes(qapp, tmp_path):
    from yt_downloader.services.media_metadata import resolve_metadata
    from yt_downloader.ui.quick_download import DownloadPresenter

    media = resolve_metadata({
        '_type': 'playlist', 'title': 'Set', 'entries': [
            {'title': str(index), 'url': f'https://example.org/{index}'} for index in range(5)
        ]
    }, 'https://example.org/list')
    page = DownloadPresenter(str(tmp_path), None)
    page.show_video(media)
    page.selectAllEntries(True)
    page.selectEntry(1, False)
    page.submitted(0, 4)
    assert page.state['panelOpen'] and page.state['selectedCount'] == 4
    page.submitted(2, 4)
    assert page.state['panelOpen'] and page.state['selectedCount'] == 2
    received = []
    page.collection_download_requested.connect(lambda _, entries: received.extend(entry.title for entry in entries))
    page.requestDownload()
    assert received == ['3', '4']
    page.submitted(2, 2)
    assert not page.state['panelOpen'] and page.state['ready']


def test_speed_and_eta_have_independent_update_cadence(tmp_path):
    now = [0.0]
    card = TaskPresentation(_request(tmp_path), meter=DownloadSpeedEstimator(clock=lambda: now[0]))
    observed = []
    for index in range(31):
        now[0] = index / 10
        card.progress(DownloadProgress('task-1', VIDEO, 4.1 + index * .01,
                                       256 * 1024 + 16384 * index**2, 100_000_000, 1_000_000))
        observed.append((now[0], card.values['speed'], card.values['etaTime']))
    for column, minimum in [(1, .25), (2, 1)]:
        times = [0.0] + [b[0] for a, b in zip(observed, observed[1:]) if a[column] != b[column]]
        assert len(times) >= 3 and all(b - a >= minimum - 1e-6 for a, b in zip(times, times[1:]))
    card.progress(DownloadProgress('task-1', TaskStatus.MERGING))
    assert not card.values['live'] and card.latest is None


def test_interrupted_parse_does_not_start_a_loop(quick_window, qapp):
    from yt_downloader.core.models import ParseState
    page = quick_window.download_page
    line = find_item(quick_window, 'parseLight')
    page.set_parse_state(ParseState.RUNNING)
    page.set_parse_state(ParseState.CANCELLED)
    run_frames(qapp, 200)
    assert not line.property('shown')
    quick_window.settings_page.setSetting('reduce_motion', True)
    page.set_parse_state(ParseState.RUNNING)
    run_frames(qapp, 200)
    initial = line.property('phase')
    run_frames(qapp, 200)
    assert line.property('shown') and line.property('phase') == initial
    page.set_parse_state(ParseState.FAILED)
    run_frames(qapp, 180)
    assert not line.property('shown')


def test_task_more_menu_routes_removal_separately_from_cancel(quick_window, qapp, tmp_path):
    w = quick_window
    page = w.download_page
    request = _request(tmp_path)
    page.add_task(request)
    page.update_task(DownloadProgress(request.task_id, VIDEO, 10, 100, 1000, 1024))
    cancelled, removed = [], []
    page.cancel_requested.connect(cancelled.append)
    page.remove_requested.connect(removed.append)
    run_frames(qapp, 300)
    options = find_item(w, 'taskOptions-' + request.task_id)
    click_item(w, options)
    run_frames(qapp, 220)
    label = w.i18n.messages['app.delete_task_accept']
    remove = find_item(w, 'taskRemove-' + request.task_id)
    icon, undefined = QQmlExpression(w.engine.rootContext(), remove, 'icon.source.toString()').evaluate()
    assert not undefined and icon.endswith('/icons/delete_regular.svg')
    assert remove.property('destructive') and remove.property('text') == label
    action = find_item(w, 'menuHighlight-' + label)
    assert action.isVisible()
    click_item(w, action)
    run_frames(qapp, 250)
    assert removed == [request.task_id] and cancelled == []
    assert options.hasActiveFocus()
    click_item(w, options)
    run_frames(qapp, 220)
    click_item(w, find_item(w, 'taskMenu-cancel-' + request.task_id))
    assert cancelled == [request.task_id]
