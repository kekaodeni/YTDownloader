"""Interaction contracts for the current desktop layout and presentation model."""
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QCoreApplication, QFile, QIODevice, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QInputMethodEvent
from PySide6.QtQml import QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from test_history_repository import _record
from yt_downloader.core.formatting import format_speed
from yt_downloader.core.models import DownloadProgress, SubtitleTrack, TaskStatus, ThumbnailOption


def test_inline_action_and_keyboard_editor_preserve_full_request(quick_window, tmp_path, qapp):
    w = quick_window
    w.root.resize(1200, 800)
    page = w.download_page
    video = _request(tmp_path).video
    page.set_url(video.url)
    page.show_video(video)
    run_frames(qapp, 420)
    panel = find_item(w, 'downloadPanel')
    action = find_item(w, 'downloadButton')
    name = find_item(w, 'filenameInput')
    path = find_item(w, 'directoryInput')
    assert panel.property('inlineAction')
    assert name.isVisible() and path.isVisible()
    assert name.isEnabled() and path.isEnabled()
    assert find_item(w, 'resultMetadata').isVisible()
    assert action.isVisible() and action.isEnabled()
    anchor = action.mapToScene(QPointF())
    original_height = panel.height()
    QTest.keyClick(w.root, Qt.Key_F2)
    run_frames(qapp, 100)
    assert name.hasActiveFocus() and name.property('selectedText') == name.property('text')
    assert panel.height() == original_height and action.mapToScene(QPointF()) == anchor
    commit = QInputMethodEvent()
    commit.setCommitString('coastline')
    QCoreApplication.sendEvent(w.root, commit)
    QTest.keyClick(w.root, Qt.Key_Return)
    run_frames(qapp, 200)
    assert page.state['filename'] == 'coastline'
    assert name.isVisible() and not name.hasActiveFocus() and panel.property('inlineAction')
    click_item(w, path)
    run_frames(qapp, 140)
    assert path.hasActiveFocus()
    directory = str(tmp_path / ('folder-' * 22) / 'end')
    page.setField('directory', directory)
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp, 200)
    assert page.state['panelOpen'] and not panel.property('editing')
    assert path.property('text') == directory
    assert path.isVisible() and panel.height() == original_height
    for width in (500, 1200):
        w.root.resize(width, 700)
        run_frames(qapp, 180)
        assert panel.property('inlineAction') == (width == 1200)
        assert action.isVisible() and action.isEnabled()
        assert action.mapToScene(QPointF()).y() + action.height() <= w.root.height()
        assert name.isVisible() and path.isVisible()
    requests = []
    page.download_requested.connect(lambda *args: requests.append(args))
    click_item(w, action)
    assert len(requests) == 1
    assert requests[0][2:] == ('coastline', directory)


def test_tab_keeps_the_output_fields_above_the_pinned_action(quick_window, tmp_path, qapp):
    w = quick_window
    w.root.resize(500, 560)
    page = w.download_page
    page.show_video(replace(_request(tmp_path).video, title='Long title ' * 24))
    run_frames(qapp, 440)
    footer = find_item(w, 'resultFooter')
    view = find_item(w, 'taskList')
    assert footer.isVisible()
    for key, field in ((Qt.Key_F2, 'filenameInput'), (Qt.Key_Tab, 'directoryInput')):
        QTest.keyClick(w.root, key)
        run_frames(qapp, 160)
        item = find_item(w, field)
        assert item.hasActiveFocus()
        top = item.mapToScene(QPointF()).y()
        assert top >= view.mapToScene(QPointF()).y()
        assert top + item.height() < footer.mapToScene(QPointF()).y()


def test_sidebar_footer_controls_have_independent_hit_areas(quick_window, qapp, qtbot):
    w = quick_window
    w._select_page(3)
    nav = find_item(w, 'mainNavigation')
    settings = find_item(w, 'nav-3')
    selection = find_item(w, 'settingsSelection')
    button = find_item(w, 'themeShortcut')
    divider = find_item(w, 'themeDivider')
    for width in (1200, 900, 899, 500, 1200):
        w.root.resize(width, 640)
        run_frames(qapp, 120)
        assert selection.isVisible() and button.isVisible()
        assert selection.x() == settings.x() == nav.x()
        assert selection.width() == nav.width()
        assert selection.y() == settings.y() and selection.height() == settings.height()
        assert button.width() >= 40 and button.height() >= 40
        assert not settings.mapRectToItem(button, settings.boundingRect()).intersects(button.boundingRect())
        assert divider.isVisible() == (width >= 900)
        if width < 900:
            assert button.y() + button.height() + 8 <= selection.y()
            assert button.x() == settings.x() and button.width() == settings.width()
        else:
            assert settings.x() + settings.width() == divider.x() == button.x()
            assert button.x() + button.width() == selection.x() + selection.width()
            assert button.y() == settings.y() and button.height() == settings.height()
    background = button.property('background')
    QTest.mouseMove(w.root, QPointF(5, 5).toPoint())
    qtbot.waitUntil(lambda: background.property('color').alpha() == 0)
    QTest.mouseMove(w.root, button.mapToScene(button.boundingRect().center()).toPoint())
    qtbot.waitUntil(lambda: background.property('color').alpha() > 0)
    assert button.property('hovered') and not settings.property('hovered')


def test_quick_theme_switch_syncs_with_settings_and_reduced_motion(quick_window, qapp):
    w = quick_window
    preferences = w.settings_page
    preferences.setSetting('theme', 'light')
    preferences.setSetting('reduce_motion', True)
    run_frames(qapp, 70)
    button = find_item(w, 'themeShortcut')
    transition = find_item(w, 'themeTransition')
    toggle = find_item(w, 'useCookieSwitch')
    semantic = QQmlExpression(QQmlEngine.contextForObject(toggle), toggle, 'uiColors').evaluate()[0]
    palette = QQmlExpression(w.engine.rootContext(), w.root,
                             '[palette.window, palette.base, palette.text, palette.buttonText, '
                             'palette.highlight].map(function(color) { return color.toString() }).join(",")')
    for mode in ('dark', 'light', 'dark', 'light'):
        click_item(w, button)
        assert preferences.state['theme'] == w.theme.resolved_mode == mode
        assert not transition.property('active')
        colors = w.theme.state
        expected = ','.join(colors[key].lower() for key in ('canvas', 'surface', 'text', 'text', 'selection'))
        assert palette.evaluate() == (expected, False)
        for key, value in colors.items():
            prop = 'accentText' if key == 'onAccent' else key
            assert semantic.property(prop) == (value if isinstance(value, bool) else QColor(value)), key
    preferences.setSetting('reduce_motion', False)
    for index in (1, 2, 3, 0, 1, 0):
        w._select_page(index)
        run_frames(qapp, 40)
    run_frames(qapp, 420)
    for index in range(4):
        host = find_item(w, f'pageHost-{index}')
        assert host.isVisible() == (index == 0)
        assert host.opacity() == (1 if index == 0 else 0)
    assert not w.grab().isNull()


def test_aggregate_throughput_ignores_stale_progress_and_replaced_rows(quick_window, tmp_path):
    page = quick_window.download_page
    first = replace(_request(tmp_path), task_id='a')
    second = replace(first, task_id='b')

    def transfer(key, rate):
        page.update_task(DownloadProgress(key, TaskStatus.DOWNLOADING_VIDEO, 10, 10, 100, rate))

    page.add_task(first)
    transfer('a', 100_000)
    assert page.totalSpeed == format_speed(100_000)
    page.add_task(second)
    transfer('b', 250_000)
    assert page.totalSpeed == format_speed(350_000)
    page.paused_task('a')
    transfer('a', 300_000)
    assert page.totalSpeed == format_speed(250_000)
    assert page.tasks.get(0)['id'] == 'b'
    assert page.tasks.get(1)['status'] == TaskStatus.PAUSED.value
    page.add_task(second)
    assert not page.totalSpeed
    transfer('b', 95_000)
    assert page.totalSpeed == format_speed(95_000)
    page.cancel_task('b')
    assert not page.totalSpeed


def test_large_history_and_queue_recycle_the_correct_records(quick_window, qapp, tmp_path):
    w = quick_window
    w.settings_page.setSetting('reduce_motion', True)
    tasks = w.download_page
    request = _request(tmp_path)
    ids = [f'bulk-{i}' for i in range(50)]
    with tasks.group_insertions():
        for key in ids:
            tasks.add_task(replace(request, task_id=key))
    w.history_page.set_records([_record(tmp_path, key, TaskStatus.COMPLETED) for key in ids])
    run_frames(qapp, 500)
    assert find_item(w, 'task-bulk-49').property('groupStart')
    assert find_item(w, 'taskCancel-bulk-49').isEnabled()
    w._select_page(1)
    run_frames(qapp, 350)
    view = find_item(w, 'historyList')
    assert find_item(w, 'historyTitle-bulk-0').isVisible()
    view.setProperty('contentY', view.property('originY') + view.property('contentHeight') - view.height())
    run_frames(qapp, 470)
    last = find_item(w, 'historyTitle-bulk-49')
    assert last.isVisible()
    click_item(w, last)
    assert w.history_page.state['selectedId'] == 'bulk-49'
    w.history_page.manage(True)
    run_frames(qapp, 90)
    click_item(w, find_item(w, 'historySelect-bulk-49'))
    assert w.history_page.state['checkedCount'] == 1
    assert w.history_page.model.get(49)['checked']


def test_cover_uses_latest_frame_after_rapid_changes(quick_window, tmp_path, qapp, qtbot):
    """Replace and clear an image-provider URL within the same event loop turn."""
    def picture(width):
        image = QImage(width, 100, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.darkBlue)
        data = QByteArray()
        buffer = QBuffer(data)
        assert buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        assert image.save(buffer, 'PNG')
        return bytes(data)

    a, b = picture(100), picture(200)
    urls = ('https://example.org/square', 'https://example.org/wide')
    w = quick_window
    page = w.toolbox_page
    w._select_page(2)
    run_frames(qapp)
    video = replace(_request(tmp_path).video, thumbnail_bytes=a, thumbnails=(
        ThumbnailOption(urls[0], 100, 100), ThumbnailOption(urls[1], 200, 100),
    ))
    page.set_url(video.url)
    page.show_video(video)
    page.set_tool_preview(urls[0], a)
    page.set_tool_preview(urls[1], b)
    preview = find_item(w, 'toolboxCover')
    for i in range(50):
        page.selectThumbnail(i % 2)
    assert page.state['thumbnailIndex'] == 1
    qtbot.waitUntil(lambda: preview.property('sourceAspectRatio') == 1.0, timeout=3000)
    page.selectThumbnail(0)
    qtbot.waitUntil(lambda: preview.property('sourceAspectRatio') == 2.0, timeout=3000)
    assert preview.property('source') == page.state['thumbnail']


def test_embedded_icons_match_every_svg_source(quick_window):
    base = quick_window.engine.rootContext().contextProperty('iconsBase')
    assert base.toString() == 'qrc:/yt-downloader/icons/'
    sources = sorted((Path(__file__).resolve().parents[1] / 'assets' / 'icons').glob('*.svg'))
    assert sources
    for path in sources:
        icon = QFile(':/yt-downloader/icons/' + path.name)
        assert icon.open(QIODevice.ReadOnly), path.name
        assert bytes(icon.readAll()) == path.read_bytes(), path.name


def test_translating_media_controls_keeps_selected_values(quick_window, tmp_path, qapp):
    w = quick_window
    page = w.download_page
    video = _request(tmp_path).video
    formats = tuple(replace(video.formats[0], label=f'{h}p', height=h,
                            format_selector=str(h), video_format_id=str(h)) for h in (2160, 1080, 720))
    page.show_video(replace(video, formats=formats, subtitles=(SubtitleTrack('en', 'srt', '', data='test'),)))
    page.selectFormat(1)
    page.setSubtitleOption('enabled', True)
    page.selectSubtitleFormat('vtt')
    assert page.state['subtitleFormat'] == 'vtt'
    run_frames(qapp, 300)
    w.i18n.setLanguage('ru-RU')
    run_frames(qapp, 160)
    assert find_item(w, 'formatCombo').property('currentIndex') == 1
    assert find_item(w, 'subtitleFormat').property('currentIndex') == 1
    page.selectMode('audio_only')
    page.selectAudio('mp3', '192')
    run_frames(qapp, 80)
    w.i18n.setLanguage('en-US')
    run_frames(qapp, 160)
    assert find_item(w, 'modeCombo').property('currentIndex') == 2
    assert find_item(w, 'audioCodecCombo').property('currentIndex') == 2
    assert not w.qml_warnings


def test_hidden_pages_defer_resize_and_catch_up_on_navigation(quick_window, qapp):
    w = quick_window
    hosts = [find_item(w, f'pageHost-{i}') for i in range(4)]
    w.root.resize(1200, 800)
    w._select_page(1)
    run_frames(qapp, 350)
    viewport = hosts[1].parentItem()
    assert hosts[1].size() == viewport.size()
    old_history = hosts[1].size()
    w._select_page(0)
    run_frames(qapp, 350)
    w.root.resize(500, 560)
    run_frames(qapp, 200)
    assert old_history != viewport.size()
    assert hosts[0].size() == viewport.size()
    assert hosts[1].size() == old_history

    # Reverse a switch before the outgoing page has finished fading.
    for index in (1, 0, 2, 3):
        w._select_page(index)
        run_frames(qapp, 45)
        assert hosts[index].size() == viewport.size()
    run_frames(qapp, 350)
    assert [h.isVisible() for h in hosts] == [False, False, False, True]
    appearance = find_item(w, 'settingsHost-0')
    w.settings_page.selectCategory(0)
    run_frames(qapp, 300)
    assert appearance.size() == appearance.parentItem().size()
    retained = appearance.size()
    w.settings_page.selectCategory(1)
    run_frames(qapp, 320)
    w.root.resize(1200, 800)
    run_frames(qapp, 180)
    assert appearance.size() == retained != appearance.parentItem().size()
    w.settings_page.selectCategory(0)
    run_frames(qapp, 280)
    assert appearance.size() == appearance.parentItem().size()
    assert not w.qml_warnings


def test_long_queue_navigation_with_variable_card_heights(quick_window, qapp, tmp_path):
    """Recycled rows may change originY even though the header hasn't moved."""
    w, page = quick_window, quick_window.download_page
    w.root.resize(500, 560)
    request = _request(tmp_path)
    with page.group_insertions():
        for i in range(120):
            page.add_task(replace(request, task_id=f'nav-{i}'))
    for i in (1, 2, 116, 117, 118, 119):
        page.update_task(DownloadProgress(
            f'nav-{i}', TaskStatus.DOWNLOADING_VIDEO, 42,
            85_249_229, 201_116_876, 5_670_440, 20,
        ))
    page.paused_task('nav-1')
    run_frames(qapp, 480)
    view = find_item(w, 'taskList')
    view.forceActiveFocus()

    def key(k):
        QTest.keyClick(w.root, k)
        run_frames(qapp, 360)

    def shown(i):
        card = find_item(w, f'task-nav-{i}')
        assert card.isVisible()
        y = card.mapToScene(QPointF()).y() - view.mapToScene(QPointF()).y()
        assert -1 <= y and y + card.height() <= view.height() + 1
        assert view.property("atYEnd" if i == 0 else "atYBeginning")

    key(Qt.Key_End)
    shown(0)
    key(Qt.Key_Home)
    shown(119)
    for _ in range(3):
        before = view.property('contentY') - view.property('originY')
        key(Qt.Key_PageDown)
        assert view.property('contentY') - view.property('originY') > before
    key(Qt.Key_End)
    shown(0)
    key(Qt.Key_Home)
    shown(119)

    # Hold the grip at the end while the final variable-height cards load.
    bar = next(item for item in view.childItems() if item.inherits('QQuickScrollBar'))
    height = bar.property('availableHeight')
    start = bar.property('topPadding') + height * bar.property('visualSize') / 2
    point = bar.mapToScene(QPointF(bar.width() / 2, start)).toPoint()
    end = bar.mapToScene(QPointF(bar.width() / 2, bar.height() - 2)).toPoint()
    QTest.mousePress(w.root, Qt.LeftButton, Qt.NoModifier, point)
    assert bar.property('pressed')
    try:
        for n in range(1, 11):
            QTest.mouseMove(w.root, point + (end - point) * (n / 10))
            run_frames(qapp, 20)
        run_frames(qapp, 140)
    finally:
        QTest.mouseRelease(w.root, Qt.LeftButton, Qt.NoModifier, end)
    run_frames(qapp, 350)
    shown(0)
    assert not w.qml_warnings


def test_navigation_reaches_both_ends_of_form_without_tasks(quick_window, qapp, tmp_path):
    w, page = quick_window, quick_window.download_page
    w.root.resize(500, 560)
    video = _request(tmp_path).video
    page.set_url(video.url)
    page.show_video(video)
    page.setAdvancedToggle("advancedExpanded", True)
    run_frames(qapp, 500)
    view = find_item(w, 'taskList')
    assert view.property('count') == 0 and view.property('contentHeight') > view.height()
    view.forceActiveFocus()
    QTest.keyClick(w.root, Qt.Key_End)
    run_frames(qapp, 300)
    assert view.property('atYEnd')
    QTest.keyClick(w.root, Qt.Key_Home)
    run_frames(qapp, 300)
    assert view.property('atYBeginning')
    assert not w.qml_warnings
