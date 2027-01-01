from dataclasses import replace

import pytest
from PySide6.QtCore import QBuffer, QIODevice, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtGui import QAccessible, QImage

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from yt_downloader.core.models import DownloadProgress, DownloadResult, TaskStatus
from yt_downloader.services.download_speed import DownloadSpeedEstimator
from yt_downloader.ui.quick_download import TaskPresentation


def test_portrait_cover_fits_result_and_queue_without_resizing_rows(quick_window, qapp, qtbot, tmp_path):
    window = quick_window
    window.root.resize(1200, 800)
    page = window.download_page
    request = _request(tmp_path)
    image = QImage(90, 120, QImage.Format.Format_RGB32)
    image.fill(0xff23568a)
    data = QBuffer()
    assert data.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(data, "PNG")
    portrait = replace(request.video, thumbnail_bytes=bytes(data.data()))

    def assert_uncropped(name):
        holder = find_item(window, name)
        qtbot.waitUntil(lambda: holder.property("sourceAspectRatio") < 1, timeout=5000)
        picture = next(child for child in holder.childItems()
                       if (child.property("paintedHeight") or 0) > 0 and child.property("source"))
        assert picture.property("paintedHeight") <= holder.height() + 1
        assert picture.property("paintedWidth") <= holder.width() + 1
        assert picture.property("paintedWidth") / picture.property("paintedHeight") == pytest.approx(.75, abs=.01)

    page.show_video(portrait)
    run_frames(qapp, 360)
    assert_uncropped("resultCover")
    page.setPanelOpen(False)
    page.add_task(replace(request, task_id="empty"))
    page.add_task(replace(request, video=portrait, task_id="portrait"))
    run_frames(qapp, 420)
    assert_uncropped("taskCover-portrait")
    assert find_item(window, "task-portrait").height() == find_item(window, "task-empty").height()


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
    assert find_item(w, 'taskList').height() > w.root.height() / 2
    assert pos(first).y() + first.height() < w.root.height()
    assert '/' not in find_item(w, 'taskBytes-done').property('text')
    done_color = find_item(w, 'taskProgress-done').property('fillColor')
    active_color = find_item(w, 'taskProgress-live').property('fillColor')
    assert done_color != active_color
    # The newer task keeps its position through pause and cancellation.
    assert pos(second).y() + second.height() < pos(first).y()
    newest_y = pos(second).y()
    # Keep one primary action, and put the secondary command in the same
    # accessible menu as keyboard and right-click navigation.
    for primary, secondary in (('Folder-done', 'open'), ('Pause-live', 'cancel')):
        key = primary.split('-')[-1]
        button = find_item(w, 'task' + primary)
        menu = find_item(w, 'taskOptions-' + key)
        assert button.isVisible() and menu.isVisible()
        assert abs(pos(menu).y() - pos(button).y()) < 1
        assert 0 < pos(menu).x() - pos(button).x() - button.width() <= 10
        assert button.width() == pytest.approx(menu.width(), abs=1)
        assert button.property('hint') == button.property('text')
        for control in (button, menu):
            assert 32 <= control.width() <= 40 and control.height() >= 32
            assert QAccessible.queryAccessibleInterface(control).text(QAccessible.Text.Name) == control.property('hint')
        assert pos(menu).x() + menu.width() == pytest.approx(pos(first).x() + first.width() - 14, abs=1)
        click_item(w, menu)
        run_frames(qapp, 160)
        command = find_item(w, 'taskMenu-' + secondary + '-' + key)
        assert command.isVisible() and command.isEnabled() and command.property('text')
        QTest.keyClick(w.root, Qt.Key_Escape)
        run_frames(qapp, 160)
        assert menu.hasActiveFocus()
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
