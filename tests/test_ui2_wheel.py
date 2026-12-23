"""Exercise the real Qt input path without waiting between burst events."""
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
import pytest

from conftest import run_frames, find_item


def wheel(app, root, item, angle, pixels=0):
    pos = item.mapToScene(QPointF(32, 56))
    event = QWheelEvent(pos, root.mapToGlobal(pos.toPoint()), QPoint(0, pixels), QPoint(0, angle),
                        Qt.NoButton, Qt.NoModifier, Qt.ScrollUpdate if pixels else Qt.NoScrollPhase, False)
    app.sendEvent(root, event)


@pytest.mark.parametrize('count,angle,reduced', [(1,120,False),(5,120,False),(10,120,False),
                                                 (1,1200,False),(40,30,False),(10,120,True)])
def test_burst(quick_window, qapp, count, angle, reduced):
    w = quick_window
    w.settings_page.setSetting('reduce_motion', reduced)
    w._select_page(3)
    w.settings_page.selectCategory(1)
    w.root.resize(600, 560)
    run_frames(qapp, 300)
    view = find_item(w, 'settingsScroll')
    view.setProperty('contentHeight', 4000)
    view.setProperty('contentY', 0)
    for _ in range(count):
        wheel(qapp, w.root, view, -angle)
    if not reduced:
        run_frames(qapp, 195)
    expected = count * angle * 88 / 120
    assert view.property('contentY') == pytest.approx(expected, abs=2)
    wheel(qapp, w.root, view, 0, 17)
    assert view.property('contentY') == pytest.approx(expected - 17, abs=2)
    wheel(qapp, w.root, view, -1200)
    run_frames(qapp, 50)
    before = view.property('contentY')
    wheel(qapp, w.root, view, 120)
    run_frames(qapp, 190)
    assert view.property('contentY') == pytest.approx(before - 88, abs=2)


def test_collection_hands_only_excess_to_page(quick_window, qapp):
    from yt_downloader.services.media_metadata import resolve_metadata

    w = quick_window
    w.set_reduce_motion(True)
    w.root.resize(860, 720)
    entries = [{'title': str(i), 'url': f'https://example.org/{i}'} for i in range(32)]
    w.download_page.show_video(resolve_metadata(
        {'_type': 'playlist', 'title': 'Set', 'entries': entries}, 'https://example.org/list'))
    w.download_page.setAdvancedToggle('advancedExpanded', True)
    run_frames(qapp)
    outer = find_item(w, 'taskList')
    inner = find_item(w, 'collectionItems')
    outer.setProperty('contentY', outer.property('contentY') + inner.mapToItem(outer, QPointF()).y() - 20)
    run_frames(qapp, 80)
    end = inner.property('originY') + inner.property('contentHeight') - inner.height()
    inner.setProperty('contentY', end - 116)
    run_frames(qapp, 80)
    before = outer.property('contentY')
    wheel(qapp, w.root, inner, -120)
    assert inner.property('contentY') == pytest.approx(end - 28, abs=1)
    assert outer.property('contentY') == pytest.approx(before, abs=1)
    wheel(qapp, w.root, inner, -120)
    assert inner.property('contentY') == pytest.approx(end, abs=1)
    assert outer.property('contentY') == pytest.approx(before + 60, abs=1)


def test_inline_result_survives_navigation_and_esc_closes_popup_first(quick_window, qapp):
    from PySide6.QtTest import QTest
    from scripts.verify_quick_ui import sample_video
    from conftest import click_item

    w = quick_window
    page = w.download_page
    page.show_video(sample_video())
    page.setField('filename', 'untouched')
    run_frames(qapp, 360)
    button = find_item(w, 'downloadButton')
    view = find_item(w, 'taskList')
    assert button.mapToItem(view, QPointF(0, button.height())).y() <= view.height()
    for target in [3, 2, 1, 0]:
        w._select_page(target)
        run_frames(qapp, 34)
    run_frames(qapp)
    assert page.state['panelOpen'] and page.state['filename'] == 'untouched'
    click_item(w, find_item(w, 'modeCombo'))
    run_frames(qapp, 200)
    popup = find_item(w, 'popup-modeCombo')
    assert popup.property('opened')
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp)
    assert not popup.property('opened') and page.state['panelOpen']
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp)
    assert not page.state['panelOpen'] and find_item(w, 'reopenResult').hasActiveFocus()
