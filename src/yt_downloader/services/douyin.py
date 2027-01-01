"""Resolve Douyin native, public player, and mobile share formats."""

import json
import time
from urllib.parse import parse_qs, urlsplit

from yt_dlp.cookies import YoutubeDLCookieJar
from yt_dlp.extractor.tiktok import DouyinIE as NativeDouyinIE
from yt_dlp.networking.common import Request
from yt_dlp.utils import ExtractorError, float_or_none, int_or_none
from yt_dlp.utils.traversal import traverse_obj

from yt_downloader.core.formats import DOUYIN_SHARE_FORMAT, DOUYIN_WEB_PREFIX
from yt_downloader.core.url import normalize_media_url
from yt_downloader.services.douyin_player import public_player_detail
from yt_downloader.services.media_errors import DOUYIN_MISSING_DETAIL


_MOBILE_UA = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) '
              'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1')


def _public_url(address, domains):
    for value in traverse_obj(address, ('url_list', ..., {str})) or []:
        try:
            if normalize_media_url(value) != value:
                continue
            parsed = urlsplit(value)
            if (parsed.scheme == 'https' and parsed.port in (None, 443)
                    and parsed.hostname
                    and any(parsed.hostname == d or parsed.hostname.endswith('.' + d) for d in domains)):
                return value
        except ValueError:
            continue
    return None


def _check_access(item):
    status = traverse_obj(item, ('status', {dict})) or {}
    if any(status.get(key) for key in ('is_private', 'private_status', 'part_see')):
        raise ExtractorError('This video is private', expected=True)
    if status.get('is_delete'):
        raise ExtractorError('This video was removed', expected=True)
    if status.get('is_prohibited') or status.get('in_reviewing') or item.get('is_paid'):
        raise ExtractorError('Douyin video details unavailable', expected=True)
    video = traverse_obj(item, ('video', {dict})) or {}
    if video.get('has_drm') or video.get('is_drm'):
        raise ExtractorError('This video is DRM protected', expected=True)


def _player_formats(video):
    """Keep the best complete MP4 per player tier, never a video-only DASH track."""
    tiers = {}
    for row in traverse_obj(video, ('bit_rate', ..., {dict})) or []:
        addr = row.get('play_addr')
        if not isinstance(addr, dict) or row.get('format') != 'mp4':
            continue
        if any(obj.get(key) for obj in (row, addr) for key in ('is_drm', 'has_drm', 'is_dash')):
            continue
        try:
            extra = json.loads(row.get('video_extra') or '{}')
        except (ValueError, TypeError):
            continue
        if not isinstance(extra, dict) or extra.get('format', 'mp4') != 'mp4':
            continue
        url = _public_url(addr, ('douyinvod.com', 'douyin.com'))
        width, height = int_or_none(addr.get('width')), int_or_none(addr.get('height'))
        if not url or not width or not height or min(width, height) < 144:
            continue
        tier = int_or_none(addr.get('res_enum')) or min(width, height)
        bitrate = float_or_none(row.get('bit_rate'), scale=1000) or 0
        if tier < 144 or (tier in tiers and tiers[tier]['tbr'] >= bitrate):
            continue
        tiers[tier] = {
            'format_id': f'{DOUYIN_WEB_PREFIX}{tier}', 'url': url, 'ext': 'mp4',
            'width': width, 'height': height, 'fps': float_or_none(row.get('FPS')),
            'vcodec': 'h265' if row.get('is_h265') or row.get('is_bytevc1') else 'h264',
            'acodec': 'aac', 'tbr': bitrate, 'filesize': int_or_none(addr.get('data_size')),
            'http_headers': {'Referer': 'https://www.douyin.com/'},
        }
    return tiers


def _missing_tier(tiers, selector):
    if selector:
        return not any(row['format_id'] == selector for row in tiers.values())
    # These are hints for a single refresh, never synthetic formats.
    return len(tiers) < 2 or any(min(tiers) < h < max(tiers) and h not in tiers
                                 for h in (540, 720, 1080, 1440, 2160))


class DouyinIE(NativeDouyinIE):
    """Keep native extraction first, including its access restrictions and errors."""

    def _parse_aweme_video_app(self, aweme_detail):
        if aweme_detail.get('images'):
            _check_access(aweme_detail)
            return self._photo_info(str(aweme_detail['aweme_id']), aweme_detail)
        return super()._parse_aweme_video_app(aweme_detail)

    def _real_extract(self, url):
        video_id = self._match_id(url)
        selector = self.get_param('format')
        if selector == DOUYIN_SHARE_FORMAT:
            return self._share(video_id)
        replay = str(selector).startswith(DOUYIN_WEB_PREFIX)
        native = None
        if not replay:
            try:
                native = super()._real_extract(url)
                native_sizes = {(f.get('width'), f.get('height')) for f in native.get('formats') or []
                                if f.get('vcodec') != 'none'}
                if native.get('_app_douyin_images') or selector or len(native_sizes) > 1:
                    return native
            except ExtractorError as error:
                if DOUYIN_MISSING_DETAIL not in str(error).casefold():
                    raise

        player = self._player(video_id, selector if replay else None)
        if player and (player.get('_app_douyin_images') or not native or len(player['formats']) > 1):
            return player
        if replay:
            raise ExtractorError('Requested format is not available', expected=True)
        if native:
            return native
        share = self._share(video_id)
        if not share.get('_app_douyin_images'):
            share['_app_douyin_fallback'] = ', '.join(self._player_diagnostics)
        return share

    def _player(self, video_id, selector):
        cancel = getattr(self._downloader, 'cancel_event', None)
        cookies = getattr(self._downloader, 'douyin_player_cookies', ())
        started = time.monotonic()
        source, tiers = None, {}
        self._player_diagnostics = []
        for attempt in range(2):
            item = public_player_detail(video_id, proxy=self.get_param('proxy'), cancel=cancel, cookies=cookies,
                                        attempt=attempt, diagnostics=self._player_diagnostics)
            if cancel and cancel.is_set():
                raise ExtractorError('Extraction cancelled', expected=True)
            if item:
                if str(item.get('aweme_id')) != video_id:
                    break
                _check_access(item)
                if item.get('images') and not selector:
                    info = self._photo_info(video_id, item)
                    info['_app_douyin_player_cookie_applied'] = bool(cookies)
                    return info
                current = _player_formats(item.get('video'))
                if current:
                    source = source or item
                    tiers.update(current)
            # A missing first response used to skip the retry entirely.
            if not _missing_tier(tiers, selector) or time.monotonic() - started >= 19:
                break
        if tiers:
            info = self._info(video_id, source, list(tiers.values()))
            info['_app_douyin_player_cookie_applied'] = bool(cookies)
            return info
        return None

    def share_item(self, video_id):
        share = f'https://www.iesdouyin.com/share/video/{video_id}/'
        request = Request(share, headers={'User-Agent': _MOBILE_UA},
                          extensions={'cookiejar': YoutubeDLCookieJar()})
        page = self._download_webpage(request, video_id, note='Reading public video share page')
        state = self._search_json(r'window\._ROUTER_DATA\s*=', page, 'shared video', video_id, default={})
        item = traverse_obj(state, ('loaderData', ..., 'videoInfoRes', 'item_list',
                                    lambda _, v: str(v.get('aweme_id')) == video_id, {dict}), get_all=False)
        if not item:
            raise ExtractorError('Douyin video details unavailable', expected=True)
        _check_access(item)
        return item

    @staticmethod
    def _photo_info(video_id, item):
        from yt_downloader.services.douyin_images import image_sources

        sources = image_sources(item)
        first = item['images'][0]
        image = sources[0][0]
        info = DouyinIE._info(video_id, item, [])
        info.update(_app_douyin_images=len(sources), _app_douyin_ext=image[1],
                    width=int_or_none(first.get('width')), height=int_or_none(first.get('height')),
                    thumbnail=_public_url(first, ('douyinpic.com', 'byteimg.com')) or image[0],
                    webpage_url=f'https://www.douyin.com/note/{video_id}', duration=None)
        return info

    def _share(self, video_id):
        item = self.share_item(video_id)
        if item.get('images'):
            return self._photo_info(video_id, item)
        share = f'https://www.iesdouyin.com/share/video/{video_id}/'
        video = traverse_obj(item, ('video', {dict})) or {}
        play_url = _public_url(video.get('play_addr'), ('aweme.snssdk.com', 'douyinvod.com', 'douyin.com'))
        if not play_url:
            raise ExtractorError('Douyin video details unavailable', expected=True)
        # The upload dimensions can describe 4K even for a 720p mobile
        # rendition. Let the standard stream probe measure that URL.
        dimensions = {} if 'ratio' in parse_qs(urlsplit(play_url).query) else video
        return self._info(video_id, item, [{
            'format_id': DOUYIN_SHARE_FORMAT, 'url': play_url, 'ext': 'mp4',
            'width': int_or_none(dimensions.get('width')), 'height': int_or_none(dimensions.get('height')),
            'http_headers': {'User-Agent': _MOBILE_UA, 'Referer': share},
        }])

    @staticmethod
    def _info(video_id, item, formats):
        video = item.get('video') or {}
        description = traverse_obj(item, ('desc', {str})) or ''
        return {
            'id': video_id,
            'title': description.strip()[:100] or f'Douyin {video_id}',
            'description': description,
            'uploader': traverse_obj(item, ('author', 'nickname', {str})),
            'timestamp': int_or_none(item.get('create_time')),
            'duration': float_or_none(video.get('duration'), scale=1000),
            'thumbnail': _public_url(video.get('cover'), ('douyinpic.com', 'douyin.com', 'byteimg.com')),
            'formats': formats,
        }
