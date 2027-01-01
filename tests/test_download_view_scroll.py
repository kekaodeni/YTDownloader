"""Viewport behavior through the actual Qt Quick download view."""
from dataclasses import replace
from types import SimpleNamespace
from pathlib import Path

from PySide6.QtCore import QPointF, QTimer, Qt, QMetaObject, Q_ARG
from PySide6.QtTest import QTest
import pytest

from yt_downloader.app import AppController
from yt_downloader.workers.request_gate import LatestRequestGate

from conftest import click_item, find_item, run_frames
from scripts.verify_quick_ui import sample_video
from yt_downloader.core.models import DownloadRequest


def test_inline_configuration_shares_task_list_with_sticky_action(quick_window, qapp):
    # Exercise the sticky footer in the narrow layout where it is used.
    quick_window.root.resize(500, 560)
    page = quick_window.download_page
    add_anchor_test_tasks(page, count=8)
    run_frames(qapp)
    tasks = find_item(quick_window, 'taskList')
    tasks.setProperty('contentY', 45)
    assert tasks.property('contentY') == 45
    page.show_video(sample_video())
    page.setAdvancedToggle('advancedExpanded', True)
    # Keep the natural submit position below the viewport for the full 88px.
    page.setAdvancedToggle('clipEnabled', True)
    run_frames(qapp, 360)
    view = find_item(quick_window, 'taskList')
    button = find_item(quick_window, 'downloadButton')
    assert find_item(quick_window, 'resultFooter').isVisible()
    assert find_item(quick_window, 'downloadPanel').property('pinFooter')
    y = scene_y(button)
    view.setProperty('contentY', view.property('originY') + 88)
    run_frames(qapp, 80)
    assert view.property('contentY') > view.property('originY')
    assert scene_y(button) == pytest.approx(y, abs=.5)
    assert tasks.property('contentY') - tasks.property('originY') == pytest.approx(88, abs=.5)
    assert scene_y(button) + button.height() <= quick_window.root.height()


def add_anchor_test_tasks(page, count=3):
    video = sample_video()
    for index in range(count):
        page.add_task(DownloadRequest(f'anchor-{index}', video, video.formats[0], Path(page.state['directory']), 'anchor'))


def scene_y(item):
    return item.mapToScene(QPointF(0, 0)).y()


def scroll_to(window, item, offset=100):
    view = find_item(window, 'taskList')
    origin = view.property('originY')
    maximum = origin + max(0, view.property('contentHeight') - view.height())
    desired = view.property('contentY') + scene_y(item) - scene_y(view) - offset
    view.setProperty('contentY', max(origin, min(maximum, desired)))


@pytest.mark.parametrize('size, inline, pinned', [
    ((1200, 800), True, False),
    ((900, 960), False, False),
    ((500, 560), False, True),
])
def test_advanced_disclosure_keeps_download_action_and_format_columns(quick_window, qapp, qtbot, size, inline, pinned):
    w = quick_window
    w.root.resize(*size)
    page = w.download_page
    page.show_video(sample_video())
    add_anchor_test_tasks(page, count=3)
    card = find_item(w, 'downloadPanel')
    panel = find_item(w, 'advancedOptionsPanel')
    toggle = find_item(w, 'advancedOptionsToggle')
    action = find_item(w, 'downloadButton')
    viewport = find_item(w, 'taskList')
    controls = [action, find_item(w, 'modeCombo'), find_item(w, 'formatCombo')]
    qtbot.waitUntil(lambda: card.property('reveal') == 1)
    assert card.property('inlineAction') == inline and card.property('pinFooter') == pinned
    if pinned:
        # The reveal can reach 1 before the ListView commits its new origin.
        qtbot.waitUntil(lambda: not card.property('anchorController').property('pending'))
        scroll_to(w, toggle, 80)
        assert scene_y(toggle) - scene_y(viewport) == pytest.approx(80, abs=1)
    run_frames(qapp, 120)
    slot = action.parentItem()
    frames = []

    def record():
        frames.append((action.parentItem(), [
            (c.mapToScene(QPointF()).x(), scene_y(c), c.width(), c.height()) for c in controls
        ]))

    record()
    assert scene_y(viewport) <= scene_y(action)
    assert scene_y(action) + action.height() <= scene_y(viewport) + viewport.height()
    w.root.afterAnimating.connect(record)
    try:
        for expanded in (True, False):
            click_item(w, toggle)
            assert page.state['advancedExpanded'] == expanded
            qtbot.waitUntil(lambda: panel.property('expansion') == int(expanded), timeout=2000)
            run_frames(qapp, 80)
            record()
    finally:
        w.root.afterAnimating.disconnect(record)
    assert len(frames) > 3
    for parent, bounds in frames:
        assert parent == slot
        for actual, initial in zip(bounds, frames[0][1]):
            assert actual == pytest.approx(initial, abs=.5)


def test_local_expansion_keeps_header_visual_anchor(quick_window, qapp):
    page = quick_window.download_page
    page.show_video(sample_video())
    add_anchor_test_tasks(page)
    run_frames(qapp)
    header = find_item(quick_window, 'advancedOptionsToggle')
    # Exercise a local expansion, leaving room below the viewport. The
    # dedicated bottom-edge test covers the end-following behavior.
    view = find_item(quick_window, 'taskList')
    scroll_to(quick_window, header, 140)
    run_frames(qapp, 50)
    before = scene_y(header)
    click_item(quick_window, header)
    run_frames(qapp)
    assert page.state['advancedExpanded']
    assert abs(scene_y(header) - before) < 2
    click_item(quick_window, header)
    run_frames(qapp)
    assert not page.state['advancedExpanded']
    assert abs(scene_y(header) - before) < 2


def test_clip_and_postprocess_changes_preserve_scroll(quick_window, qapp):
    page = quick_window.download_page
    page.show_video(sample_video())
    page.setAdvancedToggle('advancedExpanded', True)
    run_frames(qapp)
    toggle = find_item(quick_window, 'clipEnabled')
    scroll_to(quick_window, toggle)
    run_frames(qapp, 50)
    before = scene_y(toggle)
    for enabled in (True, False):
        page.setAdvancedToggle('clipEnabled', enabled)
        for _ in range(14):
            run_frames(qapp, 20)
            assert abs(scene_y(toggle) - before) < 2
    for name in ('embedThumbnail', 'embedMetadata', 'embedChapters', 'sponsorblockMark'):
        page.setAdvancedToggle(name, True)
        run_frames(qapp, 50)
        assert abs(scene_y(toggle) - before) < 2
    page.setAdvancedField('remuxContainer', 'mkv')
    page.selectFormat(0)
    page.setAdvancedField('clipStart', '03:15')
    run_frames(qapp)
    assert abs(scene_y(toggle) - before) < 2


def test_collapse_at_content_end_keeps_view_in_bounds(quick_window, qapp):
    page = quick_window.download_page
    page.show_video(sample_video())
    page.setAdvancedToggle('advancedExpanded', True)
    run_frames(qapp)
    scroll_to(quick_window, find_item(quick_window, 'downloadButton'))
    page.setAdvancedToggle('advancedExpanded', False)
    run_frames(qapp)
    view = find_item(quick_window, 'taskList')
    offset = view.property('contentY') - view.property('originY')
    assert 0 <= offset <= max(0, view.property('contentHeight') - view.height()) + 1


@pytest.mark.parametrize('field', ['advancedExpanded', 'clipEnabled'])
@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('enabled', [False, True])
def test_bottom_mutation_preserves_bottom_in_every_rendered_frame(quick_window, qapp, field, theme, enabled):
    page = quick_window.download_page
    quick_window.theme.set_mode(theme)
    page.show_video(sample_video())
    # Compact cards leave the button visible with just three tasks. Exercise
    # a real off-screen mutation here, and visible controls separately below.
    add_anchor_test_tasks(page, count=8)
    page.setAdvancedToggle('advancedExpanded', field == 'clipEnabled' or not enabled)
    page.setAdvancedToggle('clipEnabled', not enabled if field == 'clipEnabled' else True)
    view = find_item(quick_window, 'taskList')
    panel = find_item(quick_window, 'downloadPanel')
    advanced = find_item(quick_window, 'advancedOptionsPanel')
    # Do not start measuring while the initial reveal changes the scroll range.
    run_frames(qapp, 400)
    for _ in range(20):
        if (panel.property('reveal') == 1
                and advanced.property('expansion') == int(page.state['advancedExpanded'])):
            break
        run_frames(qapp, 40)
    assert panel.property('reveal') == 1
    # The user action releases the initial header positioning, unlike a raw
    # contentY assignment while ListView is polishing its last frame.
    view.forceActiveFocus()
    run_frames(qapp, 80)
    QTest.keyClick(quick_window.root, Qt.Key_End)
    run_frames(qapp, 60)
    assert abs(view.property('contentHeight') - (view.property('contentY') - view.property('originY')) - view.height()) < 2
    observations = []
    timer = QTimer()
    def capture():
        assert not quick_window.grab().isNull()
        gap = view.property('contentHeight') - (view.property('contentY') - view.property('originY')) - view.height()
        observations.append(gap)
    timer.timeout.connect(capture)
    timer.start(5)
    try:
        item = find_item(quick_window, 'advancedOptionsToggle' if field == 'advancedExpanded' else 'clipEnabled')
        assert scene_y(item) < scene_y(view)
        assert scene_y(find_item(quick_window, 'taskQueueBar')) == pytest.approx(scene_y(view), abs=1)
        if field == 'advancedExpanded':
            QMetaObject.invokeMethod(item, 'clicked', Qt.DirectConnection)
        else:
            QMetaObject.invokeMethod(item, 'changed', Qt.DirectConnection, Q_ARG(bool, enabled))
        assert page.state[field] == enabled
        run_frames(qapp, 300)
    finally:
        timer.stop()
    assert observations
    assert all(abs(gap) < 2 or view.property('contentHeight') <= view.height() for gap in observations), observations
    view.setProperty('contentY', view.property('originY'))
    run_frames(qapp, 60)
    assert abs(view.property('contentY') - view.property('originY')) < 1


@pytest.mark.parametrize('offset', [120, 350])
def test_removing_last_task_preserves_or_smoothly_follows_disclosure(quick_window, qapp, offset):
    import time
    page = quick_window.download_page
    video = sample_video()
    page.show_video(video)
    page.setAdvancedToggle('advancedExpanded', True)
    page.add_task(DownloadRequest('last', video, video.formats[0], Path(page.state['directory']), 'last'))
    run_frames(qapp)
    item = find_item(quick_window, 'advancedOptionsToggle')
    scroll_to(quick_window, item, offset)
    run_frames(qapp, 80)
    samples = [(time.perf_counter(), scene_y(item))]
    timer = QTimer()
    def capture():
        quick_window.grab()
        samples.append((time.perf_counter(), scene_y(item)))
    timer.timeout.connect(capture)
    timer.start(8)
    try:
        page.remove_task('last')
        run_frames(qapp, 550)
    finally:
        timer.stop()
    distance = abs(samples[-1][1] - samples[0][1])
    if distance > 2:
        assert len({round(y, 1) for _, y in samples}) > 5
        assert all(abs(y2-y1) <= 3*distance/.170*(t2-t1+.017)+5
                   for (t1,y1),(t2,y2) in zip(samples,samples[1:])), samples
    else:
        assert all(abs(y-samples[0][1]) < 2 for _,y in samples)
    assert find_item(quick_window, 'taskList').property('count') == 0


@pytest.mark.parametrize('field', ['advancedExpanded', 'clipEnabled'])
@pytest.mark.parametrize('extractor', ['Youtube', 'BiliBili'])
@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_every_rendered_toggle_frame_keeps_card_and_anchor(quick_window, qapp, qtbot, field, extractor, theme):
    page = quick_window.download_page
    quick_window.theme.set_mode(theme)
    page.show_video(replace(sample_video(), extractor_key=extractor))
    # Enough rows below the compact card to exercise a genuine mid-list anchor.
    add_anchor_test_tasks(page, count=7)
    if field == 'clipEnabled':
        page.setAdvancedToggle('advancedExpanded', True)
    # Initial card reveal and delegate creation can take more than 280ms on
    # software renderers. Measure the disclosure itself from a settled frame.
    initial_panel = find_item(quick_window, 'downloadPanel')
    initial_options = find_item(quick_window, 'advancedOptionsPanel')
    qtbot.waitUntil(lambda: initial_panel.property('reveal') == 1
                    and initial_options.property('expansion') == int(field == 'clipEnabled'))
    run_frames(qapp, 80)
    item = find_item(quick_window, 'advancedOptionsToggle' if field == 'advancedExpanded' else 'clipEnabled')
    scroll_to(quick_window, item)
    run_frames(qapp, 50)
    baseline = scene_y(item)
    panel = find_item(quick_window, 'videoPanel')
    initial = quick_window.grab()
    sidebar_width = round(190 * quick_window.root.devicePixelRatio())
    sidebar = initial.copy(0, 0, sidebar_width, initial.height())
    controls = [find_item(quick_window, name) for name in ('advancedOptionsPanel','clipStart','clipEnd')]
    observations = []
    def capture():
        # grabWindow renders a real scene-graph frame, rather than only checking
        # the endpoint after a 280ms animation has finished.
        picture = quick_window.grab()
        observations.append((scene_y(item), panel.isVisible(), panel.opacity(), picture.isNull(),
                             picture.copy(0, 0, sidebar_width, picture.height()) == sidebar))
    timer = QTimer()
    timer.timeout.connect(capture)
    timer.start(5)
    try:
        for enabled in (True, False, True, False):
            # Bring the action back into view if preserving the bottom moved
            # it above the viewport; record the anchor for this mutation.
            if scene_y(item) < scene_y(find_item(quick_window, 'taskList')):
                scroll_to(quick_window, item)
                run_frames(qapp, 50)
            view = find_item(quick_window, 'taskList')
            maximum = max(0, view.property('contentHeight') - view.height())
            bottom_distance = maximum - (view.property('contentY') - view.property('originY'))
            bottom = maximum > 0 and bottom_distance <= 6
            baseline = scene_y(item)
            observations.clear()
            if field == 'advancedExpanded':
                click_item(quick_window, item)
            else:
                # UiSettingToggle's switch is at the trailing edge of its row.
                point = item.mapToScene(QPointF(item.width() - 31, item.height() / 2)).toPoint()
                QTest.mouseClick(quick_window.root, Qt.LeftButton, Qt.NoModifier, point)
            assert page.state[field] == enabled
            assert not controls[1].hasActiveFocus() and not controls[2].hasActiveFocus()
            run_frames(qapp, 240)
            assert observations
            assert all(visible and opacity == 1 and not blank and stable_sidebar
                       for y, visible, opacity, blank, stable_sidebar in observations), observations
            if bottom:
                assert abs(view.property('contentHeight') - (view.property('contentY') - view.property('originY')) - view.height() - bottom_distance) < 2
            else:
                assert all(abs(y - baseline) < 2 for y, *_ in observations), observations
    finally:
        timer.stop()
    assert observations
    assert controls == [find_item(quick_window, name) for name in ('advancedOptionsPanel','clipStart','clipEnd')]
    assert all(visible and opacity == 1 and not blank and stable_sidebar
               for y, visible, opacity, blank, stable_sidebar in observations), observations


def test_successful_result_positions_after_layout_once(quick_window, qapp):
    page = quick_window.download_page
    source = sample_video()
    page.show_video(source)
    run_frames(qapp)
    view = find_item(quick_window, 'taskList')
    scroll_to(quick_window, find_item(quick_window, 'advancedOptionsToggle'))
    run_frames(qapp, 50)
    controller = AppController.__new__(AppController)
    controller.window = quick_window
    controller.settings = SimpleNamespace(default_profile=quick_window.settings_page.current_settings().default_profile)
    controller._pending_retry = None
    controller._metadata_gate = LatestRequestGate()
    controller._start_thumbnail = lambda video: None
    stale = controller._metadata_gate.begin('old')
    token = controller._metadata_gate.begin('next')
    page.set_loading(True)
    run_frames(qapp)
    assert not page.state['panelOpen']
    controller._metadata_result(stale, replace(source, video_id='stale'))
    assert page.state['title'] == source.title
    controller._metadata_result(token, replace(source, video_id='next', title='New media'))
    page.set_loading(False)
    run_frames(qapp)
    panel = find_item(quick_window, 'videoPanel')
    assert page.state['panelOpen']
    assert abs(scene_y(panel) - scene_y(view)) < 2
    scroll_to(quick_window, find_item(quick_window, 'advancedOptionsToggle'))
    run_frames(qapp, 50)
    before = scene_y(panel)
    page.set_thumbnail('next', source.thumbnail_bytes)
    page.update(cookieAuthStatus='Updated', technical='Updated format summary')
    run_frames(qapp)
    assert abs(scene_y(panel) - before) < 2


@pytest.mark.parametrize('field', ['advancedExpanded', 'clipEnabled'])
@pytest.mark.parametrize('after_removal', [False, True])
@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('anchor_offset', [20, 150])
def test_empty_task_disclosure_has_no_instant_jump(quick_window, qapp, field, after_removal, theme, anchor_offset):
    page = quick_window.download_page
    quick_window.theme.set_mode(theme)
    page.show_video(sample_video())
    if after_removal:
        video = sample_video()
        page.add_task(DownloadRequest('last', video, video.formats[0], Path(page.state['directory']), 'last'))
    page.setAdvancedToggle('advancedExpanded', True)
    page.setAdvancedToggle('clipEnabled', True)
    run_frames(qapp)
    item = find_item(quick_window, 'advancedOptionsToggle' if field == 'advancedExpanded' else 'clipEnabled')
    scroll_to(quick_window, item, anchor_offset)
    run_frames(qapp, 60)
    view = find_item(quick_window, 'taskList')
    if after_removal:
        page.remove_task('last')
        run_frames(qapp, 500)
        assert find_item(quick_window, 'taskList').property('count') == 0
        scroll_to(quick_window, item, anchor_offset)
        run_frames(qapp, 80)
    samples = []
    def capture():
        import time
        quick_window.grab()
        samples.append(dict(at=time.perf_counter(), y=scene_y(item), height=view.property('contentHeight'),
                            contentY=view.property('contentY'), origin=view.property('originY'),
                            maximum=max(0, view.property('contentHeight') - view.height())))
    capture()
    timer = QTimer()
    timer.timeout.connect(capture)
    timer.start(8)
    try:
        click_item(quick_window, item) if field == 'advancedExpanded' else QTest.mouseClick(
            quick_window.root, Qt.LeftButton, Qt.NoModifier,
            item.mapToScene(QPointF(item.width() - 31, item.height() / 2)).toPoint())
        run_frames(qapp, 500)
    finally:
        timer.stop()
    assert not page.state[field]
    import json
    Path('artifacts/motion').mkdir(parents=True, exist_ok=True)
    Path(f'artifacts/motion/empty-{field}.json').write_text(json.dumps(samples), encoding='utf-8')
    distance = abs(samples[-1]['y'] - samples[0]['y'])
    old_offset = samples[0]['contentY'] - samples[0]['origin']
    final_offset = min(old_offset, samples[-1]['maximum'])
    expected_y = samples[0]['y'] + old_offset - final_offset
    assert abs(samples[-1]['y'] - expected_y) < 2, samples
    if distance > 2:
        assert len({round(s['y'], 1) for s in samples}) > 5, samples
        # Account for skipped scene-graph frames: OutCubic's maximum initial
        # slope is 3 * distance / duration, rather than an arbitrary px/frame.
        assert all(abs(b['y'] - a['y']) <= 3 * distance / .170 * (b['at'] - a['at'] + .017) + 5
                   for a, b in zip(samples, samples[1:])), samples
    assert 0 <= view.property('contentY') - view.property('originY') <= max(0, view.property('contentHeight') - view.height()) + 1


@pytest.mark.parametrize('count', [1, 3])
def test_short_queue_reopening_advanced_at_bottom_keeps_button_in_reach(quick_window, qapp, count):
    page = quick_window.download_page
    video = sample_video()
    page.show_video(video)
    add_anchor_test_tasks(page, count=count)
    run_frames(qapp, 420)
    view = find_item(quick_window, 'taskList')
    toggle = find_item(quick_window, 'advancedOptionsToggle')
    view.setProperty('contentY', view.property('originY') + max(0, view.property('contentHeight') - view.height()))
    run_frames(qapp, 70)
    position = toggle.mapToScene(QPointF(toggle.width() / 2, toggle.height() / 2)).toPoint()
    assert scene_y(view) < position.y() < scene_y(view) + view.height()
    for opened in (True, False):
        QTest.mouseClick(quick_window.root, Qt.LeftButton, Qt.NoModifier, position)
        run_frames(qapp, 420)
        assert page.state['advancedExpanded'] == opened
        assert abs(scene_y(toggle) + toggle.height() / 2 - position.y()) < 2


def test_short_list_avoids_a_late_clamp_on_collapse(quick_window, qapp):
    w = quick_window
    page = w.download_page
    video = sample_video()
    page.show_video(video)
    page.add_task(DownloadRequest('one', video, video.formats[0], Path(page.state['directory']), 'one'))
    run_frames(qapp, 400)
    view = find_item(w, 'taskList')
    toggle = find_item(w, 'advancedOptionsToggle')
    compact_max = max(0, view.property('contentHeight') - view.height())
    page.setAdvancedToggle('advancedExpanded', True)
    run_frames(qapp, 400)
    panel = find_item(w, 'advancedOptionsPanel')
    height = panel.height()
    excess = 70
    view.setProperty('contentY', view.property('originY') + compact_max + excess)
    run_frames(qapp, 80)
    initial = scene_y(toggle)
    assert initial >= scene_y(view)
    samples = []
    timer = QTimer()
    timer.timeout.connect(lambda: samples.append((1 - panel.height() / height, scene_y(toggle) - initial)))
    timer.start(8)
    try:
        click_item(w, toggle)
        run_frames(qapp, 450)
    finally:
        timer.stop()
    assert not page.state['advancedExpanded']
    assert any(.1 < progress < .8 for progress, _ in samples)
    # A direct end clamp leaves movement near zero for most of the animation.
    assert all(abs(delta - excess * progress) <= 4 for progress, delta in samples), samples
    assert abs(scene_y(toggle) - initial - excess) <= 2
