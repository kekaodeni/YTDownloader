"""Inline Cookie help stays in the account page and reuses its existing controls."""
import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames


def origin(item):
    return item.mapToScene(QPointF())


def privacy_controls(w, app):
    w.openCookieSettings()
    run_frames(app, 420)
    trigger = find_item(w, "cookiePrivacyHelp")
    details = find_item(w, "cookiePrivacyDetails")
    assert not details.isVisible() and not trigger.property("checked")
    return trigger, details


@pytest.mark.parametrize("dismiss", ["escape", "button"])
def test_privacy_is_inline_and_reuses_the_layout(quick_window, qapp, dismiss):
    w = quick_window
    w.root.resize(1200, 800)
    trigger, details = privacy_controls(w, qapp)
    profiles = find_item(w, "cookieProfiles")
    initial = origin(profiles)
    anchor = origin(trigger)
    click_item(w, trigger)
    run_frames(qapp, 310)
    assert trigger.property("checked") and trigger.hasActiveFocus()
    assert details.isVisible() and details.property("reveal") == 1
    assert not w.dialogs.sessions and origin(trigger) == anchor
    assert origin(details) == initial
    assert origin(profiles).y() == pytest.approx(initial.y() + details.height(), abs=1)
    assert profiles.isEnabled() and find_item(w, "newCookieProfile").isEnabled()
    read = find_item(w, "privacyRead")
    storage = find_item(w, "privacyStorage")
    disable = find_item(w, "privacyDisable")
    safety = find_item(w, "privacySafety")
    assert "yt-dlp" in read.property("text") and "使用 Cookie" in disable.property("text")
    assert "GitHub" in storage.property("text") and "cookies.txt" in safety.property("text")
    assert origin(safety).x() == origin(disable).x() > origin(read).x()
    assert origin(safety).y() == origin(storage).y() > origin(read).y()
    assert storage.property("role") == safety.property("role")
    if dismiss == "escape":
        QTest.keyClick(w.root, Qt.Key_Escape)
    else:
        click_item(w, trigger)
    run_frames(qapp, 300)
    assert not trigger.property("checked") and trigger.hasActiveFocus()
    assert not details.isVisible() and origin(profiles) == initial
    assert not w.dialogs.sessions and w.settings_page.state["category"] == 2


def test_privacy_narrow_window_retranslates_and_scrolls_in_page(quick_window, qapp):
    w = quick_window
    w.root.resize(500, 560)
    w.theme.set_mode("dark")
    w.settings_page.setSetting("reduce_motion", True)
    trigger, details = privacy_controls(w, qapp)
    assert w.motion.property("reduced")
    click_item(w, trigger)
    assert trigger.property("checked")
    assert details.property("reveal") == 1
    initial = find_item(w, "privacyRead").property("text")
    w.i18n.setLanguage("ru-RU")
    run_frames(qapp, 300)
    assert find_item(w, "privacyRead").property("text") != initial
    assert trigger.property("text") == w.i18n.text("settings.privacy_help")
    y = origin(details).y()
    for key in ("privacyRead", "privacyDisable", "privacyStorage", "privacySafety"):
        label = find_item(w, key)
        assert origin(label).y() > y
        assert origin(label).x() + label.width() <= w.root.width()
        assert not label.property("truncated")
        y = origin(label).y() + label.height()
    assert y < origin(find_item(w, "cookieProfiles")).y()
    scroll = find_item(w, "settingsScroll")
    QTest.keyClick(w.root, Qt.Key_End)
    run_frames(qapp, 200)
    assert scroll.property("contentY") == pytest.approx(scroll.property("contentHeight") - scroll.height(), abs=1)
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp, 120)
    assert not details.isVisible() and trigger.hasActiveFocus()
    assert scroll.property("contentY") == pytest.approx(0, abs=1)


def test_privacy_rapid_reversal_keeps_the_same_text_and_trigger(quick_window, qapp):
    w = quick_window
    trigger, details = privacy_controls(w, qapp)
    read = find_item(w, "privacyRead")
    anchor = origin(trigger)
    for _ in range(5):
        click_item(w, trigger)
        run_frames(qapp, 55)
        assert origin(trigger) == anchor and not w.dialogs.sessions
    run_frames(qapp, 300)
    assert find_item(w, "privacyRead") is read and read.isVisible()
    assert details.property("reveal") == 1
    QTest.keyClick(w.root, Qt.Key_Space)
    run_frames(qapp, 310)
    assert not details.isVisible() and trigger.hasActiveFocus()


def test_privacy_does_not_intercept_other_dialogs(quick_window, qapp):
    w = quick_window
    trigger, details = privacy_controls(w, qapp)
    trigger.forceActiveFocus()
    QTest.keyClick(w.root, Qt.Key_Space)
    run_frames(qapp, 310)
    assert details.isVisible() and not w.dialogs.sessions
    w.dialogs.info("Information", "Unrelated content")
    run_frames(qapp, 340)
    assert find_item(w, "dialogMessage").property("text") == "Unrelated content"
    assert find_item(w, "dialog-info").property("dim")
    assert find_item(w, "dialogCancel").isVisible()
    QTest.keyClick(w.root, Qt.Key_Escape)
    run_frames(qapp, 340)
    assert not w.dialogs.sessions and details.isVisible()
    assert not w.qml_warnings
