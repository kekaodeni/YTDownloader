from __future__ import annotations

from collections.abc import Callable, Mapping
import logging
import time

import requests
from semver import Version

from yt_downloader.core.errors import AppError
from yt_downloader.updates.models import UpdateRelease
from yt_downloader.updates.release_index import release_index


RELEASE_REPOSITORY = 'kekaodeni/YTDownloader'
LATEST_RELEASE_API = f'https://api.github.com/repos/{RELEASE_REPOSITORY}/releases/latest'
RELEASES_API = f'https://api.github.com/repos/{RELEASE_REPOSITORY}/releases'
logger = logging.getLogger(__name__)


def _quota_delay(response: requests.Response | None) -> float:
    if response is None or response.status_code not in (403, 429):
        return 0
    headers = response.headers
    if (response.status_code == 403 and headers.get('X-RateLimit-Remaining') != '0'
            and 'Retry-After' not in headers and 'rate limit' not in response.text[:1024].lower()):
        return 0
    retry = headers.get('Retry-After', '')
    reset = headers.get('X-RateLimit-Reset', '')
    if retry.isdecimal() and len(retry) <= 10:
        return max(1, int(retry))
    if reset.isdecimal() and len(reset) <= 10 and int(reset) > time.time():
        return int(reset) - time.time()
    return 60


class UpdateDiscoveryService:
    def __init__(self, fetch_json: Callable, *, fetch_page: Callable[[int], str] | None = None,
                 max_pages: int = 20, deadline_seconds: float = 60) -> None:
        self._fetch_json = fetch_json
        self._fetch_page = fetch_page
        self._limited_until = 0.0
        self._limited_status = 0
        self.max_pages = max_pages
        self.deadline_seconds = deadline_seconds

    def check(self, current_version: str) -> tuple[UpdateRelease, ...]:
        started = time.monotonic()
        if started >= self._limited_until:
            try:
                return self._api_releases(current_version, started)
            except requests.HTTPError as exc:
                delay = _quota_delay(exc.response)
                if not delay:
                    raise
                self._limited_status = exc.response.status_code
                self._limited_until = time.monotonic() + delay
                logger.info('GitHub API quota reached (HTTP %d). Checking public releases.', self._limited_status)
        # Always start over at page one. Never mix a partial API result with the web index.
        try:
            return self._web_releases(current_version, started)
        except (requests.RequestException, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as exc:
            status = getattr(getattr(exc, 'response', None), 'status_code', None)
            reason = f'HTTP {status}' if status else type(exc).__name__
            raise AppError('update_rate_limit', 'GitHub 暂时限制了检查次数，请稍后再试。',
                           f'GitHub API · HTTP {self._limited_status} (rate limit)\nGitHub Releases · {reason}',
                           body_message_id='update.issue_limit') from exc

    def _api_releases(self, current_version: str, started: float) -> tuple[UpdateRelease, ...]:
        found = {}
        for page in range(1, self.max_pages + 1):
            payloads = self._fetch_json(f'{RELEASES_API}?per_page=100&page={page}')
            if time.monotonic() - started > self.deadline_seconds:
                raise TimeoutError('Release enumeration exceeded its deadline')
            if not isinstance(payloads, list) or len(payloads) > 100:
                raise ValueError('Release response must be a bounded JSON array')
            for payload in payloads:
                if not isinstance(payload, Mapping):
                    raise ValueError('Invalid release list entry')
                release = self._release(payload, current_version)
                if release:
                    if release.version in found and found[release.version] != release:
                        raise ValueError('Conflicting duplicate release version')
                    found[release.version] = release
            if len(payloads) < 100:
                return tuple(found[version] for version in sorted(found, reverse=True))
        raise ValueError('Release enumeration incomplete: page limit exceeded')

    @staticmethod
    def _version(tag, current_version: str) -> Version | None:
        if not isinstance(tag, str) or not tag.startswith('v'):
            return None
        try:
            version = Version.parse(tag[1:])
        except ValueError:
            return None
        if version.build:
            return None
        if version.prerelease or version <= Version.parse(current_version.removeprefix('v')):
            return None
        return version

    def _web_releases(self, current_version: str, started: float) -> tuple[UpdateRelease, ...]:
        if self._fetch_page is None:
            raise ValueError('Release index not configured')
        found = {}
        seen = set()
        for page in range(1, self.max_pages + 1):
            if time.monotonic() - started > self.deadline_seconds:
                raise TimeoutError('Release enumeration exceeded its deadline')
            tags, more = release_index(self._fetch_page(page), RELEASE_REPOSITORY, page)
            if time.monotonic() - started > self.deadline_seconds:
                raise TimeoutError('Release enumeration exceeded its deadline')
            for tag in tags:
                if tag in seen:
                    raise ValueError('Duplicate release across pages')
                seen.add(tag)
                version = self._version(tag, current_version)
                if version:
                    # Only canonical metadata URLs. The same signed manifest checks
                    # apply to both sources, including missing assets and rollback.
                    found[version] = self._canonical_release(tag, version)
            if not more:
                return tuple(found[version] for version in sorted(found, reverse=True))
        raise ValueError('Release enumeration incomplete: page limit exceeded')

    @staticmethod
    def _canonical_release(tag: str, version: Version) -> UpdateRelease:
        base = f'https://github.com/{RELEASE_REPOSITORY}/releases'
        prefix = f'{base}/download/{tag}/'
        return UpdateRelease(version, tag, prefix + 'update-manifest.json',
                             prefix + 'update-manifest.sig', f'{base}/tag/{tag}')

    @classmethod
    def _release(cls, payload: Mapping, current_version: str) -> UpdateRelease | None:
        if bool(payload.get('draft')) or bool(payload.get('prerelease')):
            return None
        tag = payload.get('tag_name')
        version = cls._version(tag, current_version)
        if version is None:
            return None
        assets = payload.get('assets')
        if not isinstance(assets, list):
            raise ValueError('Release assets are missing')
        urls = {}
        for item in assets:
            if isinstance(item, Mapping):
                name = item.get('name')
                if name in {'update-manifest.json', 'update-manifest.sig'} and name in urls:
                    raise ValueError('Duplicate update metadata asset')
                if isinstance(name, str):
                    urls[name] = item.get('browser_download_url')
        manifest = urls.get('update-manifest.json')
        signature = urls.get('update-manifest.sig')
        if not isinstance(manifest, str) or not isinstance(signature, str):
            raise ValueError('Release must contain exact manifest and detached signature assets')
        release = cls._canonical_release(tag, version)
        if manifest != release.manifest_url or signature != release.signature_url:
            raise ValueError('Update metadata must come from the official release repository')
        release_url = payload.get('html_url')
        if release_url != release.release_url:
            raise ValueError('Release page must belong to the official release repository')
        return release
