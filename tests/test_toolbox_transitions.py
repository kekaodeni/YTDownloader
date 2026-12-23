"""Visual regressions on the toolbox and the settings pages."""
import pytest
from PySide6.QtCore import QPointF, QTimer
from PySide6.QtTest import QTest
from PySide6.QtQml import QQmlExpression

from conftest import click_item, find_item, run_frames
from yt_downloader.core.models import CookieProfile


def position(item):
    return item.mapToScene(QPointF())


@pytest.mark.parametrize("reduced", [False, True])
def test_toolbox_uses_one_opaque_heading_during_normal_and_interrupted_switches(quick_window, qapp, reduced):
    w = quick_window
    w.set_reduce_motion(reduced)
    w._select_page(2)
    w.toolbox_page.selectCategory(1)
    w.toolbox_page.set_url("https://example.org/watch")
    run_frames(qapp)
    title = find_item(w, "toolboxNav-0")
    assert title.property("text") == w.i18n.text("toolbox.media")
    loader = find_item(w, "browserCompanionLoader")
    assert not loader.property("active")
    click_item(w, find_item(w, "toolboxNav-1"))
    browser = find_item(w, "browserCompanionPanel")
    media_page = find_item(w, "toolboxScroll")
    stage = find_item(w, "toolboxStage")
    field = find_item(w, "toolbox-urlInput")
    geometry = []
    field_colors = []
    samples = []
    coverage = []
    timer = QTimer()
    keys = ("toolbox.media", "toolbox.media", "browser.title")

    def sample():
        alpha = 1.0
        item = title
        while item is not None and item != stage:
            alpha *= item.opacity()
            item = item.parentItem()
        expected = w.i18n.text(keys[0])
        samples.append((title.isVisible(), alpha, title.property("text"), expected))
        coverage.append((media_page.opacity(), loader.opacity()))
        geometry.append((position(title).y(), position(field).y()))
        if media_page.isVisible():
            field_colors.append(field.property("background").property("color").name())
    timer.timeout.connect(sample)
    timer.start(10)
    try:
        for target in (2, 1, 0, 1, 2, 1):
            if target == 2 or w.toolbox_page.state["category"] == 2:
                click_item(w, find_item(w, f"toolboxNav-{int(target == 2)}"))
            else:
                click_item(w, find_item(w, f"toolboxMode-{target}"))
            sample()
            run_frames(qapp, 320)
            assert browser.isVisible() == (target == 2)
            assert title.isVisible() and title.property("text") == w.i18n.text(keys[0])
            assert browser.isEnabled() == (target == 2)
        for target in (2, 0, 2, 1):
            w.toolbox_page.selectCategory(target)
            run_frames(qapp, 45)
        run_frames(qapp)
    finally:
        timer.stop()
    assert all(visible and alpha == 1 and text == expected for visible, alpha, text, expected in samples)
    for column in zip(*geometry):
        assert max(column) - min(column) < .1, sorted(set(column))
    assert len(set(field_colors)) == 1
    assert all(left == 1 for left, right in coverage if right < 1)
    assert stage.opacity() == 1
    if not reduced:
        assert any(left > .05 and right > .05 for left, right in coverage)
    assert {text for _, _, text, _ in samples} == {w.i18n.text(keys[0])}
    assert title.isVisible() and title.isEnabled()
    assert w.toolbox_page.state['url'] == "https://example.org/watch"
    assert browser is find_item(w, "browserCompanionPanel")


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_input_focus_outlines_do_not_move_the_fields(quick_window, qapp, mode):
    w = quick_window
    w.theme.set_mode(mode)
    run_frames(qapp)
    for key, other in (("urlInput", "parseButton"), ("toolbox-urlInput", "toolbox-parseButton"),
                       ("defaultDirectory", "newDownloadProfile")):
        if key == "toolbox-urlInput":
            w._select_page(2)
            w.toolbox_page.selectCategory(1)
        elif key == "defaultDirectory":
            w._select_page(3)
            w.settings_page.selectCategory(1)
        run_frames(qapp, 380)
        field = find_item(w, key)
        sibling = find_item(w, other)
        sibling.forceActiveFocus()
        run_frames(qapp, 180)
        bounds = position(field), field.width(), field.height()
        bg = field.property("background")
        border = QQmlExpression(w.engine.rootContext(), bg, "border.color.toString()")
        normal, undefined = border.evaluate()
        assert not undefined and normal != w.theme.state["accent"].lower()
        click_item(w, field)
        run_frames(qapp, 220)
        assert field.hasActiveFocus()
        assert border.evaluate()[0] == w.theme.state["accent"].lower()
        assert QQmlExpression(w.engine.rootContext(), bg, "border.width").evaluate()[0] == 1
        assert bounds == (position(field), field.width(), field.height())
        sibling.forceActiveFocus()
        run_frames(qapp, 200)
        assert not field.hasActiveFocus()
        assert border.evaluate()[0] != w.theme.state["accent"].lower()
    assert not w.qml_warnings


def test_cookie_profiles_share_source_column_and_compact_actions(quick_window, qapp):
    w = quick_window
    w.root.resize(1200, 800)
    w.openCookieSettings()
    w.cookies.set_profiles((
        CookieProfile("a", "A", "browser", browser="firefox", domain_hint="a.test"),
        CookieProfile("b", "Long profile name", "browser", browser="chrome", domain_hint="a-longer-domain.example.org"),
    ))
    run_frames(qapp)
    first, second = (find_item(w, "cookieSource-" + key) for key in ("a", "b"))
    assert first.isVisible() and second.isVisible()
    assert position(first).x() == pytest.approx(position(second).x(), abs=1)
    for width in (1200, 500):
        w.root.resize(width, 800)
        run_frames(qapp)
        assert first.isVisible() == (width == 1200)
        edit = find_item(w, "cookieEdit-b")
        delete = find_item(w, "cookieDelete-b")
        assert position(delete).x() - position(edit).x() - edit.width() == pytest.approx(8, abs=1)
        assert delete.width() == edit.width() and delete.height() == edit.height()
        assert bool(delete.property("text")) == bool(edit.property("text")) == (width == 1200)
        assert delete.width() - delete.property("leftPadding") - delete.property("rightPadding") >= 18
        assert position(delete).x() + delete.width() < width
        assert w.i18n.text("common.delete") in delete.property("hint")
    assert not w.qml_warnings


@pytest.mark.parametrize("width,locale", [(1200, "zh-CN"), (500, "zh-CN"), (500, "ru-RU")])
def test_browser_commands_and_profile_actions_align(quick_window, qapp, width, locale):
    w = quick_window
    w.root.resize(width, 800)
    w.i18n.setLanguage(locale)
    w._select_page(3)
    w.settings_page.selectCategory(1)
    w.settings_page.update(customProfiles=[dict(id="demo", name="1", summary="1080p · H.264")])
    run_frames(qapp)
    edit, delete = (find_item(w, name + "Profile-demo") for name in ("edit", "delete"))
    row = find_item(w, "customProfile-demo")
    assert position(edit).y() == pytest.approx(position(delete).y())
    assert edit.width() == delete.width() and edit.height() == delete.height()
    assert position(delete).x() - position(edit).x() - edit.width() == pytest.approx(8, abs=1)
    assert position(delete).x() + delete.width() == pytest.approx(position(row).x() + row.width(), abs=1)
    w._select_page(2)
    w.toolbox_page.selectCategory(2)
    run_frames(qapp, 360)
    for browser in ("chrome", "edge", "firefox"):
        click_item(w, find_item(w, "browser-select-" + browser))
        run_frames(qapp, 100)
        buttons = [find_item(w, "browser-" + key + "-" + browser)
                   for key in ("install", "test")]
        for button in buttons:
            assert button.isVisible()
            assert button.width() == pytest.approx(buttons[0].width(), abs=1)
            assert position(button).x() == pytest.approx(position(buttons[0]).x(), abs=1)
            assert position(button).x() + button.width() <= width
        address, folder, copy_url, copy_folder, open_folder = [
            find_item(w, "browser-" + key + "-" + browser)
            for key in ("address-strip", "folder-strip", "copy-address", "copy-folder", "folder")]
        assert position(address).x() == pytest.approx(position(folder).x(), abs=1)
        assert address.width() == pytest.approx(folder.width(), abs=1)
        assert position(copy_url).x() == pytest.approx(position(copy_folder).x(), abs=1)
        assert position(open_folder).x() + open_folder.width() <= position(copy_folder).x() + .1
        assert position(address).y() + address.height() < position(folder).y()
        assert position(folder).y() + folder.height() < position(buttons[1]).y()
        for control in (copy_url, copy_folder, open_folder):
            assert control.isVisible() and position(control).x() + control.width() <= width
        field = find_item(w, "browser-address-" + browser)
        assert field.property("readOnly") and field.property("selectByMouse")
        if qapp.platformName() == "offscreen":
            click_item(w, copy_url)
            assert qapp.clipboard().text() == field.property("text") == address.property("path")
            click_item(w, copy_folder)
            assert qapp.clipboard().text() == folder.property("path")
            qapp.clipboard().clear()
        status = find_item(w, "browser-status-" + browser)
        if status.isVisible():
            assert status.width() > 60


def test_about_icon_decodes_at_display_resolution(quick_window, qapp):
    w = quick_window
    w._select_page(3)
    w.settings_page.selectCategory(4)
    run_frames(qapp)
    icon = find_item(w, "aboutAppIcon")
    size = icon.property("sourceSize")
    assert icon.isVisible() and icon.width() == icon.height() == 54
    assert size.width() == size.height()
    assert size.width() == pytest.approx(icon.width() * w.root.devicePixelRatio(), abs=1)
    assert icon.property("smooth")


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_browser_hover_never_interpolates_through_black(quick_window, qapp, mode):
    w = quick_window
    w.theme.set_mode(mode)
    w._select_page(2)
    w.toolbox_page.selectCategory(2)
    run_frames(qapp, 390)
    for prefix in ("browser-select-", "guide-browser-"):
        if prefix == "guide-browser-":
            click_item(w, find_item(w, "browser-install-guide"))
            run_frames(qapp, 300)
        tabs = [find_item(w, prefix + key) for key in ("chrome", "edge", "firefox")]
        colors = []
        def sample():
            colors.extend(tab.property("background").property("color") for tab in tabs)
        timer = QTimer()
        timer.timeout.connect(sample)
        timer.start(8)
        try:
            for tab in (tabs[2], tabs[1], tabs[0], tabs[2]):
                QTest.mouseMove(w.root, tab.mapToScene(tab.boundingRect().center()).toPoint())
                run_frames(qapp, 58)
                click_item(w, tab)
                run_frames(qapp, 145)
                assert tab.property("selected")
        finally:
            timer.stop()
        assert colors and all(color.alpha() == 255 for color in colors)
        if mode == "light":
            assert min(color.lightness() for color in colors) >= 220
    assert not w.qml_warnings


def test_narrow_translated_heading_keeps_guide_accessible(quick_window, qapp):
    w = quick_window
    w.root.resize(500, 800)
    w.i18n.setLanguage("es-ES")
    w._select_page(2)
    w.toolbox_page.selectCategory(1)
    run_frames(qapp, 440)
    title = find_item(w, "toolboxNav-0")
    field = find_item(w, "toolbox-urlInput")
    y = position(field).y()
    w.toolbox_page.selectCategory(2)
    run_frames(qapp, 360)
    assert title.isVisible() and find_item(w, "toolboxNav-1").property("selected")
    assert position(field).y() == pytest.approx(y, abs=.1)
    entry = find_item(w, "browser-install-guide")
    assert entry.isVisible() and entry.isEnabled()
    assert position(title).x() + find_item(w, "toolboxNavigation").width() < position(entry).x()
    click_item(w, entry)
    run_frames(qapp)
    assert w.browser_companion._guide is not None
