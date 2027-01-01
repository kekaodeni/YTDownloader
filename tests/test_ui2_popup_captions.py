"""Regression cases for fast option hover, source captions and inline cover size."""
from dataclasses import replace
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from test_download_service import _request
from test_subtitles import _presenter
from yt_downloader.services.download_options import prepare_request
from yt_downloader.services.media_metadata import resolve_metadata
from yt_downloader.services.subtitle_service import select_tracks
from yt_downloader.ui.quick_toolbox import ToolboxPresenter


@pytest.mark.parametrize('theme', ['light', 'dark'])
@pytest.mark.parametrize('combo_name', ['languageCombo', 'formatCombo'])
def test_option_hover_never_flashes_darker_than_both_endpoints(
        quick_window, qapp, tmp_path, theme, combo_name):
    w = quick_window
    w.theme.set_mode(theme)
    if combo_name == 'languageCombo':
        w._select_page(3)
    else:
        media = _request(tmp_path).video
        formats = tuple(replace(media.formats[0], label=f'{h}p', height=h, video_format_id=str(h),
                                format_selector=str(h)) for h in [1080, 720, 480, 360])
        w.download_page.show_video(replace(media, formats=formats))
        w.download_page.selectFormat(0)
    run_frames(qapp, 360)
    combo = find_item(w, combo_name)
    click_item(w, combo)
    run_frames(qapp, 240)
    row = find_item(w, combo_name + '-option-1')
    other = find_item(w, combo_name + '-option-2')
    view = find_item(w, 'options-' + combo_name)
    initial = view.property('contentY')
    base, hover = (QColor(w.theme.state[key]).getRgb()[:3] for key in ('elevated', 'subtle'))
    def move(item):
        QTest.mouseMove(w.root, item.mapToScene(QPointF(item.width() * .6, item.height() / 2)).toPoint())

    move(other)
    run_frames(qapp, 150)
    bg = row.property('background')
    samples = []
    def sample():
        color = bg.property('color')
        alpha = color.alphaF() * bg.opacity()
        samples.append(tuple(round(c * alpha + b * (1 - alpha))
                             for b, c in zip(base, color.getRgb()[:3])))

    bg.colorChanged.connect(sample)
    w.root.frameSwapped.connect(sample)
    try:
        for target, duration, end in [(row, 120, hover), (other, 30, None),
                                      (row, 35, None), (other, 120, base)]:
            move(target)
            run_frames(qapp, duration)
            sample()
            if end is not None:
                # A busy render loop may not have presented the final frame yet.
                for _ in range(12):
                    if samples[-1] == end:
                        break
                    run_frames(qapp, 20)
                    sample()
                assert samples[-1] == end
    finally:
        bg.colorChanged.disconnect(sample)
        w.root.frameSwapped.disconnect(sample)
    assert hover in samples and samples[-1] == base
    assert all(min(b, h) - 1 <= c <= max(b, h) + 1
               for rgb in samples for b, h, c in zip(base, hover, rgb)), samples
    assert combo.property('currentIndex') == 0
    assert view.property('contentY') == pytest.approx(initial, abs=.1)


def test_youtube_auto_languages_exclude_translation_copies_and_keep_formats(qapp, tmp_path):
    captions = {}
    languages = ['en', 'id', 'ja', 'ko', 'zh-Hant']
    for lang in languages:
        base = f'https://www.youtube.com/api/timedtext?lang={lang}&kind=asr'
        native = [dict(ext=ext, url=base + '&fmt=' + ext) for ext in ('json3', 'ttml', 'vtt')]
        captions[lang + '-orig'] = native
        captions.setdefault(lang, []).extend(native)
        for target in ('en', 'ja', 'fr', 'es'):
            if lang != target:
                captions.setdefault(target, []).append(dict(ext='vtt', url=base + '&tlang=' + target))
    media = resolve_metadata(dict(extractor_key='Youtube', automatic_captions=captions),
                             'https://www.youtube.com/watch?v=preview0001')
    assert {t.language for t in media.automatic_captions} == set(languages)
    assert len(media.automatic_captions) == len(languages) * 3
    assert all('tlang=' not in t.url for t in media.automatic_captions)
    download = _presenter(tmp_path)
    download.show_video(media)
    download.setSubtitleOption('enabled', True)
    state = download.state
    assert state['subtitleCapability'] == 'AUTO_ONLY'
    assert set(state['subtitleLanguages']) == set(languages)
    assert '5' in state['subtitleAutoStatus'] and '15' not in state['subtitleAutoStatus']
    request = replace(_request(tmp_path), video=media, subtitle_auto=True, subtitle_enabled=True,
                      subtitle_languages=tuple(state['subtitleLanguages']))
    assert [t.extension for t in select_tracks(request)] == ['vtt'] * 5
    old = replace(request, video=replace(_request(tmp_path).video, extractor_key='Youtube',
                                         automatic_captions=media.automatic_captions),
                  subtitle_languages=('ja-orig', 'en', 'ja', 'fr'))
    assert prepare_request(old).subtitle_languages == ('ja', 'en')
    tool = ToolboxPresenter(str(tmp_path), SimpleNamespace(add=lambda _: ''))
    tool.show_video(media)
    tool.setIncludeAuto(True)
    assert {r['code'] for r in tool.subtitleEntries.rows} == set(languages)


def test_counts_ignore_formats_and_non_youtube_captions_stay_intact(qapp, tmp_path):
    tracks = [dict(ext='srt', data='text'), dict(ext='vtt', url='https://example.org/x?tlang=de')]
    media = resolve_metadata(dict(extractor='other', subtitles={'fr': tracks},
                                  automatic_captions={'de-orig': tracks}), 'https://example.org/x')
    assert [t.language for t in media.automatic_captions] == ['de-orig', 'de-orig']
    download = _presenter(tmp_path)
    download.show_video(media)
    assert '1' in download.state['subtitleManualStatus']
    assert '1' in download.state['subtitleAutoStatus']


def test_larger_cover_and_visible_submit_while_resizing(quick_window, qapp, tmp_path):
    w = quick_window
    w.download_page.show_video(_request(tmp_path).video)
    for width, height, minimum in [(1200, 800, 272), (500, 560, 120), (900, 680, 180)]:
        w.root.resize(width, height)
        run_frames(qapp, 360)
        cover = find_item(w, 'resultCover')
        assert cover.width() >= minimum
        assert cover.height() == pytest.approx(cover.width() * 9 / 16, abs=1)
        button = find_item(w, 'downloadButton')
        view = find_item(w, 'taskList')
        assert 0 <= button.mapToItem(view, QPointF()).y() <= view.height() - button.height() + 1


def test_aligned_result_subtitle_choices_survive_reopen(quick_window, qapp, tmp_path):
    w = quick_window
    page = w.download_page
    langs = ['en', 'id', 'ja', 'ko']
    tracks = resolve_metadata(dict(extractor_key='Youtube', automatic_captions={
        code: [dict(ext='vtt', data='WEBVTT')] for code in langs
    }), 'https://www.youtube.com/watch?v=preview0001').automatic_captions
    media = replace(_request(tmp_path).video, automatic_captions=tracks,
                    title='Example title ' * 12)
    page.show_video(media)
    run_frames(qapp, 380)
    cover = find_item(w, 'resultCover')
    corner = cover.mapToScene(QPointF(cover.width(), cover.height()))
    for name in ('videoTitle', 'formatSelectionHint', 'modeCombo', 'formatCombo'):
        it = find_item(w, name)
        assert it.mapToScene(QPointF()).x() > corner.x()
    before_edit = find_item(w, 'downloadPanel').height()
    directory = find_item(w, 'directoryInput')
    assert directory.isVisible() and directory.isEnabled()
    filename = find_item(w, 'filenameInput')
    assert filename.isVisible()
    assert filename.mapToScene(QPointF()).y() > corner.y()
    assert filename.mapToScene(QPointF()).x() == pytest.approx(
        find_item(w, 'directoryInput').mapToScene(QPointF()).x(), abs=1)
    toggle = find_item(w, 'advancedOptionsToggle')
    assert toggle.mapToScene(QPointF(toggle.width(), 0)).x() == pytest.approx(
        filename.mapToScene(QPointF(filename.width(), 0)).x(), abs=1)
    click_item(w, filename)
    assert filename.hasActiveFocus()
    click_item(w, directory)
    assert directory.hasActiveFocus()
    assert find_item(w, 'downloadPanel').height() == pytest.approx(before_edit, abs=1)
    click_item(w, find_item(w, 'subtitleEnabled'))
    run_frames(qapp, 240)
    grid = find_item(w, 'subtitleTracks')
    assert grid.property('count') == 4
    assert grid.property('contentHeight') <= grid.height() + 1
    click_item(w, find_item(w, 'subtitleTrack-id'))
    run_frames(qapp, 160)
    assert page.state['subtitleLanguages'] == ['en', 'ja', 'ko']
    page.setPanelOpen(False)
    run_frames(qapp, 240)
    click_item(w, find_item(w, 'reopenResult'))
    run_frames(qapp, 340)
    assert filename.isVisible() and directory.isVisible()
    assert not find_item(w, 'subtitleTrack-id').property('checked')
    assert find_item(w, 'subtitleTrack-ko').property('checked')
