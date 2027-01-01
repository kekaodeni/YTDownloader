"""Douyin links and extractor failures collected from the download page."""

import io
import json
import sqlite3
import threading
import time
from urllib.parse import urlsplit

import pytest
from yt_dlp.networking.common import Response
from yt_dlp.utils import DownloadError, ExtractorError

from yt_downloader.core.errors import AppError
from yt_downloader.core.models import AuthState, CookieProfile, DownloadRequest, TaskStatus
from yt_downloader.core.url import normalize_media_url
from yt_downloader.services.cookie_service import ReadOnlyCookieYoutubeDL
from yt_downloader.services.download_service import DownloadService
from yt_downloader.services.media_errors import classify_auth_metadata_error, classify_download_error
from yt_downloader.services.media_resolver import MediaResolver


VIDEO_ID = '7100000000000000001'
VIDEO_URL = f'https://www.douyin.com/video/{VIDEO_ID}'
FRESH = 'Fresh cookies (not necessarily logged in) are needed'
SHARE = f'https://www.iesdouyin.com/share/video/{VIDEO_ID}/'
PLAY = 'https://aweme.snssdk.com/aweme/v1/playwm/?video_id=sample'
SHORT_URL = 'https://v.douyin.com/DemoVideo01/'
SHORT_ID = '7100000000000000002'


@pytest.mark.parametrize('matched', [True, False])
def test_missing_douyin_details_do_not_imply_firefox_signed_out(matched):
    state = AuthState.UNKNOWN if matched else AuthState.NOT_APPLICABLE
    message = f'ERROR: [Douyin] {VIDEO_ID}: {FRESH}; please report this issue'
    code, _, observed = classify_auth_metadata_error(
        DownloadError(message), auth_state=state, cookie_matched=matched, site='Douyin')
    assert (code, observed) == ('DOUYIN_DETAIL_UNAVAILABLE', state)
    assert classify_download_error(message)[0] == code


def test_explicit_cookie_expiry_and_profile_read_failures_remain_actionable(qapp):
    from yt_downloader.ui.quick_download import DownloadPresenter

    profile = CookieProfile('test', 'Douyin', 'browser', browser='firefox', domain_hint='douyin.com')
    page = DownloadPresenter('', None)
    page.set_cookie_state((profile,))
    page.set_url(VIDEO_URL)
    page.setCookieEnabled(True)
    code, message, state = classify_auth_metadata_error(
        DownloadError('ERROR: [Douyin] session has expired'), auth_state=AuthState.UNKNOWN,
        cookie_matched=True, site='Douyin')
    page.set_cookie_parse_error(code, message, auth_state=state)
    assert code == 'COOKIE_INVALID' and page.state['cookieAuthInvalid']
    page.set_cookie_parse_error('BROWSER_COOKIE_READ_FAILED', '无法读取所选配置')
    assert '读取失败' in page.state['cookieAuthStatus']


def test_login_required_without_a_cookie_is_not_an_expired_session():
    code, _, _ = classify_auth_metadata_error(
        DownloadError('ERROR: [Douyin] login required'), auth_state=AuthState.INVALID,
        cookie_matched=True, site='Douyin')
    assert code == 'AUTH_REQUIRED'


def share_page(video_id=VIDEO_ID, play=PLAY, **fields):
    item = {
        'aweme_id': video_id, 'desc': '公开作品', 'author': {'nickname': '作者'},
        'video': {'width': 720, 'height': 1280, 'duration': 10500,
                  'play_addr': {'url_list': [play]},
                  'cover': {'url_list': ['https://p11-sign.douyinpic.com/cover.jpg']}},
    }
    item.update(fields)
    state = {'loaderData': {'root': None, 'video_(id)/page': {'videoInfoRes': {'item_list': [item]}}}}
    return f'<script>window._ROUTER_DATA = {json.dumps(state)};</script>'.encode()


def serve_douyin(monkeypatch, html, *, video_id=VIDEO_ID, content=None):
    seen = []
    share_url = f'https://www.iesdouyin.com/share/video/{video_id}/'

    def respond(self, request):
        seen.append(request.url)
        if request.url == SHORT_URL:
            return Response(io.BytesIO(b''), f'https://www.douyin.com/video/{video_id}',
                            {'Content-Type': 'text/html'})
        if urlsplit(request.url).path == '/aweme/v1/web/aweme/detail/':
            return Response(io.BytesIO(b'{}'), request.url, {'Content-Type': 'application/json'})
        if request.url == PLAY and content:
            assert request.headers['Referer'] == share_url
            return Response(io.BytesIO(content), PLAY, {'Content-Type': 'video/mp4',
                                                        'Content-Length': str(len(content))})
        assert request.url == share_url
        assert not list(request.extensions['cookiejar'])
        return Response(io.BytesIO(html), request.url, {'Content-Type': 'text/html; charset=utf-8'})

    monkeypatch.setattr(ReadOnlyCookieYoutubeDL, 'urlopen', respond)
    return seen


def test_douyin_public_share_is_playable_with_the_same_selected_format_on_retry(monkeypatch):
    seen = serve_douyin(monkeypatch, share_page())
    video = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert video.url == VIDEO_URL and video.video_id == VIDEO_ID
    assert (video.title, video.channel, video.duration) == ('公开作品', '作者', 10.5)
    assert video.extractor_key == 'Douyin' and '720p' in video.formats[0].label
    assert video.auth_state == AuthState.NOT_APPLICABLE
    assert len(seen) == 2 and seen[-1] == SHARE
    with ReadOnlyCookieYoutubeDL({'quiet': True, 'format': video.formats[0].format_selector}) as ydl:
        playback = ydl.extract_info(video.url, download=False)
    assert playback['url'] == PLAY
    assert playback['http_headers']['Referer'] == SHARE
    assert seen[2:] == [SHARE]


@pytest.mark.parametrize('automatic', [True, False])
def test_shared_short_link_stays_on_the_chosen_video_when_downloaded(tmp_path, monkeypatch, automatic):
    content = b'synthetic download fixture' * 128
    seen = serve_douyin(monkeypatch, share_page(SHORT_ID), video_id=SHORT_ID, content=content)
    video = MediaResolver().fetch_metadata(SHORT_URL, include_thumbnail=False)
    assert video.original_url == SHORT_URL
    assert video.url == f'https://www.douyin.com/video/{SHORT_ID}'
    request = DownloadRequest('test', video, video.formats[0], tmp_path, '公开作品', use_native_format=automatic)
    events = []
    result = DownloadService(require_tools=False, media_validator=lambda path: path.read_bytes() == content).download(
        request, events.append, threading.Event())
    assert result.file_path.read_bytes() == content
    assert events[-1].status == TaskStatus.COMPLETED
    assert seen.count(SHORT_URL) == 1
    assert seen[-2:] == [f'https://www.iesdouyin.com/share/video/{SHORT_ID}/', PLAY]


@pytest.mark.parametrize('page,code', [
    (b'<html></html>', 'DOUYIN_DETAIL_UNAVAILABLE'),
    (share_page(SHORT_ID), 'DOUYIN_DETAIL_UNAVAILABLE'),
    (share_page(play='https://aweme.snssdk.com.example.org/video'), 'DOUYIN_DETAIL_UNAVAILABLE'),
    (share_page(play='https://aweme.snssdk.com/invalid\nurl'), 'DOUYIN_DETAIL_UNAVAILABLE'),
    (share_page(status={'is_private': True}), 'PRIVATE_MEDIA'),
], ids=['empty', 'wrong-id', 'wrong-host', 'invalid-url', 'private'])
def test_unavailable_share_never_substitutes_another_item_or_blames_login(monkeypatch, page, code):
    serve_douyin(monkeypatch, page)
    with pytest.raises(AppError) as failure:
        MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert failure.value.code == code


def test_successful_native_extraction_keeps_original_format(monkeypatch):
    from yt_downloader.services.douyin import NativeDouyinIE

    def native(self, url):
        return {'id': VIDEO_ID, 'title': '原生画质', 'formats': [{
            'format_id': 'original', 'url': 'https://example.org/native.mp4',
            'width': 1920, 'height': 1080, 'vcodec': 'h264', 'acodec': 'aac',
        }]}

    monkeypatch.setattr(NativeDouyinIE, '_real_extract', native)
    seen = serve_douyin(monkeypatch, share_page())
    video = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert video.title == '原生画质'
    assert video.formats[0].video_format_id == 'original' and not seen


def test_native_restrictions_do_not_trigger_share_fallback(monkeypatch):
    from yt_downloader.services.douyin import NativeDouyinIE

    def restricted(self, url):
        raise ExtractorError('This video is private', expected=True)

    monkeypatch.setattr(NativeDouyinIE, '_real_extract', restricted)
    seen = serve_douyin(monkeypatch, share_page())
    with pytest.raises(AppError) as failure:
        MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert failure.value.code == 'PRIVATE_MEDIA' and not seen


def test_recommendation_needs_one_video_and_recovers_on_paste(qapp):
    from yt_downloader.ui.quick_download import DownloadPresenter

    feed = 'https://www.douyin.com/?recommend=1'
    page = DownloadPresenter('', None)
    parsed = []
    page.parse_requested.connect(parsed.append)
    page.set_url(feed)
    page.requestParse()
    assert not parsed and '分享' in page.state['linkHint']
    with pytest.raises(AppError) as failure:
        MediaResolver(ydl_factory=lambda _: pytest.fail('Feed is not a video')).fetch_metadata(feed)
    assert failure.value.code == 'DOUYIN_VIDEO_LINK_REQUIRED'
    modal = f'{feed}&modal_id={VIDEO_ID}'
    assert normalize_media_url(modal) == VIDEO_URL
    assert normalize_media_url(SHARE) == VIDEO_URL
    page.set_url(modal)
    page.requestParse()
    assert parsed == [modal] and not page.state['linkHint']


def test_mobile_share_message_uses_the_only_short_link_and_routes_its_profile(qapp):
    from yt_downloader.ui.quick_download import DownloadPresenter

    profile = CookieProfile('test', 'Douyin', 'browser', browser='firefox', domain_hint='douyin.com')
    page = DownloadPresenter('', None)
    page.set_cookie_state((profile,))
    page.setCookieEnabled(True)
    parsed = []
    page.parse_requested.connect(parsed.append)
    message = f'5.28 复制打开抖音，看看这条作品 {SHORT_URL} 11/03'
    page.set_url(message)
    page.requestParse()
    assert parsed == [SHORT_URL] and page.state['url'] == SHORT_URL
    assert page.selected_cookie_profile(None) == profile
    page.set_url(SHARE)
    assert page.selected_cookie_profile(None) == profile and '抖音' in page.state['cookieAuthStatus']
    for ambiguous in (message + ' https://example.com/', message.replace('.com/', '.com.example.org/')):
        page.set_url(ambiguous)
        page.requestParse()
        assert page.state['url'] == ambiguous and page.selected_cookie_profile(None) is None


@pytest.mark.parametrize('url,host', [(VIDEO_URL, '.douyin.com'), (VIDEO_URL, None),
                                      (SHORT_URL, 'www.douyin.com')])
def test_isolated_firefox_profile_with_public_share(qapp, tmp_path, monkeypatch, url, host):
    from yt_downloader.ui.quick_download import DownloadPresenter

    with sqlite3.connect(tmp_path / 'cookies.sqlite') as database:
        database.execute('PRAGMA user_version = 16')
        database.execute('CREATE TABLE moz_cookies(host, name, value, path, expiry, isSecure)')
        if host:
            database.execute('INSERT INTO moz_cookies VALUES(?,?,?,?,?,?)',
                             (host, 'test', 'synthetic', '/', int(time.time() + 3600) * 1000, 1))
    database.close()
    profile = CookieProfile('test', 'Douyin', 'browser', browser='firefox', domain_hint='douyin.com',
                            browser_profile=str(tmp_path))
    video_id = SHORT_ID if url == SHORT_URL else VIDEO_ID
    serve_douyin(monkeypatch, share_page(video_id), video_id=video_id)
    page = DownloadPresenter('', None)
    page.set_cookie_state((profile,))
    page.setCookieEnabled(True)
    page.set_url(url)
    page.requestParse()
    media = MediaResolver(cookie_enabled=True, cookie_profile=page.selected_cookie_profile(None)).fetch_metadata(
        url, include_thumbnail=False)
    assert media.cookie_used == bool(host)
    page.show_video(media)
    assert page.state['ready'] and not page.state['cookieAuthInvalid']
    assert 'UNKNOWN' not in page.state['technical'] and '720 × 1280' in page.state['technical']
    assert '登录' not in page.state['cookieAuthStatus'] and '水印' in page.state['compatibilityHint']
    assert ('已读取' if host else '未找到') in page.state['cookieAuthStatus']
    assert not media.douyin_player_cookie_applied and page.state['cookieAuthSeverity'] == 'neutral'
    assert page.state['shareOnly']
    if host:
        assert '仅分享页' in page.state['cookieAuthStatus']


@pytest.fixture(autouse=True)
def player(monkeypatch):
    # Offline tests must never start a browser or load a real profile.
    items = {}
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail',
                        lambda video_id, **kwargs: items.get(video_id), raising=False)
    return items


def rendition(tier, bitrate=1000000, **kwargs):
    height = 576 if tier == 540 else tier
    addr = {'res_enum': tier, 'width': height * 16 // 9, 'height': height,
            'url_list': [f'https://v95.douyinvod.com/{tier}/{bitrate}.mp4'], 'data_size': 4096}
    return dict(play_addr=addr, FPS=60 if tier >= 1440 else 30, bit_rate=bitrate,
                format='mp4', is_h265=tier >= 1440, **kwargs)


def player_item(*rows):
    return {'aweme_id': VIDEO_ID, 'desc': '多档画质', 'video': {'duration': 539000, 'bit_rate': list(rows)}}


def test_public_player_offers_only_actual_muxed_tiers(qapp, player, monkeypatch):
    from yt_downloader.ui.quick_download import DownloadPresenter

    rows = [rendition(x) for x in [720, 2160, 1440, 540, 1080]]
    player[VIDEO_ID] = player_item(*rows, rendition(1080, 500000),
                                   rendition(1080, 2000000, video_extra='{"format":"dash"}'),
                                   rendition(360, is_drm=True))
    seen = serve_douyin(monkeypatch, share_page())
    video = MediaResolver().fetch_metadata(SHORT_URL, include_thumbnail=False)
    assert video.url == VIDEO_URL and SHARE not in seen
    assert [f.semantic_height for f in video.formats] == [2160, 1440, 1080, 720, 540]
    assert [f.label.split()[0] for f in video.formats] == ['2160p', '1440p', '1080p', '720p', '540p']
    assert '4K' in video.formats[0].label and '2K' in video.formats[1].label
    assert all(f.acodec == 'aac' and f.estimated_size == 4096 for f in video.formats)
    page = DownloadPresenter('', None)
    page.show_video(video)
    assert len(page.state['formats']) == 5
    assert not page.state['shareOnly']
    assert not page.state['qualityAuto']
    page.selectFormat(4)
    assert '1024 × 576' in page.state['technical']
    assert video.formats[-1].height == 576 and video.formats[-1].width == 1024


@pytest.mark.parametrize('index', range(5))
def test_download_uses_the_chosen_public_rendition(tmp_path, player, monkeypatch, index):
    tiers = [2160, 1440, 1080, 720, 540]
    player[VIDEO_ID] = player_item(*(rendition(t) for t in tiers))
    serve_douyin(monkeypatch, share_page())
    video = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert len(video.formats) == 5
    target = f'https://v95.douyinvod.com/{tiers[index]}/1000000.mp4'
    content = bytes([index]) * 4096

    def serve(self, request):
        assert request.url == target
        assert request.headers['Referer'] == 'https://www.douyin.com/'
        return Response(io.BytesIO(content), target, {'Content-Type': 'video/mp4', 'Content-Length': '4096'})

    monkeypatch.setattr(ReadOnlyCookieYoutubeDL, 'urlopen', serve)
    request = DownloadRequest('test', video, video.formats[index], tmp_path, '作品', use_native_format=index == 0)
    result = DownloadService(require_tools=False, media_validator=lambda path: path.read_bytes() == content).download(
        request, lambda _: None, threading.Event())
    assert result.file_path.read_bytes() == content


def test_stale_player_quality_never_substitutes_mobile_stream(player, monkeypatch):
    player[VIDEO_ID] = player_item(rendition(720))
    seen = serve_douyin(monkeypatch, share_page())
    with ReadOnlyCookieYoutubeDL({'quiet': True, 'format': 'douyin-web-2160'}) as ydl:
        with pytest.raises(DownloadError, match='Requested format is not available'):
            ydl.extract_info(VIDEO_URL, download=False)
    assert not seen


def test_incomplete_player_ladder_retries_once_and_merges_real_tiers(monkeypatch):
    # A second response can also be incomplete and must not replace higher tiers.
    replies = iter([player_item(*(rendition(t) for t in (2160, 1440, 1080, 540))),
                    player_item(rendition(720), rendition(540))])
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', lambda *a, **kw: next(replies))
    serve_douyin(monkeypatch, share_page())
    media = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert [f.display_height for f in media.formats] == [2160, 1440, 1080, 720, 540]


def test_second_player_answer_cannot_invent_missing_quality(monkeypatch):
    replies = iter([player_item(rendition(1080), rendition(540)),
                    dict(player_item(rendition(720)), aweme_id=SHORT_ID)])
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', lambda *a, **kw: next(replies))
    serve_douyin(monkeypatch, share_page())
    media = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert [f.display_height for f in media.formats] == [1080, 540]
    assert next(replies, None) is None


def test_replay_refreshes_only_the_requested_missing_tier(monkeypatch):
    replies = iter([player_item(rendition(720)), player_item(rendition(1080))])
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', lambda *a, **kw: next(replies))
    with ReadOnlyCookieYoutubeDL({'quiet': True, 'format': 'douyin-web-1080'}) as ydl:
        playback = ydl.extract_info(VIDEO_URL, download=False)
    assert playback['format_id'] == 'douyin-web-1080'
    assert playback['url'] == 'https://v95.douyinvod.com/1080/1000000.mp4'


def test_player_rejects_wrong_or_untrusted_media(player, monkeypatch):
    row = rendition(720)
    row['play_addr']['url_list'] = ['https://douyinvod.com.example.org/720.mp4']
    player[VIDEO_ID] = player_item(row)
    serve_douyin(monkeypatch, share_page())
    for item_id in [VIDEO_ID, SHORT_ID]:
        player[VIDEO_ID]['aweme_id'] = item_id
        media = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
        assert media.formats[0].video_format_id == 'douyin-share'
        row['play_addr']['url_list'] = ['https://v1.douyinvod.com/720.mp4']


def test_mobile_ratio_does_not_claim_original_dimensions(monkeypatch):
    serve_douyin(monkeypatch, share_page(video={'width': 3840, 'height': 2160,
        'play_addr': {'url_list': [PLAY + '&ratio=720p']}}))
    from yt_downloader.services.douyin import DouyinIE
    with ReadOnlyCookieYoutubeDL({'quiet': True, 'format': 'douyin-share'}) as ydl:
        info = DouyinIE(ydl)._real_extract(VIDEO_URL)
    assert info['formats'][0].get('height') != 2160

    class Probe:
        def probe_stream(self, url, **kwargs):
            assert url == PLAY + '&ratio=720p'
            return {'width': 1280, 'height': 720, 'fps': 60}

    media = MediaResolver(ffmpeg_service=Probe()).fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert media.formats[0].label == '720p 60 FPS'
    assert media.formats[0].detected_width == 1280


@pytest.mark.parametrize('status', [{'is_private': True}, {'is_delete': True}, {'private_status': 1}])
def test_restricted_public_player_does_not_retry_mobile(player, monkeypatch, status):
    player[VIDEO_ID] = dict(player_item(rendition(720)), status=status)
    seen = serve_douyin(monkeypatch, share_page())
    with pytest.raises(AppError):
        MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert SHARE not in seen


def test_only_the_requested_public_detail_is_read():
    from yt_downloader.services.douyin_player import _read_detail

    sent = []
    events = [{'id': 1, 'result': {'targetInfos': [{'type': 'page', 'targetId': 'tab'}]}},
              {'id': 2, 'result': {'sessionId': 'own'}}]
    url = f'https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={VIDEO_ID}'
    for session, address, request_id in [('other', url, 'wrong-page'), ('own', url + '00', 'other-video'),
                                         ('own', url.replace('.com/', '.com.example.org/'), 'wrong-site'),
                                         ('own', url, 'wanted')]:
        events.append({'method': 'Network.responseReceived', 'sessionId': session, 'params': {
            'requestId': request_id, 'response': {'url': address, 'status': 200}}})
        events.append({'method': 'Network.loadingFinished', 'sessionId': session, 'params': {'requestId': request_id}})
    item = player_item(rendition(540))
    events.append({'id': 20, 'sessionId': 'own', 'result': {'body': json.dumps({'aweme_detail': item})}})
    assert _read_detail(VIDEO_ID, events, lambda i, method, *a, **kw: sent.append((method, kw))) == item
    assert [kw for method, kw in sent if method == 'Network.getResponseBody'] == [{'requestId': 'wanted'}]
    events[-1]['result']['body'] = json.dumps({'aweme_detail': {'aweme_id': SHORT_ID}})
    assert _read_detail(VIDEO_ID, events, lambda *args, **kwargs: None) is None


def test_player_cancellation_and_proxy_policy(monkeypatch):
    from yt_downloader.services import douyin_player

    monkeypatch.setattr(douyin_player, '_browsers', lambda: pytest.fail('Cancelled before browser launch'))
    cancel = threading.Event()
    cancel.set()
    assert douyin_player.public_player_detail(VIDEO_ID, cancel=cancel) is None
    assert douyin_player._proxy_flags('') == ['--no-proxy-server']
    assert douyin_player._proxy_flags(None) == []
    assert douyin_player._proxy_flags('http://localhost:9090') == ['--proxy-server=http://localhost:9090']
    with pytest.raises(ValueError):
        douyin_player._proxy_flags('http://user:example@localhost:9090')


@pytest.mark.parametrize('first', [None, player_item(), player_item(rendition(720))])
def test_player_retries_empty_or_single_tier_before_mobile_share(monkeypatch, first):
    answers = iter([first, player_item(*(rendition(t) for t in (2160, 1440, 1080, 720, 540)))])
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', lambda *a, **kw: next(answers))
    seen = serve_douyin(monkeypatch, share_page())
    media = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert [f.display_height for f in media.formats] == [2160, 1440, 1080, 720, 540]
    assert SHARE not in seen


def test_firefox_selection_follows_short_link_and_download(qapp, monkeypatch, tmp_path):
    from yt_downloader.ui.quick_download import DownloadPresenter

    with sqlite3.connect(tmp_path / 'cookies.sqlite') as db:
        db.execute('PRAGMA user_version = 16')
        db.execute('CREATE TABLE moz_cookies(host, name, value, path, expiry, isSecure)')
        future = int(time.time() + 3600) * 1000
        db.executemany('INSERT INTO moz_cookies VALUES(?,?,?,?,?,?)', [
            ('www.douyin.com', 'site', 'fixture-www', '/', future, 1),
            ('.douyin.com', 'domain', 'fixture-domain', '/', future, 1),
            ('www.douyin.com', 'old', 'expired', '/', 1, 1),
            ('www.douyin.com', 'unrelated', 'elsewhere', '/profile/', future, 1),
            ('v.douyin.com', 'link', 'short-only', '/', future, 1),
            ('.other.example', 'private', 'other-site', '/', future, 1),
        ])
    db.close()
    profile = CookieProfile('ff', 'Douyin', 'browser', browser='firefox', domain_hint='douyin.com',
                            browser_profile=str(tmp_path))
    observed = []

    def player_response(vid, **kwargs):
        observed.append({c.name for c in kwargs.get('cookies', ())})
        return player_item(rendition(2160), rendition(1080), rendition(1440), rendition(720), rendition(540))

    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', player_response)
    serve_douyin(monkeypatch, share_page())
    media = MediaResolver(cookie_enabled=True, cookie_profile=profile).fetch_metadata(SHORT_URL, include_thumbnail=False)
    assert observed == [{'site', 'domain'}]
    assert media.cookie_used and media.douyin_player_cookie_applied
    assert media.auth_state == AuthState.UNKNOWN and 'fixture-www' not in repr(media)
    page = DownloadPresenter('', None)
    page.set_cookie_state((profile,))
    page.setCookieEnabled(True)
    page.set_url(SHORT_URL)
    page.show_video(media)
    assert page.state['cookieAuthSeverity'] == 'success'
    assert 'Cookie' in page.state['compatibilityHint'] and '公开' not in page.state['compatibilityHint']

    content = b'X' * 4096
    def serve(self, request):
        assert request.url == 'https://v95.douyinvod.com/2160/1000000.mp4'
        assert 'Cookie' not in request.headers
        return Response(io.BytesIO(content), request.url, {'Content-Type': 'video/mp4', 'Content-Length': '4096'})

    monkeypatch.setattr(ReadOnlyCookieYoutubeDL, 'urlopen', serve)
    request = DownloadRequest('test', media, media.formats[0], tmp_path, '高清', cookie_profile=profile)
    result = DownloadService(require_tools=False, media_validator=lambda path: path.read_bytes() == content).download(
        request, lambda _: None, threading.Event())
    assert result.file_path.read_bytes() == content
    assert observed == [{'site', 'domain'}, {'site', 'domain'}]
    serve_douyin(monkeypatch, share_page())
    disabled = MediaResolver(cookie_enabled=False, cookie_profile=profile).fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert observed[-1] == set() and not disabled.douyin_player_cookie_applied and not disabled.cookie_used


def test_cookie_player_uses_disposable_context_before_navigating():
    from yt_downloader.services.douyin_player import _read_detail
    from http.cookiejar import Cookie

    cookie = Cookie(0, 'fixture', 'test-only', None, False, '.douyin.com', True, True, '/', True, True,
                    None, True, None, None, {})
    sent = []
    def send(n, method, *args, **kw):
        sent.append((method, kw))
    events = [{'id': 10, 'result': {'browserContextId': 'private'}},
              {'id': 11, 'result': {'targetId': 'tab'}},
              {'id': 2, 'result': {'sessionId': 'own'}},
              {'id': 12, 'sessionId': 'own', 'result': {}}]
    _read_detail(VIDEO_ID, events, send, cookies=(cookie,))
    methods = [op for op, _ in sent]
    assert methods.index('Target.createBrowserContext') < methods.index('Network.setCookies') < methods.index('Page.navigate')
    assert dict(sent)['Target.createTarget']['browserContextId'] == 'private'
    param, = dict(sent)['Network.setCookies']['cookies']
    assert param['url'] == 'https://www.douyin.com/' and 'domain' not in param
    assert param['path'] == '/aweme/v1/web/aweme/detail/'
    assert param['httpOnly'] and param['secure'] and 'expires' not in param
    assert all('test-only' not in repr(params) for op, params in sent if op != 'Network.setCookies')
    sent.clear()
    events[-1] = {'id': 12, 'sessionId': 'own', 'error': {'code': -1}}
    assert _read_detail(VIDEO_ID, events, send, cookies=(cookie,)) is None
    assert 'Page.navigate' not in dict(sent)


@pytest.mark.parametrize('bad', [{'error': {'code': -32600}}, {'result': {'body': ''}},
                                  {'result': {'body': '{"aweme_detail":null}'}}])
@pytest.mark.parametrize('capture', [True, False])
def test_overlapping_detail_responses_keep_the_valid_ladder(capture, bad):
    from yt_downloader.services.douyin_player import _read_detail, DETAIL_PATH

    sent = []
    item = player_item(*(rendition(t) for t in (2160, 1440, 1080, 720, 540)))
    url = f'https://www.douyin.com{DETAIL_PATH}?aweme_id={VIDEO_ID}'

    def responses():
        yield {'id': 1, 'result': {'targetInfos': [{'type': 'page', 'targetId': 'tab'}]}}
        yield {'id': 2, 'result': {'sessionId': 'own'}}
        yield {'id': 3, 'sessionId': 'own', 'result': {}}
        for rid, address in [('other', url + '1'), ('first', url), ('second', url)]:
            if capture:
                yield {'sessionId': 'own', 'method': 'Fetch.requestPaused', 'params': {
                    'requestId': rid, 'request': {'url': address, 'method': 'GET'}, 'responseStatusCode': 200}}
            else:
                yield {'sessionId': 'own', 'method': 'Network.responseReceived', 'params': {
                    'requestId': rid, 'response': {'status': 200, 'url': address}}}
                yield {'sessionId': 'own', 'method': 'Network.loadingFinished', 'params': {'requestId': rid}}
        bodies = {p['requestId']: n for n, name, p in sent if name.endswith('.getResponseBody')}
        assert set(bodies) == {'first', 'second'} and bodies['first'] != bodies['second']
        yield {'sessionId': 'own', 'id': bodies['first'], **bad}
        yield {'sessionId': 'own', 'id': bodies['second'], 'result': {'body': json.dumps({'aweme_detail': item})}}

    def send(number, method, *args, **params):
        sent.append((number, method, params))

    assert _read_detail(VIDEO_ID, responses(), send, capture=capture) == item
    if capture:
        assert {p['requestId'] for _, name, p in sent if name == 'Fetch.continueRequest'} == {'first', 'second', 'other'}


def test_failure_uses_second_browser_with_same_cookie_scope(monkeypatch, tmp_path):
    from yt_downloader.services import douyin_player as dp, douyin
    browsers = [tmp_path / 'msedge.exe', tmp_path / 'chrome.exe']
    monkeypatch.setattr(dp, '_browsers', lambda: browsers)
    monkeypatch.setattr(douyin, 'public_player_detail', dp.public_player_detail)
    seen = []

    def launch(command, video_id, cancel, cookies, **kwargs):
        seen.append((command[0], kwargs['capture'], cookies))
        if command[0] == str(browsers[1]):
            return player_item(*(rendition(t) for t in (2160, 1440, 1080, 720, 540)))

    monkeypatch.setattr(dp, '_run_player', launch)
    with ReadOnlyCookieYoutubeDL({'quiet': True}) as ydl:
        ydl.douyin_player_cookies = ('selected',)
        info = douyin.DouyinIE(ydl)._player(VIDEO_ID, None)
    assert len(info['formats']) == 5
    assert seen == [(str(browsers[0]), True, ('selected',)), (str(browsers[1]), False, ('selected',))]


def test_share_only_carries_bounded_local_failure_codes(monkeypatch):
    def failed(vid, *, diagnostics, attempt, **kwargs):
        diagnostics.append(('edge/empty-detail/2.0s', 'chrome/waiting-detail/16.0s')[attempt])
    monkeypatch.setattr('yt_downloader.services.douyin.public_player_detail', failed)
    serve_douyin(monkeypatch, share_page())
    media = MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False)
    assert media.douyin_player_fallback == 'edge/empty-detail/2.0s, chrome/waiting-detail/16.0s'
    assert media.formats[0].video_format_id == 'douyin-share'


NOTE_ID = '7100000000000000003'
NOTE = f'https://www.douyin.com/note/{NOTE_ID}'
NOTE_VIDEO = f'https://www.douyin.com/video/{NOTE_ID}'
NOTE_SHORT = 'https://v.douyin.com/DemoNotes01/'


def note_item(count=1):
    return dict(aweme_id=NOTE_ID, aweme_type=68, desc='图文作品',
                video=dict(duration=0, play_addr={'url_list': [PLAY]}),
                images=[dict(height=30, width=20,
                             url_list=[f'https://p1.douyinpic.com/{i}-preview.webp'],
                             download_url_list=[f'https://p2.douyinpic.com/{i}.webp',
                                                f'https://p3.douyinpic.com/{i}.webp'])
                        for i in range(count)])


def serve_note(monkeypatch, item, *, broken=False):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    frame = QImage(20, 30, QImage.Format_RGB32)
    frame.fill(0xff123456)
    assert frame.save(buffer, 'WEBP')
    content = bytes(buffer.data())
    seen = []

    def respond(self, request):
        seen.append(request.url)
        if request.url == NOTE_SHORT:
            return Response(io.BytesIO(b''), NOTE + '?previous_page=web_code_link', {'Content-Type': 'text/html'})
        if urlsplit(request.url).path == '/aweme/v1/web/aweme/detail/':
            return Response(io.BytesIO(b'{}'), request.url, {'Content-Type': 'application/json'})
        if request.url == f'https://www.iesdouyin.com/share/video/{NOTE_ID}/':
            html = share_page(NOTE_ID, **item)
            return Response(io.BytesIO(html), request.url, {'Content-Type': 'text/html; charset=utf-8'})
        assert urlsplit(request.url).hostname in {'p2.douyinpic.com', 'p3.douyinpic.com'}
        assert not list(request.extensions['cookiejar']) and 'Cookie' not in request.headers
        body = b'<html>gone</html>' if broken or 'p2.' in request.url else content
        return Response(io.BytesIO(body), request.url, {'Content-Type': 'image/webp', 'Content-Length': str(len(body))})

    monkeypatch.setattr(ReadOnlyCookieYoutubeDL, 'urlopen', respond)
    return content, seen


@pytest.mark.parametrize('url', [NOTE_VIDEO, NOTE_SHORT, NOTE, NOTE + '?previous_page=web_code_link'])
@pytest.mark.parametrize('web', [True, False])
def test_douyin_note_aliases_save_a_real_image(qapp, tmp_path, monkeypatch, player, url, web):
    from yt_downloader.ui.quick_download import DownloadPresenter
    item = note_item()
    if web:
        player[NOTE_ID] = item
    content, seen = serve_note(monkeypatch, item)
    media = MediaResolver().fetch_metadata(url, include_thumbnail=False)
    assert media.video_id == NOTE_ID and media.url == NOTE and media.original_url == url
    assert media.media_type == 'image' and media.image_count == 1
    assert not media.audio_formats and not media.video_only_formats
    assert not media.douyin_player_fallback and media.formats[0].final_ext == 'webp'
    page = DownloadPresenter('', None)
    page.show_video(media)
    assert page.state['imageCount'] == 1 and not page.state['shareOnly']
    assert page.state['mediaMode'] == 'image' and '20 × 30' in page.state['technical']
    req = DownloadRequest('image-task', media, media.formats[0], tmp_path, '原图', embed_metadata=True,
                          remux_container='mkv', use_native_format=True)
    result = DownloadService(require_tools=False).download(req, lambda _: None, threading.Event())
    assert result.file_path.name == '原图.webp' and result.file_path.read_bytes() == content
    assert PLAY not in seen and seen.count(NOTE_SHORT) == int(url == NOTE_SHORT)
    assert not (tmp_path / '.ytdownloader-tmp').exists()


def test_album_saves_all_images_in_post_order(tmp_path, monkeypatch, player):
    import zipfile
    player[NOTE_ID] = note_item(3)
    content, seen = serve_note(monkeypatch, player[NOTE_ID])
    media = MediaResolver().fetch_metadata(NOTE, include_thumbnail=False)
    req = DownloadRequest('album', media, media.formats[0], tmp_path, 'album')
    result = DownloadService(require_tools=False).download(req, lambda _: None, threading.Event())
    assert result.file_path.suffix == '.zip'
    with zipfile.ZipFile(result.file_path) as z:
        assert z.namelist() == ['001.webp', '002.webp', '003.webp']
        assert all(z.read(name) == content for name in z.namelist())
    assert PLAY not in seen


def test_note_rejects_an_html_error_page(tmp_path, monkeypatch, player):
    player[NOTE_ID] = note_item()
    _, seen = serve_note(monkeypatch, player[NOTE_ID], broken=True)
    media = MediaResolver().fetch_metadata(NOTE, include_thumbnail=False)
    req = DownloadRequest('bad', media, media.formats[0], tmp_path, 'bad')
    with pytest.raises(AppError) as failure:
        DownloadService(require_tools=False).download(req, lambda _: None, threading.Event())
    assert failure.value.code == 'DOUYIN_IMAGES_UNAVAILABLE'
    assert not (tmp_path / '.ytdownloader-tmp').exists()
    assert not list(tmp_path.glob('bad.*')) and PLAY not in seen


def test_note_link_can_still_resolve_an_actual_video(monkeypatch, player):
    player[VIDEO_ID] = player_item(rendition(1080), rendition(720))
    serve_douyin(monkeypatch, share_page())
    media = MediaResolver().fetch_metadata(VIDEO_URL.replace('/video/', '/note/'), include_thumbnail=False)
    assert media.media_type == 'video' and media.url == VIDEO_URL
    assert [o.display_height for o in media.formats] == [1080, 720]


def test_native_photo_posts_do_not_use_music_as_a_video():
    from yt_downloader.services.douyin import DouyinIE
    item = note_item()
    with ReadOnlyCookieYoutubeDL({'quiet': True}) as ydl:
        info = DouyinIE(ydl)._parse_aweme_video_app(item)
    assert info['_app_douyin_images'] == 1 and not info['formats'] and PLAY not in repr(info)


@pytest.mark.parametrize('host', ['p1.douyinpic.com.invalid', 'other.example.org'])
def test_note_does_not_accept_untrusted_image_hosts(host):
    from yt_downloader.services.douyin_images import image_sources
    item = note_item()
    item['images'][0]['download_url_list'] = [f'https://{host}/image.webp']
    with pytest.raises(ExtractorError):
        image_sources(item)


def test_photo_to_video_restores_video_controls(qapp, monkeypatch, player):
    from yt_downloader.ui.quick_download import DownloadPresenter
    from yt_downloader.core.models import DownloadProfile
    player[NOTE_ID] = note_item()
    serve_note(monkeypatch, player[NOTE_ID])
    page = DownloadPresenter('', None)
    profile = DownloadProfile('test', '音频', content_mode='audio_only')
    page.show_video(MediaResolver().fetch_metadata(NOTE, include_thumbnail=False), profile=profile)
    assert page.state['mediaMode'] == 'image' and page.state['imageCount'] == 1
    assert '图文作品' in page.state['meta'] and 'MP4' not in page.state['technical']
    assert not page.state['subtitleEnabled'] and not page.state['qualityAuto']
    player[VIDEO_ID] = player_item(rendition(1080), rendition(720))
    serve_douyin(monkeypatch, share_page())
    page.show_video(MediaResolver().fetch_metadata(VIDEO_URL, include_thumbnail=False))
    assert page.state['imageCount'] == 0 and page.state['mediaMode'] == 'video_audio'
    assert '图文作品' not in page.state['meta'] and 'MP4' in page.state['technical']


def test_cancelled_album_cleans_incomplete_zip_and_can_retry(tmp_path, monkeypatch, player):
    from dataclasses import replace
    from yt_downloader.core.errors import OperationCancelled
    import zipfile

    player[NOTE_ID] = note_item(3)
    serve_note(monkeypatch, player[NOTE_ID])
    media = MediaResolver().fetch_metadata(NOTE, include_thumbnail=False)
    request = DownloadRequest('cancel-photo', media, media.formats[0], tmp_path, 'album')
    service = DownloadService(require_tools=False)
    cancel = threading.Event()

    def stop_after_first_image(progress):
        if progress.percent:
            cancel.set()

    with pytest.raises(OperationCancelled):
        service.download(request, stop_after_first_image, cancel)
    assert not list(tmp_path.iterdir())
    result = service.download(replace(request, resume_partial=True), lambda _: None, threading.Event())
    with zipfile.ZipFile(result.file_path) as zip_file:
        assert len(zip_file.namelist()) == 3 and zip_file.testzip() is None


def test_album_changed_before_download_refuses_partial_file(tmp_path, monkeypatch, player):
    player[NOTE_ID] = note_item(3)
    serve_note(monkeypatch, note_item(1))
    media = MediaResolver().fetch_metadata(NOTE, include_thumbnail=False)
    req = DownloadRequest('changed', media, media.formats[0], tmp_path, 'changed')
    with pytest.raises(AppError) as error:
        DownloadService(require_tools=False).download(req, lambda _: None, threading.Event())
    assert error.value.code == 'DOUYIN_IMAGES_UNAVAILABLE' and not list(tmp_path.iterdir())
