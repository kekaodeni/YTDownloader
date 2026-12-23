from dataclasses import replace

import pytest
from PySide6.QtCore import QPointF

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from yt_downloader.core.models import DownloadProgress, DownloadResult, TaskStatus
from yt_downloader.services.download_speed import DownloadSpeedEstimator
from yt_downloader.ui.quick_download import TaskPresentation


def test_eta_uses_measured_rate_after_slow_start_and_resets_on_component_change(tmp_path):
    now = [0.0]
    card = TaskPresentation(_request(tmp_path), meter=DownloadSpeedEstimator(clock=lambda: now[0]))
    mib = 1024**2
    for i in range(21):
        now[0] = i / 4
        card.progress(DownloadProgress("x", TaskStatus.DOWNLOADING_VIDEO, 1,
                                       int((i * 2.2 / 4) * mib), int(1.4 * 1024 * mib),
                                       .045 * mib if i == 0 else 2.2 * mib, 3305))
        if i == 0:
            assert card.values['etaTime'] == '—'
        if i == 4:
            assert card.values['etaTime'] == '10:51'
    assert card.values['speed'] == '2.2 MB/s'
    assert card.values['etaTime'] == '10:47'
    now[0] += 2.5
    card.refresh_metrics()
    assert card.values['etaTime'] == '—'
    card.progress(DownloadProgress("x", TaskStatus.DOWNLOADING_AUDIO, 85, 200, 250, 10))
    assert card.values['speed'] == '10 B/s'
    assert card.values['etaTime'] == '—'
    now[0] += 1
    card.progress(DownloadProgress("x", TaskStatus.DOWNLOADING_AUDIO, 90, 210, 250, 10))
    assert card.values['etaTime'] == '00:04'


def test_fragment_eta_does_not_use_unstable_byte_total(tmp_path):
    now = [0.]
    card = TaskPresentation(_request(tmp_path), meter=DownloadSpeedEstimator(clock=lambda: now[0]))
    for i in range(2):
        now[0] = float(i)
        card.progress(DownloadProgress("x", TaskStatus.DOWNLOADING_VIDEO, 1, 100 * i, 101, 100,
                                       80 - i, total_is_estimate=True))
    assert card.values['etaTime'] == '01:19'


@pytest.mark.parametrize("width,locale", [(1200, "zh-CN"), (500, "zh-CN"), (500, "ru-RU")])
def test_independent_cards_and_action_pairs(quick_window, qapp, tmp_path, width, locale):
    w = quick_window
    w.root.resize(width, 800)
    w.i18n.setLanguage(locale)
    page = w.download_page
    request = replace(_request(tmp_path), task_id="done")
    page.add_task(request)
    page.complete_task(DownloadResult("done", tmp_path / 'done.mp4', 100, 'now'))
    run_frames(qapp)
    page.add_task(replace(request, task_id="live"))
    page.task_started("live")
    page.update_task(DownloadProgress("live", TaskStatus.DOWNLOADING_VIDEO, 1, 11000000, 1500000000, 2300000))
    run_frames(qapp, 400)

    def pos(item):
        return item.mapToScene(QPointF())

    first, second = (find_item(w, 'task-' + key) for key in ('done', 'live'))
    assert '/' not in find_item(w, 'taskBytes-done').property('text')
    done_color = find_item(w, 'taskProgress-done').property('fillColor')
    active_color = find_item(w, 'taskProgress-live').property('fillColor')
    assert done_color != active_color
    # The newer task keeps its position through pause and cancellation.
    assert pos(second).y() + second.height() < pos(first).y()
    newest_y = pos(second).y()
    for left, right in (('Open-done', 'Folder-done'), ('Pause-live', 'Cancel-live')):
        a, b = (find_item(w, 'task' + key) for key in (left, right))
        assert pos(a).y() == pos(b).y()
        assert pos(b).x() - pos(a).x() - a.width() == pytest.approx(8, abs=1)
        assert a.width() == pytest.approx(b.width(), abs=1)
        for button in (a, b):
            label = button.property('contentItem')
            assert label.property('paintedHeight') <= button.height()
            assert label.property('paintedWidth') <= button.width()
            if locale == 'zh-CN':
                assert label.property('lineCount') == 1
        assert pos(b).x() + b.width() == pytest.approx(pos(first).x() + first.width() - 14, abs=1)
    if width == 1200:
        speed, size, eta = (find_item(w, 'task' + key + '-live') for key in ('Speed', 'Bytes', 'Eta'))
        assert pos(size).x() - pos(speed).x() - speed.width() == pytest.approx(20, abs=1)
        assert pos(eta).x() - pos(size).x() - size.width() == pytest.approx(20, abs=1)
    events = []
    page.pause_requested.connect(events.append)
    click_item(w, find_item(w, 'taskPause-live'))
    assert events == ['live']
    page.paused_task('live')
    run_frames(qapp)
    assert pos(second).y() == pytest.approx(newest_y, abs=1)
    assert pos(second).y() + second.height() < pos(first).y()
    page.fail_task('live', TaskStatus.CANCELLED)
    run_frames(qapp)
    stopped_color = find_item(w, 'taskProgress-live').property('fillColor')
    assert stopped_color not in (active_color, done_color)
    assert pos(second).y() == pytest.approx(newest_y, abs=1)
    assert pos(second).y() + second.height() < pos(first).y()
    assert page.tasks.count == 2
    page.remove_task('done')
    run_frames(qapp, 380)
    assert page.tasks.count == 1 and page.tasks.get(0)['id'] == 'live'
    assert second.isVisible()
