"""Download feedback belongs below the URL, separate from the page title."""
from dataclasses import replace

from PySide6.QtCore import QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from test_unified_cookie_auth import profile
from yt_downloader.core.models import AuthState, ParseState
from yt_downloader.services.media_metadata import resolve_metadata


ADDRESS = 'https://www.bilibili.com/video/BV1demo00001/?vd_source=' + 'a' * 32


def _left(item):
    return item.mapToScene(QPointF()).x()


def _top(item):
    return item.mapToScene(QPointF()).y()


def _bounds(item):
    return QRectF(_left(item), _top(item), item.width(), item.height())


def test_clipboard_hint_retires_on_paste_without_changing_the_address(quick_window, qapp):
    w = quick_window
    page = w.download_page
    page.set_cookie_state((profile('bilibili.com'),))
    page.setCookieEnabled(True)
    field = find_item(w, 'urlInput')
    hint = find_item(w, 'parseStatus')
    auth = find_item(w, 'cookieAuthStatus')
    queue = find_item(w, 'taskList')
    parsed = []
    page.parse_requested.connect(parsed.append)
    for width, address in [(1200, ADDRESS), (500, ADDRESS + '&extra=' + '9' * 4096)]:
        w.root.resize(width, 700)
        page.set_url('')
        page.setCookieEnabled(False)
        run_frames(qapp, 100)
        queue_top = _top(queue)
        page.set_clipboard_hint(address)
        page.setCookieEnabled(True)
        field.forceActiveFocus()
        run_frames(qapp, 100)
        assert hint.isVisible() and hint.property('lineCount') == 1
        assert abs(_top(queue) - queue_top) <= 1
        if qapp.platformName() == 'offscreen':
            # Exercise Ctrl+V only on Qt's isolated clipboard.
            qapp.clipboard().setText(address)
            try:
                QTest.keyClick(w.root, Qt.Key_V, Qt.ControlModifier)
            finally:
                qapp.clipboard().clear()
        else:
            field.insert(0, address)
        run_frames(qapp, 100)
        assert field.property('text') == page.state['url'] == address
        assert not hint.isVisible() and not page.state['clipboardHint']
        assert auth.isVisible() and auth.width() > 0 and auth.property('lineCount') == 1
        assert not auth.property('truncated')
        assert abs(_top(queue) - queue_top) <= 1
        toggle = find_item(w, 'useCookieSwitch')
        toggle.forceActiveFocus()
        run_frames(qapp, 80)
        if width == 500:
            assert field.property("abbreviated")
            assert field.property("abbreviationMode") == Qt.TextElideMode.ElideRight.value
        assert field.property('text') == address
        page.requestParse()
        assert parsed[-1] == address
        page.set_parse_state(ParseState.CANCELLED)
        page.set_url('')
        assert not page.state['clipboardHint']


def test_cookie_and_progress_stay_in_place_during_parse(quick_window, qapp, tmp_path):
    w = quick_window
    page = w.download_page
    video = replace(_request(tmp_path).video, url='https://www.youtube.com/watch?v=demo1234567',
                    cookie_used=True, auth_state=AuthState.UNKNOWN)
    page.set_cookie_state((profile('youtube.com'),))
    page.setCookieEnabled(True)
    auth, status, toggle, field = (find_item(w, key) for key in (
        'cookieAuthStatus', 'parseStatus', 'useCookieSwitch', 'urlInput'))
    for width in (1200, 500, 900):
        w.root.resize(width, 740)
        page.set_url('')
        page.set_url(video.url)
        run_frames(qapp, 140)
        anchor = _bounds(auth)
        surface = _bounds(find_item(w, 'linkSurface'))
        settings = _bounds(find_item(w, 'cookieManagementButton'))
        assert surface.contains(anchor)
        assert 0 < anchor.left() - settings.right() <= 12
        assert abs(anchor.center().y() - _bounds(toggle).center().y()) <= 1
        icon = find_item(w, 'authIndicator')
        assert icon.isVisible() and icon.property('name') != 'verified'
        icon_position = _bounds(icon)
        controls = _bounds(toggle), _bounds(field)
        assert auth.isVisible() and not auth.property('truncated')
        assert anchor.top() > _bounds(field).bottom()
        assert _bounds(find_item(w, 'downloadTitle')).bottom() < _bounds(field).top()
        queue_top = _top(find_item(w, 'taskList'))
        page.requestParse()
        for state in (ParseState.RUNNING, ParseState.SLOW, ParseState.SUCCEEDED):
            if state == ParseState.SUCCEEDED:
                page.show_video(video)
            page.set_parse_state(state)
            run_frames(qapp, 140)
            assert auth.isVisible() and _bounds(auth) == anchor
            assert icon.isVisible() and _bounds(icon) == icon_position
            assert not auth.property('truncated')
            assert (_bounds(toggle), _bounds(field)) == controls
            assert _top(find_item(w, 'taskList')) == queue_top
            assert status.isVisible() == (state != ParseState.SUCCEEDED)
            if status.isVisible():
                assert surface.contains(_bounds(status))
                assert 0 < _bounds(status).left() - anchor.right() <= 12
                assert abs(_bounds(status).center().y() - anchor.center().y()) <= 1
                assert status.property('lineCount') == 1
                assert 8 <= surface.right() - _bounds(status).right() <= 20
                assert _bounds(status).top() > _bounds(field).bottom()
                if width == 1200 or state == ParseState.RUNNING:
                    assert not status.property('truncated')
        assert icon.property('name') != 'verified'
        page._show_auth_state(AuthState.VALID, cookie_used=True, parse_succeeded=True)
        run_frames(qapp, 140)
        assert icon.property('name') == 'verified'
        assert auth.property('text') == page.state['cookieSummary']
        assert auth.property('detail') == page.state['cookieAuthStatus']
        assert _bounds(auth) == anchor and _bounds(icon) == icon_position
        page._show_auth_state(AuthState.INVALID, cookie_used=True, parse_succeeded=True)
        run_frames(qapp, 140)
        # Only the unused space after the label is reclaimed for recovery.
        failed = _bounds(auth)
        assert failed.topLeft() == anchor.topLeft() and failed.height() == anchor.height()
        assert not auth.property('truncated') and failed.width() <= anchor.width()
        assert _bounds(icon) == icon_position and _bounds(field) == controls[1]
        message = find_item(w, 'cookieAuthWarning')
        assert w.root.findChild(QObject, 'cookieRecoveryButton') is None
        card = _bounds(find_item(w, 'linkSurface'))
        assert message.isVisible() and card.contains(_bounds(message))
        assert _bounds(find_item(w, 'cookieManagementButton')) == settings
        assert message.property('detail') == page.state['cookieAuthWarning']
        assert not failed.intersects(_bounds(message))
        if width == 1200:
            assert card == surface
            assert abs(_bounds(message).center().y() - anchor.center().y()) <= 1
            assert 0 < _left(message) - failed.right() <= 20
        elif width == 500:
            assert _top(message) >= failed.bottom()
            assert abs(_left(message) - _left(toggle)) <= 1


def test_expired_session_explains_only_confirmed_guest_access(quick_window, qapp):
    w = quick_window
    w.root.resize(1200, 800)
    p = w.download_page
    p.set_cookie_state((profile('bilibili.com'),))
    p.setCookieEnabled(True)
    p.set_url(ADDRESS)
    p._show_auth_state(AuthState.INVALID, cookie_used=True, parse_succeeded=True)
    run_frames(qapp)
    hint = find_item(w, 'cookieAuthWarning')
    auth = find_item(w, 'cookieAuthStatus')
    action = find_item(w, 'cookieManagementButton')
    assert w.root.findChild(QObject, 'cookieRecoveryButton') is None
    assert '按游客权限解析' in hint.property('text')
    for theme in ('light', 'dark'):
        w.theme.set_mode(theme)
        run_frames(qapp, 360)
        assert hint.isVisible() and auth.isVisible()
        assert hint.property('color') == auth.property('color')
        assert hint.property('color').name().lower() == w.theme.state['danger'].lower()
        assert abs(_bounds(hint).center().y() - _bounds(auth).center().y()) <= 1
        assert 0 < _left(hint) - _bounds(auth).right() <= 20
        assert action.property('hint') == w.i18n.text('download.manage_cookie')
        assert QAccessible.queryAccessibleInterface(action).text(QAccessible.Text.Name) == action.property('hint')
    p.set_parse_state(ParseState.FAILED)
    p.set_cookie_parse_error('COOKIE_INVALID', cookie_used=True)
    run_frames(qapp)
    assert action.isVisible() and '游客' not in hint.property('text')
    assert hint.property('text') == w.i18n.text('download.cookie_login_hint')
    assert not find_item(w, 'parseStatus').isVisible()
    w.i18n.setLanguage('en-US')
    run_frames(qapp)
    assert hint.property('text') == w.i18n.text('download.cookie_login_hint')
    assert action.isEnabled() and not action.property('text')
    assert action.property('hint') == w.i18n.text('download.manage_cookie')
    assert QAccessible.queryAccessibleInterface(action).text(QAccessible.Text.Name) == action.property('hint')
    click_item(w, action)
    run_frames(qapp, 360)
    assert w.state['page'] == 3 and w.settings_page.state['category'] == 2
    assert p.state['url'] == ADDRESS
    p.setCookieEnabled(False)
    w._select_page(0)
    run_frames(qapp, 360)
    assert action.isVisible() and not hint.isVisible()


def test_long_feedback_shares_space_with_cookie_controls(quick_window, qapp):
    w = quick_window
    w.i18n.setLanguage('ru-RU')
    for index, prefix, page in [(0, '', w.download_page), (2, 'toolbox-', w.toolbox_page)]:
        w._select_page(index)
        page.set_cookie_state((profile('bilibili.com'),))
        page.setCookieEnabled(True)
        page.set_url(ADDRESS)
        page.set_parse_state(ParseState.SLOW)
        run_frames(qapp)
        status, auth, toggle, manage = (find_item(w, prefix + key) for key in (
            'parseStatus', 'cookieAuthStatus', 'useCookieSwitch', 'cookieManagementButton'))
        for width in (500, 900, 1040, 1200):
            w.root.resize(width, 640)
            run_frames(qapp, 100)
            assert _left(toggle) + toggle.width() < _left(manage)
            assert _left(manage) + manage.width() <= width
            for label in (status, auth):
                assert label.isVisible() and label.width() > 0 and label.property('lineCount') == 1
                assert _left(label) + label.width() <= width
                # Download feedback shares the lower row with the switch.
                # The toolbox can stack its feedback above the switch.
                assert _left(label) >= 0
                for control in (toggle, manage, find_item(w, prefix + 'urlInput')):
                    assert not _bounds(label).intersects(_bounds(control))
            assert not _bounds(status).intersects(_bounds(auth))
        page.set_parse_state(ParseState.CANCELLED)


def test_long_site_and_unfinished_urls_do_not_break_cookie_feedback(quick_window, qapp):
    page = quick_window.download_page
    quick_window.root.resize(500, 560)
    page.set_cookie_state((profile('bilibili.com'),))
    page.setCookieEnabled(True)
    page.set_url('https://' + '.'.join(['a' * 60] * 4) + '/watch')
    run_frames(qapp)
    auth = find_item(quick_window, 'cookieAuthStatus')
    assert auth.property('lineCount') == 1 and auth.property('truncated')
    for unfinished in ('https://[', 'https://' + 'x' * 4096):
        page.set_url(unfinished)
        assert page.state['url'] == unfinished
        assert not page.state['cookieAuthStatus'] and not page.state['cookieHint']
        assert page.selected_cookie_profile(None) is None
    page.set_url(ADDRESS)
    assert page.selected_cookie_profile(None) == profile('bilibili.com')


def test_toolbox_long_metadata_leaves_room_for_save_controls(quick_window, qapp):
    w = quick_window
    w.root.resize(500, 560)
    w._select_page(2)
    title = 'long-title' * 125
    w.toolbox_page.show_video(resolve_metadata(
        dict(id='item', title=title, uploader='author' * 200, duration=101), ADDRESS))
    run_frames(qapp)
    heading = find_item(w, 'toolbox-videoTitle')
    meta = find_item(w, 'toolbox-videoMeta')
    assert heading.property('text') == title
    assert heading.property('truncated') and heading.property('lineCount') <= 2
    assert meta.property('truncated') and meta.property('lineCount') == 1
    assert _top(find_item(w, 'toolbox-action')) - _top(heading) < 320
