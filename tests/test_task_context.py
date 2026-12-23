from dataclasses import replace

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from yt_downloader.core.models import DownloadProgress, DownloadResult, TaskStatus


def test_context_commands_follow_task_state(quick_window, qapp, tmp_path):
    w = quick_window
    w.root.resize(1200, 800)
    page = w.download_page
    request = replace(_request(tmp_path), task_id="target")
    page.add_task(replace(request, task_id="other"))
    page.add_task(request)
    calls = []
    for command in ("pause", "resume", "cancel", "retry", "redownload", "remove", "copy_link",
                    "open_file", "open_folder"):
        getattr(page, command + "_requested").connect(calls.append)

    def item(name):
        return find_item(w, name + "-target")

    def context(x, y):
        run_frames(qapp, 180)
        card = item("task")
        pos = card.mapToScene(QPointF(x, y)).toPoint()
        QTest.mouseClick(w.root, Qt.RightButton, Qt.NoModifier, pos)
        run_frames(qapp, 200)
        assert item("taskRemove").isVisible()

    def invoke(command, expected):
        action = item("taskMenu-" + command)
        assert action.isVisible() and action.isEnabled()
        click_item(w, action)
        run_frames(qapp, 150)
        assert calls == [expected]
        calls.clear()

    page.update_task(DownloadProgress("target", TaskStatus.DOWNLOADING_VIDEO, 10))
    context(32, 38)
    assert not item("taskMenu-resume").isVisible()
    invoke("pause", "target")
    page.paused_task("target")
    run_frames(qapp, 200)
    click_item(w, item("taskPause"), Qt.RightButton)
    run_frames(qapp, 220)
    assert not item("taskMenu-pause").isVisible()
    invoke("resume", "target")
    context(245, 25)
    invoke("cancel", "target")
    page.fail_task("target", TaskStatus.FAILED)
    context(4, 44)
    invoke("retry", "target")
    page.fail_task("target", TaskStatus.CANCELLED)
    context(310, 72)
    invoke("redownload", request)
    context(340, 80)
    invoke("copy", request.video.url)
    path = tmp_path / "saved.mp4"
    page.complete_task(DownloadResult("target", path, 4, "now"))
    context(230, 30)
    invoke("open", str(path))
    context(230, 30)
    invoke("folder", str(path))
    page.selectTasks(True)
    run_frames(qapp, 380)
    context(45, 48)
    assert not page.state["selectedTaskIds"]
    click_item(w, item("taskRemove"))
    assert calls == ["target"]


def test_cancelled_card_reopens_original_link_for_review(qapp, tmp_path, monkeypatch):
    from yt_downloader.app import AppController
    from yt_downloader.infrastructure.paths import AppPaths

    paths = AppPaths.discover(tmp_path / "app-data")
    paths.ensure()
    controller = AppController(qapp, paths)
    page = controller.window.download_page
    try:
        request = replace(_request(tmp_path), filename_stem="original")
        page.add_task(request)
        page.fail_task(request.task_id, TaskStatus.CANCELLED)
        page.set_url("https://example.org/other")
        parsed = []
        monkeypatch.setattr(controller.metadata_process, "start",
                            lambda token, url, config: parsed.append((token, url)))
        page.taskAction(request.task_id, "redownload")
        token, url = parsed[0]
        assert url == request.video.url == page.state["url"]
        controller._metadata_result(token, request.video)
        assert page.state["panelOpen"] and not controller.queue.is_busy
        assert controller._pending_retry is None
        page.set_loading(True)
        page.taskAction(request.task_id, "redownload")
        assert len(parsed) == 1 and page.state["busy"]
    finally:
        controller._shutdown_background_operations()
        controller.window.update(allowClose=True)
        controller.window.close()
        controller.window.dispose()


def test_one_task_menu_survives_ticks_but_closes_on_state_change_and_removal(quick_window, qapp, tmp_path):
    w = quick_window
    page = w.download_page
    for task_id in ('a', 'b'):
        page.add_task(replace(_request(tmp_path), task_id=task_id))
        page.update_task(DownloadProgress(task_id, TaskStatus.DOWNLOADING_VIDEO, 1))
    run_frames(qapp)
    menu = find_item(w, 'taskContextMenu')
    click_item(w, find_item(w, 'task-a'), Qt.RightButton)
    run_frames(qapp, 150)
    assert menu.property('visible')
    page.update_task(DownloadProgress('a', TaskStatus.DOWNLOADING_VIDEO, 25))
    run_frames(qapp, 80)
    assert find_item(w, 'taskMenu-pause-a').isVisible()
    page.paused_task('a')
    run_frames(qapp, 180)
    assert not menu.property('visible')
    button = find_item(w, 'taskOptions-b')
    button.forceActiveFocus()
    QTest.keyClick(w.root, Qt.Key_Menu)
    run_frames(qapp, 160)
    assert find_item(w, 'taskMenu-pause-b').isVisible()
    assert menu == find_item(w, 'taskContextMenu')
    page.remove_task('b')
    run_frames(qapp, 240)
    assert not menu.property('visible')


def test_summary_card_context_and_multiselect(quick_window, qapp, tmp_path):
    from test_batch_summary import batch, finish
    w = quick_window
    page = w.download_page
    for name in ('old', 'new'):
        for req in batch(page, tmp_path, 2, name):
            finish(page, req)
    run_frames(qapp)
    summary = find_item(w, 'summary:old')
    click_item(w, summary, Qt.RightButton)
    run_frames(qapp, 160)
    assert not find_item(w, 'taskMenu-redownload-summary:old').isVisible()
    click_item(w, find_item(w, 'taskMenu-details-summary:old'))
    run_frames(qapp, 350)
    assert [(r['id'], r['expanded']) for r in page.tasks.rows] == [
        ('summary:new', False), ('summary:old', True),
    ]
    click_item(w, find_item(w, 'taskMultiSelect'))
    run_frames(qapp)
    click_item(w, find_item(w, 'batchSelect-summary:old'))
    assert page.state['selectedTaskIds'] == ['summary:old']
    click_item(w, find_item(w, 'taskRemoveSelected'))
    run_frames(qapp)
    assert [r['id'] for r in page.tasks.rows] == ['summary:new']
    assert page.taskCount == 2 and not page.state['taskSelecting']
