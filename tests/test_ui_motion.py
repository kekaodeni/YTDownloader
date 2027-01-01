"""Motion continuity through stable real Qt Quick component instances."""
from PySide6.QtCore import QTimer, QPointF
from PySide6.QtGui import QImage
import pytest
from conftest import find_item, run_frames, click_item


def test_settings_category_crossfade_keeps_both_instances_visible(quick_window, qapp):
    quick_window._select_page(3)
    run_frames(qapp)
    old = find_item(quick_window, 'settingsCategory-0')
    new = find_item(quick_window, 'settingsCategory-2')
    quick_window.settings_page.selectCategory(2)
    run_frames(qapp, 60)
    assert old.isVisible() and new.isVisible()
    run_frames(qapp, 250)
    assert not old.isVisible() and new.isVisible()
    assert old is find_item(quick_window, 'settingsCategory-0')


@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('reduced', [False, True])
def test_settings_navigation_never_has_blank_frame_and_preserves_scroll(quick_window, qapp, theme, reduced):
    quick_window.theme.set_mode(theme)
    quick_window.settings_page.setSetting('reduce_motion', reduced)
    assert quick_window.state['reduceMotion'] == reduced
    assert quick_window.motion.property('reduced') == reduced
    quick_window.root.resize(700, 560)
    quick_window._select_page(3)
    quick_window.settings_page.selectCategory(1)
    run_frames(qapp)
    first_scroll = find_item(quick_window, 'settingsScroll')
    first_scroll.setProperty('contentY', 120)
    run_frames(qapp, 80)
    offset = first_scroll.property('contentY')
    hosts = [find_item(quick_window, f'settingsHost-{n}') for n in range(6)]
    nav = find_item(quick_window, 'settingsNavigation')
    nav_position = nav.mapToScene(QPointF())
    observations = []
    timer = QTimer()

    def capture():
        # Qt's OpacityAnimator updates the scene graph during the transition
        # and writes the item opacity only at the end. Inspect rendered pixels
        # inside the category, excluding the stationary navigation and margins.
        image = quick_window.grab()
        assert not image.isNull()
        ratio = image.width() / quick_window.root.width()
        host = next(h for h in hosts if h.isEnabled())
        origin = host.mapToScene(QPointF(16, 12))
        area = image.copy(round(origin.x() * ratio), round(origin.y() * ratio),
                          round((host.width() - 32) * ratio), round((host.height() - 24) * ratio))
        sample = area.scaled(128, 96).convertToFormat(QImage.Format_Grayscale8)
        pixels = bytes(sample.constBits())
        observations.append((sum(h.isVisible() for h in hosts), max(pixels) - min(pixels), hash(pixels)))
        assert nav.mapToScene(QPointF()) == nav_position
        if reduced:
            assert all(h.property('visualOffset') == 0 for h in hosts)
    timer.timeout.connect(capture)
    timer.start(8)
    try:
        for n in (2, 3, 4, 5, 0, 1):
            quick_window.settings_page.selectCategory(n)
            run_frames(qapp, 40)
            # A transparent-black color endpoint creates a dark flash while
            # the selected secondary-navigation background is interpolating.
            nav_background = find_item(quick_window, 'settingsNavigation-selection')
            assert nav_background.property('color').alpha() == 255
            run_frames(qapp, 220)
            assert hosts[n].isEnabled()
            assert all(not h.isEnabled() for i, h in enumerate(hosts) if i != n)
        assert abs(first_scroll.property('contentY') - offset) < 1
    finally:
        timer.stop()
    assert observations
    assert all(count >= 1 and contrast > 24 for count, contrast, _ in observations)
    moving = {pixels for count, _, pixels in observations if count == 2}
    # Reduced motion keeps a short dissolve and removes spatial movement.
    assert hosts[1].property('fadeDuration') == (80 if reduced else 200)
    if not reduced:
        assert len(moving) > 2


@pytest.mark.parametrize('reduced', [False, True])
def test_main_navigation_keeps_stable_instances_and_motion_policy(quick_window, qapp, reduced):
    quick_window.settings_page.setSetting('reduce_motion', reduced)
    hosts = [find_item(quick_window, f'pageHost-{n}') for n in range(4)]
    origin = hosts[0].mapToScene(QPointF())
    for n in (1, 2, 3, 0):
        quick_window._select_page(n)
        run_frames(qapp, 60)
        outgoing, incoming = hosts[n - 1], hosts[n]
        assert incoming.mapToScene(QPointF()) == outgoing.mapToScene(QPointF()) == origin
        assert incoming.opacity() + (1 - incoming.opacity()) * outgoing.opacity() >= .90
        # OpacityAnimator commits the item value on the first sync after
        # the final render tick. Exposure and the first layout can delay it.
        assert incoming.property('fadeDuration') == (80 if reduced else 220)
        for _ in range(24):
            if incoming.opacity() == 1 and not outgoing.isVisible():
                break
            run_frames(qapp, 20)
        assert incoming.opacity() == 1 and not outgoing.isVisible()
        assert hosts[n] is find_item(quick_window, f'pageHost-{n}')


def test_popup_and_modal_use_short_fade_without_changing_focus_contract(quick_window, qapp):
    from PySide6.QtCore import QMetaObject
    quick_window._select_page(3)
    quick_window.settings_page.selectCategory(1)
    run_frames(qapp)
    combo = find_item(quick_window, 'defaultDownloadProfile')
    click_item(quick_window, combo)
    popup = find_item(quick_window, 'popup-defaultDownloadProfile')
    run_frames(qapp, 40)
    assert 0 < popup.property('opacity') < 1
    assert popup.property('scale') == 1
    origin = (popup.property('x'), popup.property('y'))
    run_frames(qapp, 180)
    assert popup.property('opacity') == 1
    assert (popup.property('x'), popup.property('y')) == origin
    assert QMetaObject.invokeMethod(popup, 'close')
    run_frames(qapp, 200)
    session = quick_window.dialogs.info('Cookie', 'Cookie')
    run_frames(qapp, 50)
    dialog = find_item(quick_window, 'dialog-info')
    assert 0 < dialog.property('opacity') < 1
    run_frames(qapp, 200)
    assert dialog.property('opacity') == 1
    session.reject()
    run_frames(qapp, 250)


def test_history_management_uses_one_stationary_action_slot(quick_window, qapp, tmp_path):
    from test_history_repository import _record
    from yt_downloader.core.models import TaskStatus

    w = quick_window
    w.history_page.set_records([_record(tmp_path, 'stable', TaskStatus.COMPLETED)])
    w._select_page(1)
    run_frames(qapp)
    title = find_item(w, 'historyTitle-stable')
    button = find_item(w, 'historyRowMore-stable')
    check = find_item(w, 'historySelect-stable')
    position = title.mapToScene(QPointF())
    width = title.width()
    slot = button.mapToScene(QPointF())
    for managing in (True, False):
        w.history_page.manage(managing)
        run_frames(qapp, 45)
        assert 0 < check.opacity() < 1
        assert abs(button.opacity() + check.opacity() - 1) < .001
        assert check.isEnabled() == managing and button.isEnabled() != managing
        assert check.mapToScene(QPointF()) == button.mapToScene(QPointF()) == slot
        assert title.mapToScene(QPointF()) == position and title.width() == width
        run_frames(qapp, 200)
        assert check.isVisible() == managing and button.isVisible() != managing
        assert title.mapToScene(QPointF()) == position and title.width() == width
