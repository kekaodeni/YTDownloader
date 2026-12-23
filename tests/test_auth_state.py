from io import BytesIO
import json
from contextlib import AbstractContextManager

import pytest

from yt_downloader.core.models import AuthState, CookieProfile
from yt_downloader.services.auth_state import detect_auth_state
from yt_downloader.services.media_resolver import MediaResolver


PROFILE = CookieProfile('bili', 'B站', 'browser', browser='firefox', domain_hint='bilibili.com')
URL = 'https://www.bilibili.com/video/BV1G4hD61EqA/'


class FakeYDL:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error

    def urlopen(self, request):
        if self.error:
            raise self.error
        return BytesIO(json.dumps(self.payload).encode())


@pytest.mark.parametrize(('is_login', 'expected'), [
    (True, AuthState.VALID),
    (False, AuthState.INVALID),
])
def test_bilibili_auth_state_uses_explicit_nav_is_login(is_login, expected):
    ydl = FakeYDL({'code': 0, 'data': {'isLogin': is_login}})

    assert detect_auth_state(ydl, URL, 'BiliBili', cookie_enabled=True, cookie_profile=PROFILE) is expected


@pytest.mark.parametrize('ydl', [
    FakeYDL(error=OSError('network unavailable')),
    FakeYDL({'code': -101, 'data': {'isLogin': True}}),
    FakeYDL({'code': -412, 'data': {'isLogin': False}}),
    FakeYDL({'code': -1, 'data': {'isLogin': False}}),
    FakeYDL({'code': 0, 'data': {}}),
])
def test_bilibili_auth_state_is_unknown_without_explicit_success_or_failure(ydl):
    assert detect_auth_state(ydl, URL, 'BiliBili', cookie_enabled=True, cookie_profile=PROFILE) is AuthState.UNKNOWN


def test_auth_state_is_not_applicable_when_cookie_is_off_or_media_is_not_bilibili():
    ydl = FakeYDL(error=AssertionError('auth endpoint must not be requested'))

    assert detect_auth_state(ydl, URL, 'BiliBili', cookie_enabled=False, cookie_profile=PROFILE) is AuthState.NOT_APPLICABLE
    assert detect_auth_state(ydl, 'https://example.org/video', 'Generic',
                             cookie_enabled=True, cookie_profile=PROFILE) is AuthState.NOT_APPLICABLE


def test_auth_state_is_not_applicable_without_a_routed_profile():
    ydl = FakeYDL({'code': 0, 'data': {'isLogin': False}})

    assert detect_auth_state(ydl, URL, 'BiliBili', cookie_enabled=True, cookie_profile=None) is AuthState.NOT_APPLICABLE


@pytest.mark.parametrize(('payload', 'expected'), [
    ({'code': 0, 'data': {'isLogin': True}}, AuthState.VALID),
    ({'code': -101, 'data': {'isLogin': False}}, AuthState.INVALID),
    ({'code': -412}, AuthState.UNKNOWN),
])
def test_media_resolver_attaches_cookie_auth_state_without_blocking_metadata(payload, expected):
    info = {'id': 'fixture', 'title': 'fixture', 'extractor_key': 'BiliBili',
            'formats': [{'format_id': 'video', 'ext': 'mp4', 'width': 1920,
                         'height': 1080, 'fps': 30, 'vcodec': 'avc1', 'acodec': 'mp4a'}]}

    class ResolverYDL(AbstractContextManager):
        def __init__(self, _options):
            assert _options['cookiesfrombrowser'] == ('firefox',)
        def __exit__(self, *_args):
            return None
        def extract_info(self, _url, *, download):
            assert download is False
            return info
        def sanitize_info(self, data):
            return data
        def urlopen(self, _request):
            return BytesIO(json.dumps(payload).encode())

    media = MediaResolver(ydl_factory=ResolverYDL, require_deno=False,
                          cookie_profile=PROFILE, cookie_enabled=True).fetch_metadata(
                              URL, include_thumbnail=False)

    assert media.auth_state is expected
    assert [option.label for option in media.formats] == ['1080p']


@pytest.mark.parametrize('url', [URL, 'https://b23.tv/example'])
def test_bilibili_guest_nav_with_visitor_cookie_is_not_a_login(url):
    from types import SimpleNamespace
    ydl = FakeYDL({'code': -101, 'data': {'isLogin': False}})
    ydl.cookiejar = [SimpleNamespace(domain='.bilibili.com', name='buvid3')]
    assert detect_auth_state(ydl, url, 'BiliBili', cookie_enabled=True, cookie_profile=PROFILE,
                             extraction_succeeded=True) is AuthState.INVALID
