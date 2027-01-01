"""Explicit, reference-only Cookie profiles; never stores credential contents."""
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import yt_dlp

from yt_downloader.core.models import CookieProfile
from yt_downloader.core.url import InvalidMediaUrl, normalize_media_url

BROWSERS = ('chrome', 'edge', 'firefox', 'brave', 'opera', 'chromium')


class ReadOnlyCookieYoutubeDL(yt_dlp.YoutubeDL):
    douyin_player_cookies = ()

    def prepare_douyin_player(self, url, profile):
        """Snapshot only the opted-in site's cookies before any guest redirects."""
        from yt_downloader.services.douyin_player import DETAIL_PATH, PLAYER_ORIGIN

        self.douyin_player_cookies = ()
        if (not profile or profile.source_type == 'none'
                or urlsplit(url).hostname not in {'v.douyin.com', 'www.douyin.com', 'douyin.com'}
                or not route_cookie_profile((profile,), url).profile
                or not route_cookie_profile((profile,), PLAYER_ORIGIN).profile):
            return
        endpoint = PLAYER_ORIGIN.rstrip('/') + DETAIL_PATH
        self.douyin_player_cookies = tuple(
            cookie for cookie in self.cookiejar.get_cookies_for_url(endpoint)
            if cookie.domain.casefold() in {'.douyin.com', 'www.douyin.com', '.www.douyin.com'}
            and not cookie.is_expired() and cookie.name and cookie.value
            and cookie.path.startswith('/') and not cookie.port_specified
            and not cookie.name.casefold().startswith('__host-'))

    def get_info_extractor(self, ie_key):
        extractor = super().get_info_extractor(ie_key)
        if ie_key == 'Douyin':
            # Install only for this instance, after yt-dlp's lazy site import.
            # Both metadata and downloads must resolve the same format IDs.
            from yt_downloader.services.douyin import DouyinIE, NativeDouyinIE
            if type(extractor) is NativeDouyinIE:
                extractor = DouyinIE()
                self.add_info_extractor(extractor)
        return extractor

    def save_cookies(self):
        # YoutubeDL normally writes the cookiefile on close; user files are inputs only.
        pass

    def urlopen(self, request):
        # Observe the native extractor's authenticated request; never construct
        # an API endpoint, read response bodies, or retain Cookie values.
        url = request if isinstance(request, str) else getattr(request, 'url', '')
        headers = getattr(request, 'headers', {})
        host = (urlsplit(url).hostname or '').casefold()
        if host in {'x.com', 'api.x.com', 'twitter.com', 'api.twitter.com'}:
            self.cookie_auth_evidence = set()
            authenticated = headers.get('x-twitter-auth-type') == 'OAuth2Session'
            try:
                cookies = self.cookiejar.get_cookies_for_url(url)
                authenticated = authenticated and any(
                    c.name == 'auth_token' and c.value and not c.is_expired() for c in cookies)
            except Exception:
                authenticated = False
            if authenticated:
                self.cookie_used_sites = {'x.com'}
        elif host == 'cdn.syndication.twimg.com':
            # A successful guest fallback cannot validate the preceding session.
            self.cookie_auth_evidence = set()
        response = super().urlopen(request)
        if host in {'x.com', 'api.x.com', 'twitter.com', 'api.twitter.com'}:
            if authenticated and 200 <= getattr(response, 'status', 0) < 300:
                self.cookie_auth_evidence = {'x.com'}
        return response


def cookie_options(profile):
    if profile is None or profile.source_type == 'none':
        return {}
    if profile.source_type == 'browser':
        if profile.browser not in BROWSERS:
            raise ValueError('不支持的浏览器 Cookie 来源。')
        return {'cookiesfrombrowser': (profile.browser, profile.browser_profile) if profile.browser_profile else (profile.browser,)}
    if profile.source_type != 'file':
        raise ValueError('无效的 Cookie 来源。')
    path = Path(profile.cookie_file)
    if not path.is_absolute() or not path.is_file():
        raise ValueError('Cookie 文件不存在，请重新选择。')
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('Cookie 文件过大。')
    try:
        with path.open(encoding='utf-8-sig') as source:
            if not source.readline().startswith(('# Netscape HTTP Cookie File', '# HTTP Cookie File')):
                raise ValueError('需要 Netscape 格式的 cookies.txt。')
            for line in source:
                if not line.strip() or (line.startswith('#') and not line.startswith('#HttpOnly_')):
                    continue
                fields = line.rstrip('\r\n').split('\t')
                if len(fields) != 7 or fields[1] not in {'TRUE', 'FALSE'} or fields[3] not in {'TRUE', 'FALSE'}:
                    raise ValueError('Cookie 文件格式无效。')
                if fields[4] and not fields[4].isdigit():
                    raise ValueError('Cookie 文件有效期无效。')
                domain = fields[0].removeprefix('#HttpOnly_')
                if not domain or domain.startswith('.') != (fields[1] == 'TRUE') or not fields[2].startswith('/'):
                    raise ValueError('Cookie 文件域名或路径格式无效。')
    except (OSError, UnicodeError):
        raise ValueError('无法读取 Cookie 文件，请重新选择。') from None
    return {'cookiefile': str(path)}


def recommended_profile(profiles, url):
    return route_cookie_profile(profiles, url).profile


@dataclass(frozen=True, slots=True)
class CookieRoute:
    profile: CookieProfile | None
    status: str  # matched, missing, conflict


def _site_host(host: str) -> str:
    host = host.casefold().removeprefix('www.')
    aliases = {
        'x.com': ('x.com', 'twitter.com', 't.co'),
        'bilibili.com': ('bilibili.com', 'b23.tv'),
        'youtube.com': ('youtube.com', 'youtu.be'),
    }
    for site, domains in aliases.items():
        if any(host == domain or host.endswith('.' + domain) for domain in domains):
            return site
    return host


def cookie_site_domain(url: str) -> str:
    # This also runs on each edit. An unfinished IPv6 host or an oversized
    # label must not raise in the UI or select a profile for an invalid URL.
    try:
        url = normalize_media_url(url)
    except InvalidMediaUrl:
        return ''
    return _site_host(urlsplit(url).hostname or '')


def cookie_site_name(url: str, profile=None) -> str:
    host = cookie_site_domain(url)
    if host.endswith('.douyin.com'):
        host = 'douyin.com'
    return {'youtube.com': 'YouTube', 'bilibili.com': 'Bilibili', 'x.com': 'X',
            'douyin.com': 'Douyin'}.get(host, profile.name if profile and profile.name else host)


def route_cookie_profile(profiles, url) -> CookieRoute:
    """Choose one site-matched reference; never guess among equal matches."""
    host = cookie_site_domain(url)
    if not host:
        return CookieRoute(None, 'missing')
    ranked = []
    for profile in profiles:
        domain = profile.domain_hint.casefold().strip().lstrip('.')
        if not domain or '/' in domain or ':' in domain:
            continue
        site = _site_host(domain)
        if host == site or host.endswith('.' + site):
            ranked.append((len(site), profile))
    if not ranked:
        return CookieRoute(None, 'missing')
    best = max(score for score, _ in ranked)
    matches = [profile for score, profile in ranked if score == best]
    return CookieRoute(matches[0], 'matched') if len(matches) == 1 else CookieRoute(None, 'conflict')


class CookieProfileStore:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return ()
        payload = json.loads(self.path.read_text(encoding='utf-8'))
        if payload.get('schema_version') != 1 or not isinstance(payload.get('profiles'), list):
            raise ValueError('Cookie 配置文件格式无效。')
        profiles = tuple(CookieProfile(**item) for item in payload['profiles'])
        if len({profile.id for profile in profiles}) != len(profiles):
            raise ValueError('Cookie 配置标识重复。')
        return profiles

    def save(self, profiles):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        with temporary.open('w', encoding='utf-8') as output:
            json.dump({'schema_version': 1, 'profiles': [asdict(item) for item in profiles]}, output, ensure_ascii=False, indent=2)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, self.path)
