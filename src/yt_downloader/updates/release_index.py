"""Read GitHub's public Releases index when its REST quota is exhausted."""

from html.parser import HTMLParser
import json
from urllib.parse import urlsplit, parse_qs


class _Index(HTMLParser):
    def __init__(self, repo: str, page: int):
        super().__init__()
        self.path = f'/{repo}/releases'
        self.page = page
        self.route = None
        self.in_data = False
        self.anchor = ''
        self.tags: dict[str, bool] = {}
        self.in_header = False
        self.pager = False
        self.has_next = False
        self.later_page = False
        self.complete = False

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        classes = (attr.get('class') or '').split()
        if tag == 'script' and attr.get('data-target') == 'react-app.embeddedData':
            self.in_data = True
        if tag == 'section' and 'data-release-anchor' in attr:
            self.anchor = attr['data-release-anchor']
            self.in_header = True
        if self.anchor and self.in_header:
            # Do not interpret links or labels inside the release notes.
            if tag == 'select-panel' or 'markdown-body' in classes:
                self.in_header = False
            elif tag == 'a' and attr.get('href', '').startswith(self.path + '/tag/'):
                name = attr['href'].removeprefix(self.path + '/tag/')
                if self.anchor != 'release-' + name or name in self.tags:
                    raise ValueError('Conflicting release index entries')
                self.tags[name] = False
            elif tag == 'span' and 'Label' in classes:
                if 'Label--warning' in classes:
                    name = self.anchor.removeprefix('release-')
                    if name not in self.tags:
                        raise ValueError('Release badge without a tag')
                    self.tags[name] = True
                elif 'Label--success' not in classes:
                    raise ValueError('Unknown release badge')
        if 'paginate-container' in classes:
            self.pager = True
        if self.pager and tag == 'a' and not self.complete:
            url = urlsplit(attr.get('href', ''))
            number = parse_qs(url.query).get('page', [''])[0]
            if url.path not in ('', self.path) or not number.isdecimal():
                raise ValueError('Unknown release pagination')
            if int(number) > self.page:
                self.later_page = True
            if int(number) == self.page + 1:
                self.has_next = True
        if 'data-release-anchor-sentinel' in attr:
            self.complete = self.pager

    def handle_data(self, data):
        if self.in_data:
            self.route = json.loads(data)['payload']['releasesIndexRoute']

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_data = False
        if tag == 'section':
            self.anchor = ''


def release_index(html: str, repository: str, page: int) -> tuple[list[str], bool]:
    """Require matching structured data and release headings, including a full pager."""
    index = _Index(repository, page)
    index.feed(html)
    index.close()
    route = index.route
    if (not index.complete or not index.tags or not isinstance(route, dict)
            or index.later_page != index.has_next):
        raise ValueError('Incomplete GitHub release index')
    repo = route['repository']
    if (f"{repo['ownerLogin']}/{repo['name']}" != repository or route['page'] != page
            or route['selectedPage'] != 'releases' or route['filterPhrase']
            or [entry['anchorId'] for entry in route['toc']] != ['release-' + tag for tag in index.tags]):
        raise ValueError('Release index does not match the requested page')
    return [tag for tag, preview in index.tags.items() if not preview], index.has_next
