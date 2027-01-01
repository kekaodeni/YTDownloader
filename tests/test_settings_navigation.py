from PySide6.QtCore import Qt
from PySide6.QtCore import QPointF
from PySide6.QtTest import QTest
from PySide6.QtQml import QQmlEngine, QQmlExpression, QQmlProperty

from conftest import click_item, find_item, run_frames
import pytest


@pytest.mark.parametrize('mode', ['light', 'dark'])
@pytest.mark.parametrize('secondary', [False, True])
@pytest.mark.parametrize('selected', [False, True])
@pytest.mark.parametrize('reduced', [False, True])
def test_navigation_press_preserves_background_and_only_scales(quick_window, qapp, mode, secondary, selected, reduced):
    quick_window.theme.set_mode(mode)
    quick_window.settings_page.setSetting('reduce_motion', reduced)
    if secondary:
        quick_window._select_page(3)
    run_frames(qapp)
    index = 0 if selected else 1
    item = find_item(quick_window, f'{"settingsNav" if secondary else "nav"}-{index}')
    point = item.mapToScene(QPointF(item.width()/2, item.height()/2)).toPoint()
    QTest.mouseMove(quick_window.root, QPointF(5,5).toPoint())
    QTest.mouseMove(quick_window.root, point)
    run_frames(qapp, 180)
    background = item.property('background')
    color, opacity = background.property('color'), background.opacity()
    QTest.mousePress(quick_window.root, Qt.LeftButton, Qt.NoModifier, point)
    try:
        run_frames(qapp, 160)
        assert background.property('color') == color
        assert background.opacity() == pytest.approx(opacity, abs=.001)
        assert item.scale() == pytest.approx(1 if reduced else .985, abs=.001)
    finally:
        QTest.mouseRelease(quick_window.root, Qt.LeftButton, Qt.NoModifier, point)
    run_frames(qapp, 250)
    assert item.scale() == pytest.approx(1)


def test_settings_starts_with_appearance_and_has_no_selected_focus_outline(quick_window, qapp):
    quick_window._select_page(3)
    run_frames(qapp)
    assert find_item(quick_window, 'languageCombo').isVisible()
    assert not find_item(quick_window, 'defaultDownloadProfile').isVisible()
    click_item(quick_window, find_item(quick_window, 'settingsNav-4'))
    run_frames(qapp)
    assert QQmlProperty.read(find_item(quick_window, 'settingsNav-4').property('background'), 'border.width') == 0


def test_settings_has_keyboard_secondary_navigation_and_one_category(quick_window, qapp):
    quick_window._select_page(3)
    run_frames(qapp)
    page = find_item(quick_window, 'settingsPage')
    nav = find_item(quick_window, 'settingsNavigation')
    assert nav.property('count') == 6
    assert page.property('category') == 0
    assert find_item(quick_window, 'languageCombo').isVisible()
    click_item(quick_window, find_item(quick_window, 'settingsNav-3'))
    run_frames(qapp)
    assert page.property('category') == 3
    assert not find_item(quick_window, 'defaultDownloadProfile').isVisible()
    assert not find_item(quick_window, 'proxyInput').isVisible()
    quick_window.settings_page.setSetting('proxy_mode', 'custom')
    run_frames(qapp)
    assert find_item(quick_window, 'proxyInput').isVisible()
    QTest.keyClick(quick_window.root, Qt.Key_Down)
    QTest.keyClick(quick_window.root, Qt.Key_Return)
    run_frames(qapp)
    assert page.property('category') == 4
    assert find_item(quick_window, 'autoCheckUpdates').isVisible()
    assert not find_item(quick_window, 'proxyInput').isVisible()
    QTest.keyClick(quick_window.root, Qt.Key_Tab)
    run_frames(qapp, 50)
    assert not nav.hasActiveFocus()


@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('locale', ['zh-CN', 'ru-RU', 'es-ES'])
def test_settings_categories_preserve_navigation_and_wrap_rows(quick_window, qapp, qtbot, theme, locale):
    quick_window.root.resize(600, 700)
    quick_window._select_page(3)
    quick_window.theme.set_mode(theme)
    quick_window.i18n.setLanguage(locale)
    page = find_item(quick_window, 'pageHost-3')
    qtbot.waitUntil(lambda: page.opacity() == 1, timeout=2000)
    nav = find_item(quick_window, 'settingsNavigation')
    hosts = [find_item(quick_window, f'settingsHost-{i}') for i in range(6)]
    position = nav.mapToScene(QPointF())
    for category in range(6):
        quick_window.settings_page.selectCategory(category)
        # The previous category stays visible until the render thread
        # completes the crossfade and notifies the GUI thread.
        qtbot.waitUntil(
            lambda: hosts[category].opacity() == 1
            and all(not host.isVisible() for i, host in enumerate(hosts) if i != category),
            timeout=2000,
        )
        for index in range(6):
            assert find_item(quick_window, f'settingsCategory-{index}').isVisible() == (index == category)
        scroll = find_item(quick_window, 'settingsScroll')
        scroll.setProperty('contentY', max(0, scroll.property('contentHeight') - scroll.height()))
        run_frames(qapp, 80)
        # The page entrance can retain a subpixel animation tail under load.
        # Detect actual navigation movement without exact qreal equality.
        current = nav.mapToScene(QPointF())
        assert current.x() == pytest.approx(position.x(), abs=.01)
        assert current.y() == pytest.approx(position.y(), abs=.01)
        scroll.setProperty('contentY', 0)
    assert quick_window.settings_page.state['ffmpegVersion']
    assert quick_window.settings_page.state['ffmpegPath'].endswith('ffmpeg.exe')


def test_open_cookie_settings_selects_cookie_category(quick_window, qapp):
    quick_window.openCookieSettings()
    run_frames(qapp)
    assert quick_window.settings_page.state['category'] == 2
    assert find_item(quick_window, 'cookieProfiles').isVisible()


@pytest.mark.parametrize('reduced', [False, True])
def test_main_and_settings_share_sliding_selected_surface(quick_window, qapp, reduced):
    quick_window.settings_page.setSetting('reduce_motion', reduced)
    main = find_item(quick_window, 'mainNavigation-selection')
    quick_window._select_page(1)
    row = find_item(quick_window, 'nav-1')
    destination = row.y()
    assert destination > 0
    run_frames(qapp, 60)
    if reduced:
        assert main.y() == destination
    else:
        assert 0 < main.y() < destination
        run_frames(qapp, 240)
    assert main.y() == destination and main.height() == row.height()
    quick_window._select_page(3)
    run_frames(qapp)
    selected = find_item(quick_window, 'settingsNavigation-selection')
    quick_window.settings_page.selectCategory(4)
    target = find_item(quick_window, 'settingsNav-4').x() + 10
    run_frames(qapp, 60)
    assert selected.x() == target if reduced else 0 < selected.x() < target
    run_frames(qapp, 300)
    assert selected.x() == target
    assert selected.property('color').name() == quick_window.theme.state['accent'].lower()
    assert selected.height() == 3
    assert QQmlProperty.read(selected, 'border.width') == 0
    # Each Repeater creates its own QML subclass of the shared UiNavItem.
    main_type = find_item(quick_window, 'nav-0').metaObject().superClass().className()
    tab_type = find_item(quick_window, 'settingsNav-0').metaObject().superClass().className()
    assert main_type == tab_type and tab_type.startswith('UiNavItem')


def test_navigation_only_repeats_a_hidden_or_truncated_name(quick_window, qapp):
    w = quick_window
    w._select_page(2)
    w.toolbox_page.selectCategory(1)

    def attached(item, name):
        value, undefined = QQmlExpression(QQmlEngine.contextForObject(item.property("background")), item, name).evaluate()
        assert not undefined
        return value

    for width in (1200, 600, 1200):
        w.root.resize(width, 800)
        run_frames(qapp, 320)
        for key in ('nav-0', 'nav-1', 'nav-2', 'nav-3', 'toolboxNav-0', 'toolboxNav-1'):
            item = find_item(w, key)
            label = item.property('text')
            assert label and attached(item, 'Accessible.name') == label
            assert item.property('hint') == (label if item.property('compact') else '')
        cover = find_item(w, 'toolboxNav-0')
        QTest.mouseMove(w.root, cover.mapToScene(cover.boundingRect().center()).toPoint())
        run_frames(qapp, 940)
        assert cover.property('hovered')
        assert attached(cover, 'ToolTip.visible') == cover.property('compact')
    w._select_page(3)
    run_frames(qapp)
    for i in range(6):
        assert not find_item(w, f'settingsNav-{i}').property('hint')
    long_item = find_item(w, 'nav-0')
    long_label = 'Very long navigation label ' * 5
    long_item.setProperty('text', long_label)
    run_frames(qapp)
    assert long_item.property('hint') == long_label


def test_settings_tabs_use_available_padding_and_follow_card_edges(quick_window, qapp):
    w = quick_window
    w.settings_page.setSetting("reduce_motion", True)
    w.openCookieSettings()
    nav = find_item(w, "settingsNavigation")
    tabs = [find_item(w, f"settingsNav-{i}") for i in range(6)]
    card = find_item(w, "cookieProfiles")
    feedback = find_item(w, "saveFeedback")
    for width in (1550, 1000, 500):
        w.root.resize(width, 800)
        w.settings_page.selectCategory(2)
        run_frames(qapp, 220)
        assert nav.mapToScene(QPointF()).x() == pytest.approx(card.mapToScene(QPointF()).x(), abs=1)
        assert nav.width() == pytest.approx(card.width(), abs=1)
        assert feedback.mapToScene(QPointF(feedback.width(), 0)).x() == pytest.approx(
            card.mapToScene(QPointF(card.width(), 0)).x(), abs=1)
        assert nav.property("compact") == (width == 500)
        if width == 500:
            continue
        initial = [tab.x() for tab in tabs]
        for index in range(6):
            w.settings_page.selectCategory(index)
            run_frames(qapp, 60)
            assert [tab.x() for tab in tabs] == initial
            assert tabs[-1].x() + tabs[-1].width() <= nav.width()
            assert not any(tab.property("hint") for tab in tabs)
    assert not w.qml_warnings
