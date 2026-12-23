from io import BytesIO
from threading import Event
from types import SimpleNamespace

import pytest
from PIL import Image

from conftest import click_item, find_item, run_frames
from yt_downloader.core.errors import OperationCancelled
from yt_downloader.services.media_metadata import resolve_metadata
from yt_downloader.services.toolbox_service import ToolboxService, ToolRequest


@pytest.fixture
def media():
    return resolve_metadata(dict(id='one', title='One', thumbnail='https://example.org/cover.png',
        subtitles={'en': [dict(ext='srt', data='1\n00:00:00,000 --> 00:00:01,000\nHello\n')]}),
        'https://example.org/video')


def test_toolbox_combined_action(quick_window, qapp, media, tmp_path):
    window = quick_window
    window.root.resize(1200, 850)
    window._select_page(2)
    page = window.toolbox_page
    page.show_video(media)
    page.setField('directory', str(tmp_path))
    requests = []
    page.tool_requested.connect(requests.append)
    run_frames(qapp)
    click_item(window, find_item(window, 'toolboxMode-1'))
    run_frames(qapp)
    action = find_item(window, 'toolbox-action')
    assert not action.isEnabled()
    click_item(window, find_item(window, 'toolbox-subtitle-en'))
    run_frames(qapp)
    assert action.isEnabled()
    click_item(window, action)
    assert len(requests) == 1
    request, = requests
    assert request.tool == 'both' and request.thumbnail_url == media.thumbnail_url
    assert request.subtitle_languages == ('en',) and request.output_directory == tmp_path


@pytest.mark.parametrize('failure', ['', 'thumbnail', 'subtitles', 'cancel'])
def test_toolbox_combined_files(tmp_path, media, failure):
    def fetch(url, cancel):
        if failure == 'thumbnail':
            raise OSError('offline')
        if failure == 'cancel':
            cancel.set()
        data = BytesIO()
        Image.new('RGB', (32, 18), 'blue').save(data, 'PNG')
        return data.getvalue()

    service = ToolboxService(SimpleNamespace(network_policy=None, fetch_thumbnail=fetch))
    request = ToolRequest('both', media, tmp_path, thumbnail_url=media.thumbnail_url,
                          subtitle_languages=('missing' if failure == 'subtitles' else 'en',))
    if failure == 'cancel':
        with pytest.raises(OperationCancelled):
            service.execute(request, Event())
        assert not list(tmp_path.glob('*.srt'))
        return
    result = service.execute(request, Event())
    expected = {'.png', '.srt'} - {'thumbnail': {'.png'}, 'subtitles': {'.srt'}}.get(failure, set())
    assert {path.suffix for path in result.files} == expected
    assert all(path.is_file() and path.parent == tmp_path for path in result.files)
    assert result.warning_count == int(bool(failure))



@pytest.mark.parametrize('reduced', [False, True])
def test_quick_page_changes_keep_tabs_and_choices(quick_window, qapp, media, reduced):
    window = quick_window
    page = window.toolbox_page
    window.set_reduce_motion(reduced)
    window._select_page(2)
    page.show_video(media)
    page.toggleAsset(1)
    page.selectToolSubtitle('en', True)
    run_frames(qapp)
    for index in (3, 2, 3, 2):
        click_item(window, find_item(window, f'nav-{index}'))
        run_frames(qapp, 55)
    run_frames(qapp, 350)
    assert find_item(window, 'toolboxNavigation').isVisible()
    assert not find_item(window, 'settingsNavigation').isVisible()
    assert page.state['saveCover'] and page.state['saveSubtitles']
    assert page.state['toolSubtitleLanguages'] == ['en']
    page.toggleAsset(0)
    page.toggleAsset(1)
    run_frames(qapp)
    assert not find_item(window, 'toolbox-action').isEnabled()
