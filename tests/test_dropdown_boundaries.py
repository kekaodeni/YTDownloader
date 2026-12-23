"""Native Qt Quick events exercise the shared dropdown, including non-language use."""
import pytest
from PySide6.QtCore import QPointF, QTimer, QMetaObject, Q_ARG, Qt
from PySide6.QtTest import QTest
from conftest import find_item, click_item, run_frames
from test_quick_scroll import wheel
from test_language_selector import language_wheel
from yt_downloader.services.media_metadata import resolve_metadata


def prepare_dropdown(window, app, name):
    if name == 'collectionQualityCombo':
        window.download_page.show_video(resolve_metadata(dict(_type='playlist', extractor_key='Youtube',
            entries=[dict(id='new', title='New', url='https://youtu.be/new', ie_key='Youtube')]),
            'https://www.youtube.com/playlist?list=list'))
        window._select_page(0)
    elif name in ('formatCombo', 'modeCombo'):
        import json
        from pathlib import Path
        raw = json.loads(Path('tests/fixtures/bilibili_embedded_replay.json').read_text('utf-8'))
        raw = dict(raw['entries'][0], _type='video')
        window.download_page.show_video(resolve_metadata(raw, 'https://www.bilibili.com/video/BV1TiGg6kErJ/'))
        window._select_page(0)
    else:
        window._select_page(3)
    run_frames(app)
    combo = find_item(window, name)
    click_item(window, combo)
    run_frames(app, 180)
    return combo, find_item(window, 'popup-' + name), find_item(window, 'options-' + name)


@pytest.mark.parametrize('name', ['collectionQualityCombo', 'formatCombo', 'languageCombo', 'themeCombo'])
@pytest.mark.parametrize('edge', ['top', 'bottom'])
@pytest.mark.parametrize('reduced', [False, True])
def test_shared_dropdown_boundary_behavior(quick_window, qapp, name, edge, reduced):
    quick_window.settings_page.setSetting('reduce_motion', reduced)
    combo, popup, view = prepare_dropdown(quick_window, qapp, name)
    bar = next(x for x in view.childItems() if x.inherits('QQuickScrollBar'))
    top = view.property('originY')
    bottom = top + max(0, view.property('contentHeight') - view.height())
    position = top if edge == 'top' else bottom
    view.setProperty('contentY', position)
    run_frames(qapp, 180)
    def geometry():
        return (popup.property('x'), popup.property('y'), popup.property('width'), popup.property('height'),
                bar.x(), bar.y(), bar.width(), bar.height(), bar.property('size'), bar.property('position'),
                combo.property('model'), combo.property('currentIndex'))
    baseline = geometry()
    observations, sent = [], []
    direction = 1 if edge == 'top' else -1
    inertia = []
    timer = QTimer()
    timer.timeout.connect(lambda: inertia.append(view.property('contentY')))
    timer.start(4)
    try:
        assert QMetaObject.invokeMethod(view, 'flick', Q_ARG(float, 0.), Q_ARG(float, direction*2200.))
        run_frames(qapp, 400)
    finally:
        timer.stop()
    assert all(top-.01 <= y <= bottom+.01 for y in inertia)
    def tick():
        # A rendered Qt Quick frame can occupy a whole 16 ms event-loop tick.
        # Deliver a real rapid burst without assuming 250 timer ticks/second.
        for _ in range(min(4, 20 - len(sent))):
            before = view.property('elasticOffset')
            wheel(quick_window, view, angle=direction*120)
            sent.append((before, view.property('elasticOffset')))
        observations.append((view.property('contentY'), view.property('elasticOffset'), geometry()))
    timer = QTimer()
    timer.timeout.connect(tick)
    # Request precision; rendering can still coalesce callbacks.
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    timer.start(4)
    try:
        run_frames(qapp, 270)
    finally:
        timer.stop()
    assert len(sent) == 20
    assert all(before == after for before, after in sent)  # Events never assign/restart displacement.
    assert all(abs(y-position) < .01 and abs(offset) <= (0 if reduced else 4.01)
               and g == baseline for y, offset, g in observations)
    assert view.property('elasticOffset') == 0
    if not reduced:
        assert max(abs(o[1]) for o in observations) > 3
    assert QMetaObject.invokeMethod(view, 'flick', Q_ARG(float, 0.), Q_ARG(float, direction*2200.))
    run_frames(qapp, 300)
    assert view.property('contentY') == pytest.approx(position, abs=.01)
    assert abs(view.property('verticalOvershoot')) < .01
    if bottom > top:
        language_wheel(quick_window, view, pixels=-direction*24, native=True)
        run_frames(qapp, 180)
        assert top <= view.property('contentY') <= bottom
        assert abs(view.property('contentY') - position) > 0
    QTest.keyClick(quick_window.root, Qt.Key_Escape)


@pytest.mark.parametrize('name', ['modeCombo', 'formatCombo', 'collectionQualityCombo',
                                  'languageCombo', 'themeCombo'])
def test_dropdown_highlight_has_symmetric_insets(quick_window, qapp, name):
    from PySide6.QtQml import QQmlProperty

    combo, popup, view = prepare_dropdown(quick_window, qapp, name)
    run_frames(qapp, 180)
    bar = next(x for x in view.childItems() if x.inherits('QQuickScrollBar'))
    index = combo.property('currentIndex')
    row = find_item(quick_window, f'{name}-option-{index}')
    background = QQmlProperty.read(row, 'background')
    left = background.mapToItem(view, QPointF()).x() + popup.property('leftPadding')
    right = popup.property('width') - left - background.width()
    assert left == pytest.approx(right, abs=0.1)
    assert row.width() == pytest.approx(view.width())
    if bar.isVisible():
        assert row.width() - row.property('rightPadding') <= bar.x()
    else:
        assert row.property('rightPadding') == row.property('leftPadding')


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_scrollbar_drag_does_not_resize_or_select_option(quick_window, qapp, theme):
    quick_window.theme.set_mode(theme)
    combo, popup, view = prepare_dropdown(quick_window, qapp, 'languageCombo')
    run_frames(qapp, 300)
    bar = next(x for x in view.childItems() if x.inherits('QQuickScrollBar'))
    index = combo.property('currentIndex')
    row = find_item(quick_window, f'languageCombo-option-{index}')
    geometry = (row.width(), row.property('rightPadding'))
    initial_y = view.property('contentY')
    start = bar.mapToScene(QPointF(bar.width()/2, 18)).toPoint()
    QTest.mouseMove(quick_window.root, start)
    run_frames(qapp, 180)
    assert (row.width(), row.property('rightPadding')) == geometry
    QTest.mousePress(quick_window.root, Qt.LeftButton, Qt.NoModifier, start)
    end = start + QPointF(0, 80).toPoint()
    try:
        run_frames(qapp, 100)
        assert bar.property('pressed')
        assert (row.width(), row.property('rightPadding')) == geometry
        QTest.mouseMove(quick_window.root, end)
        run_frames(qapp, 100)
    finally:
        QTest.mouseRelease(quick_window.root, Qt.LeftButton, Qt.NoModifier, end)
    run_frames(qapp, 200)
    assert view.property('contentY') > initial_y
    assert popup.property('opened') and combo.property('currentIndex') == index


def test_keyboard_preview_only_draws_one_highlight_while_preserving_check(quick_window, qapp):
    w = quick_window
    combo, popup, _ = prepare_dropdown(w, qapp, 'themeCombo')
    initial = combo.property('currentIndex')
    QTest.keyClick(w.root, Qt.Key_Down if initial == 0 else Qt.Key_Up)
    run_frames(qapp, 240)
    preview = combo.property('highlightedIndex')
    assert preview >= 0 and preview != initial
    selected = find_item(w, f'themeCombo-option-{initial}')
    hovering = find_item(w, f'themeCombo-option-{preview}')
    assert selected.property('selectedOption') and not hovering.property('selectedOption')
    blue = w.theme.state['selection'].lower()
    assert hovering.property('background').property('color').name() == blue
    assert selected.property('background').property('color').name() != blue
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp)
    assert not popup.property('visible') and combo.property('currentIndex') == initial
