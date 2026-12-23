from dataclasses import replace

from PySide6.QtCore import QPointF
from PySide6.QtGui import QAccessible

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from yt_downloader.core.models import AuthState, DownloadResult, TaskStatus


def test_remove_selected_cards_protects_running_and_files(quick_window, qapp, tmp_path):
    window = quick_window
    window.root.resize(1200, 800)
    page = window.download_page
    path = tmp_path / 'media.mp4'
    path.write_bytes(b'keep')
    for key in ('a', 'b', 'running'):
        page.add_task(replace(_request(tmp_path), task_id=key))
        if key != 'running':
            page.complete_task(DownloadResult(key, path, 4, 'now'))
    page.task_started('running')
    run_frames(qapp)

    def click(name):
        item = find_item(window, name)
        assert item.isVisible() and item.isEnabled()
        click_item(window, item)
        run_frames(qapp)

    click('taskMultiSelect')
    assert not find_item(window, 'taskSelect-running').isVisible()
    click('taskSelect-a')
    assert page.state['selectedTaskIds'] == ['a']
    click('taskSelectAll')
    assert set(page.state['selectedTaskIds']) == {'a', 'b'}
    click('taskRemoveSelected')
    assert list(page.cards) == ['running']
    assert page.task_status('running') == TaskStatus.FETCHING_METADATA
    assert not page.state['taskSelecting']
    assert path.read_bytes() == b'keep'


def test_retry_and_new_completions_are_not_removed(quick_window, tmp_path):
    page = quick_window.download_page
    for key in ('retry', 'cancelled', 'late', 'paused'):
        page.add_task(replace(_request(tmp_path), task_id=key))
    page.fail_task('retry', TaskStatus.FAILED)
    page.fail_task('cancelled', TaskStatus.CANCELLED)
    page.paused_task('paused')
    page.selectTasks(True)
    page.toggleAllTasks()
    assert set(page.state['selectedTaskIds']) == {'retry', 'cancelled'}
    page.add_task(replace(_request(tmp_path), task_id='retry'))
    page.complete_task(DownloadResult('late', tmp_path / 'late.mp4', 4, 'now'))
    assert page.state['selectedTaskIds'] == ['cancelled']
    page.removeSelectedTasks()
    assert set(page.cards) == {'late', 'paused', 'retry'}


def test_long_cookie_labels_keep_both_action_columns_aligned(quick_window, qapp):
    w = quick_window
    w.i18n.setLanguage('ru-RU')
    for prefix, page in [('', 0), ('toolbox-', 2)]:
        w._select_page(page)
        for width in (500, 1200):
            w.root.resize(width, 720)
            run_frames(qapp)
            parse, manage, toggle = [find_item(w, prefix + name) for name in
                                     ('parseButton', 'cookieManagementButton', 'useCookieSwitch')]
            assert parse.size() == manage.size()
            left = manage.mapToScene(QPointF()).x()
            assert abs(parse.mapToScene(QPointF()).x() - left) <= 1
            assert toggle.mapToScene(QPointF()).x() + toggle.width() < left
            assert left + manage.width() <= width
            # Font metrics vary by renderer. Use the full label whenever it fits.
            full = w.i18n.text('download.use_cookie')
            assert QAccessible.queryAccessibleInterface(toggle).text(QAccessible.Text.Name) == full
            assert toggle.property('text') in (full, 'Cookie')
            assert toggle.implicitWidth() <= toggle.width() + 1
            if width == 1200:
                assert toggle.property('text') == full


def test_login_notice_and_action_alignment(quick_window, qapp):
    page = quick_window.download_page
    page.set_url('https://www.bilibili.com/video/BV1LiCtzeE9p/')
    page.setCookieEnabled(True)
    page._show_auth_state(AuthState.INVALID, cookie_used=True, parse_succeeded=True)
    for width in (1200, 760, 500):
        quick_window.root.resize(width, 800)
        run_frames(qapp)
        parse, manage, notice, message = [
            find_item(quick_window, name) for name in
            ('parseButton', 'cookieManagementButton', 'cookieNotice', 'cookieAuthWarning')]
        assert parse.width() == manage.width()
        assert parse.height() == manage.height() == 46
        assert abs(parse.mapToScene(QPointF()).x() - manage.mapToScene(QPointF()).x()) <= 1
        assert notice.isVisible() and message.isVisible()
        assert message.mapToItem(notice, QPointF()).y() + message.height() <= notice.height()


def test_selection_survives_delegate_reuse_and_removal_at_end(quick_window, qapp, tmp_path):
    page = quick_window.download_page
    for i in range(24):
        key = str(i)
        page.add_task(replace(_request(tmp_path), task_id=key))
        page.complete_task(DownloadResult(key, tmp_path / 'done.mp4', 4, 'now'))
    run_frames(qapp)
    page.selectTasks(True)
    page.toggleTask('0')
    run_frames(qapp)
    view = find_item(quick_window, 'taskList')
    view.positionViewAtEnd()
    run_frames(qapp)
    assert view.property('contentY') > 0
    click_item(quick_window, find_item(quick_window, 'taskSelectAll'))
    run_frames(qapp)
    assert len(page.state['selectedTaskIds']) == 24
    click_item(quick_window, find_item(quick_window, 'taskRemoveSelected'))
    run_frames(qapp, 500)
    assert not page.cards and not page.state['taskSelecting']
    assert view.property('count') == 0


def test_reopening_task_menu_restarts_fade_without_zoom(quick_window, qapp, tmp_path):
    window = quick_window
    page = window.download_page
    page.add_task(replace(_request(tmp_path), task_id='done'))
    page.complete_task(DownloadResult('done', tmp_path / 'saved.mp4', 4, 'now'))
    run_frames(qapp)
    options = find_item(window, 'taskOptions-done')
    for _ in range(2):
        click_item(window, options)
        action = find_item(window, 'taskRemove-done')
        surface = action
        while surface.parentItem() and surface.opacity() == 1:
            surface = surface.parentItem()
        assert surface.opacity() < 1
        assert surface.scale() == 1
        run_frames(qapp, 220)
        assert action.isVisible() and surface.opacity() == 1
        click_item(window, find_item(window, 'urlInput'))
        run_frames(qapp, 100)
        assert not action.isVisible()


def test_menu_position_stays_fixed_during_button_release(quick_window, qapp, tmp_path):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    from test_history_repository import _record

    window = quick_window
    window.root.resize(1200, 800)
    page = window.download_page
    page.add_task(replace(_request(tmp_path), task_id='done'))
    page.complete_task(DownloadResult('done', tmp_path / 'saved.mp4', 4, 'now'))
    run_frames(qapp)

    def check(trigger, command):
        button = find_item(window, trigger)
        center = button.mapToScene(QPointF(button.width()/2, button.height()/2)).toPoint()
        # A single mouseClick skips the press animation and masks the drift.
        QTest.mousePress(window.root, Qt.LeftButton, Qt.NoModifier, center)
        run_frames(qapp, 150)
        QTest.mouseRelease(window.root, Qt.LeftButton, Qt.NoModifier, center)
        entry = find_item(window, command)
        positions = []
        def sample():
            if entry.isVisible():
                positions.append(entry.mapToScene(QPointF()))
        timer = QTimer()
        timer.timeout.connect(sample)
        timer.start(5)
        run_frames(qapp, 300)
        timer.stop()
        assert len(positions) >= 2 and entry.isVisible()
        assert all((p - positions[-1]).manhattanLength() < 0.01 for p in positions), trigger
        QTest.mouseClick(window.root, Qt.LeftButton, Qt.NoModifier, QPointF(260, 44).toPoint())
        run_frames(qapp, 160)
        assert not entry.isVisible()

    check('taskOptions-done', 'taskRemove-done')
    history = window.history_page
    history.set_records([_record(tmp_path, 'done', TaskStatus.COMPLETED)])
    history.select('done')
    window._select_page(1)
    run_frames(qapp, 400)
    for _ in range(2):
        check('historyRowMore-done', 'historyContextDelete')
        check('historyMore', 'historyContextDelete')


def test_management_does_not_move_task_rows(quick_window, qapp, tmp_path):
    from PySide6.QtCore import QTimer
    page = quick_window.download_page
    for key in ("first", "second"):
        page.add_task(replace(_request(tmp_path), task_id=key))
        page.complete_task(DownloadResult(key, tmp_path / "done.mp4", 4, "now"))
    for width in (1200, 500):
        quick_window.root.resize(width, 800)
        run_frames(qapp, 400)
        items = [find_item(quick_window, name) for name in
                 ("task-first", "task-second", "taskStatus-first", "taskStatus-second")]
        positions = []

        def sample():
            points = [item.mapToScene(QPointF()) for item in items]
            positions.append(tuple(n for point in points for n in (point.x(), point.y())))

        sample()
        timer = QTimer()
        timer.timeout.connect(sample)
        timer.start(10)
        try:
            for name in ("taskMultiSelect", "taskSelectAll", "taskSelectDone"):
                click_item(quick_window, find_item(quick_window, name))
                run_frames(qapp, 340)
        finally:
            timer.stop()
        assert not page.state["taskSelecting"]
        assert all(max(values) - min(values) < 1 for values in zip(*positions))



def test_management_preserves_url_and_yields_to_external_parse(quick_window, qapp, tmp_path):
    page = quick_window.download_page
    page.set_url("https://example.org/watch")
    page.setCookieEnabled(True)
    page.add_task(replace(_request(tmp_path), task_id="finished"))
    page.fail_task("finished", TaskStatus.CANCELLED)
    run_frames(qapp)
    page.selectTasks(True)
    run_frames(qapp, 400)
    assert find_item(quick_window, "taskSelectionBar").isVisible()
    for key in ("parseButton", "cookieManagementButton", "urlInput"):
        assert not find_item(quick_window, key).isVisible()
    page.toggleAllTasks()
    page.set_loading(True)
    run_frames(qapp, 400)
    assert not page.state["taskSelecting"] and not page.state["selectedTaskIds"]
    assert "finished" in page.cards
    assert find_item(quick_window, "parseButton").isEnabled()
    assert page.state["cookieEnabled"] and page.state["url"] == "https://example.org/watch"


def test_actions_follow_url_and_task_list(quick_window, qapp, tmp_path):
    window = quick_window
    page = window.download_page
    request = _request(tmp_path)
    page.set_url("https://example.org/watch")
    page.show_video(request.video)
    page.setPanelOpen(False)
    page.add_task(replace(request, task_id="one"))
    page.fail_task("one", TaskStatus.CANCELLED)
    for width, locale in ((1200, "zh-CN"), (500, "zh-CN"), (500, "ru-RU")):
        window.root.resize(width, 800)
        window.i18n.setLanguage(locale)
        run_frames(qapp, 400)
        field = find_item(window, "urlInput")
        clear = find_item(window, "clearUrl")
        result = find_item(window, "reopenResult")
        manage = find_item(window, "taskMultiSelect")
        parse = find_item(window, "parseButton")

        def left(item):
            return item.mapToScene(QPointF()).x()

        def right(item):
            return left(item) + item.width()

        for action in (result, manage):
            assert action.isVisible() and action.isEnabled()
            assert action.property("appearance") == "quiet"
        if width == 500:
            available = field.width() - field.property("leftPadding") - field.property("rightPadding")
            assert available >= 90
            assert field.property("abbreviatedText") == "example.org/watch"
            assert field.property("text") == "https://example.org/watch"
        assert right(field) - field.property("rightPadding") <= left(clear)
        assert right(clear) < left(result) < right(result) < right(field)
        assert abs(right(manage) - right(parse)) < 1
        assert right(find_item(window, "taskCountBadge")) < left(manage)
        click_item(window, find_item(window, "taskMultiSelect"))
        run_frames(qapp, 350)
        done = find_item(window, "taskSelectDone")
        assert done.isVisible() and not find_item(window, "reopenResult").isVisible()
        assert abs(right(done) - right(find_item(window, "taskSelectionBar"))) < 1
        click_item(window, done)
        run_frames(qapp, 350)
