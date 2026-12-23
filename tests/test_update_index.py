"""REST quota exhaustion must never masquerade as a successful empty check."""
import json
from unittest.mock import Mock

import pytest
import requests

from yt_downloader.core.errors import AppError
from yt_downloader.services.network_policy import NetworkPolicy
from yt_downloader.updates.discovery import RELEASE_REPOSITORY, UpdateDiscoveryService
from yt_downloader.updates.http import SecureUpdateHttpClient
from yt_downloader.updates.models import UpdateState
from test_update_workflow import service


def limited(status=403, remaining='0'):
    response = requests.Response()
    response.status_code = status
    response.headers['X-RateLimit-Remaining'] = remaining
    response._content = b'{}'
    return requests.HTTPError('request failed', response=response)


def release_page(*tags, page=1, next_page=None, preview=''):
    path = f'/{RELEASE_REPOSITORY}/releases'
    route = dict(repository=dict(ownerLogin='kekaodeni', name='YTDownloader'),
                 page=page, selectedPage='releases', filterPhrase=None,
                 toc=[dict(anchorId=f'release-{tag}') for tag in tags])
    payload = json.dumps(dict(payload=dict(releasesIndexRoute=route)))
    result = f'<script data-target="react-app.embeddedData" type="application/json">{payload}</script>'
    for tag in tags:
        result += f'<section data-release-anchor="release-{tag}"><a href="{path}/tag/{tag}">{tag}</a>'
        if tag == preview:
            result += '<span class="Label Label--warning">Pre-release</span>'
        result += '<div class="markdown-body"><a href="https://example.com">Notes</a></div></section>'
    result += '<div class="paginate-container">'
    if next_page:
        result += f'<a href="{path}?page={next_page}">Next</a>'
    return result + '</div><div data-release-anchor-sentinel=""></div>'


@pytest.mark.parametrize('status', [403, 429])
def test_limited_api_uses_entire_index_then_resumes_api(status, monkeypatch):
    now = [50.]
    monkeypatch.setattr('yt_downloader.updates.discovery.time.monotonic', lambda: now[0])
    error = limited(status)
    error.response.headers['Retry-After'] = '120'
    api = Mock(side_effect=[error, []])
    pages = {1: release_page('v0.9.0', 'v1.1.0', 'v1.0.0-rc.1', 'v0.7.0', next_page=2, preview='v1.1.0'),
             2: release_page('v0.10.0', 'v0.8.0', 'untagged', page=2)}
    discovery = UpdateDiscoveryService(api, fetch_page=pages.__getitem__)
    releases = discovery.check('0.8.0')
    assert [r.tag for r in releases] == ['v0.10.0', 'v0.9.0']
    assert releases[0].manifest_url == 'https://github.com/kekaodeni/YTDownloader/releases/download/v0.10.0/update-manifest.json'
    now[0] += 119
    assert discovery.check('0.10.0') == ()
    assert api.call_count == 1
    now[0] += 2
    assert discovery.check('0.8.0') == ()
    assert api.call_count == 2


@pytest.mark.parametrize('page', [
    '<html>Login</html>', release_page('v0.7.0').split('paginate-container')[0],
    release_page('v0.7.0', page=2), release_page('v0.7.0', next_page=3),
    release_page('v0.7.0').replace('kekaodeni', 'another'),
    release_page('v0.7.0').replace('/tag/v0.7.0', '/tag/v0.1.0'),
    release_page('v0.7.0', next_page=2), release_page(),
])
def test_unconfirmed_index_does_not_report_up_to_date(page):
    discovery = UpdateDiscoveryService(Mock(side_effect=limited()), fetch_page=lambda _: page)
    with pytest.raises(AppError) as failure:
        discovery.check('0.8.0')
    assert failure.value.code == 'update_rate_limit'
    assert 'HTTP 403' in failure.value.technical_message


def test_unrelated_access_denial_never_uses_web_index():
    fetch = Mock()
    discovery = UpdateDiscoveryService(Mock(side_effect=limited(403, '6')), fetch_page=fetch)
    with pytest.raises(requests.HTTPError):
        discovery.check('0.8.0')
    fetch.assert_not_called()


def test_invalid_signature_from_web_candidate_is_fatal(service):
    page = Mock(return_value=release_page('v0.4.1'))
    service.discovery = UpdateDiscoveryService(Mock(side_effect=limited()), fetch_page=page)
    fetch = service.fetch_bytes
    service.fetch_bytes = lambda url: b'AA==' if url.endswith('.sig') else fetch(url)
    service.check(manual=True)
    assert service.state == UpdateState.FAILED
    assert service.manifest is None and not service.state_store.load().highest_verified_version
    page.assert_called_once_with(1)


def test_check_can_discover_signed_update_during_quota_exhaustion(service):
    service.discovery = UpdateDiscoveryService(Mock(side_effect=limited()),
                                               fetch_page=lambda _: release_page('v0.4.1'))
    service.check(manual=True)
    assert service.state == UpdateState.AVAILABLE
    assert str(service.manifest.version) == '0.4.1'


def test_index_reader_uses_only_the_repo_and_refuses_redirects():
    response = requests.Response()
    response.status_code = 302
    response._content_consumed = True
    response.headers['Location'] = 'https://example.com/'
    session = requests.Session()
    session.get = Mock(return_value=response)
    client = SecureUpdateHttpClient(NetworkPolicy('direct'), session_factory=lambda: session)
    with pytest.raises(ValueError):
        client.get_release_page(2)
    session.get.assert_called_once_with('https://github.com/kekaodeni/YTDownloader/releases?page=2',
                                        timeout=(10, 10), stream=True, allow_redirects=False)
    assert not session.trust_env and not session.auth and not session.cookies
