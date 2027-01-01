"""Exercise all supported languages and desktop densities in real Qt, offline."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QObject
from PySide6.QtWidgets import QApplication
from verify_quick_ui import sample_video, wait
from yt_downloader.core.models import (
    AppSettings, DownloadProgress, DownloadRequest, HistoryRecord, ParseState,
    SubtitleTrack, TaskStatus, ThumbnailOption,
)
from yt_downloader.ui.quick_window import MainWindow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--locale', help='Focus on a specific supported locale')
    args = parser.parse_args()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow(AppSettings(download_directory="D:/Videos", auto_check_updates=False, reduce_motion=not args.quick),
                   ytdlp_version="2026.8.19", ffmpeg_description="")
    w.root.setFlag(Qt.WindowDoesNotAcceptFocus, True)
    w.root.setPosition(0, 0)
    w.show()
    out = args.output / str(round(w.root.devicePixelRatio() * 100))
    out.mkdir(exist_ok=True, parents=True)
    def find(name):
        item = w.root.findChild(QObject, name)
        if item is None:  # Repeater delegates belong to the visual tree.
            pending = [w.root.contentItem()]
            while pending:
                candidate = pending.pop()
                if candidate.objectName() == name:
                    return candidate
                pending.extend(candidate.childItems())
        assert item is not None, name
        return item

    def bounds(item):
        return item.mapRectToScene(QRectF(QPointF(), item.size()))

    issues = []
    scenes = 0
    def check(name, *ids, write=False):
        nonlocal scenes
        wait(350 if args.quick else 150)
        # A newly exposed or resized window may defer its first animation tick.
        # Don't mistake a transitional frame for the final layout.
        page = find('pageHost-' + str(w.state['page']))
        for _ in range(20):
            if page.opacity() >= 1:
                break
            wait(20)
        assert page.opacity() == 1, (name, 'page transition did not finish')
        image = w.grab()
        assert not image.isNull()
        for key in ids:
            item = find(key)
            position = item.mapToScene(QPointF())
            x, y = position.x(), position.y()
            if (not item.isVisible() or x < -1 or y < -1 or x + item.width() > w.root.width() + 1
                    or y + item.height() > w.root.height() + 1 or item.width() <= 0):
                issues.append([name, key, x, y, item.width(), item.height()])
                write = True
        if 'historyManageButton' in ids or 'historyDeleteSelected' in ids:
            managing = 'historyDeleteSelected' in ids
            bar = find('historyManagementToolbar' if managing else 'historyActions')
            right = find('historyActionGroup' if managing else 'historyManageButton')
            if abs(right.x() + right.width() - bar.width()) > 1 or right.y() + right.height() > bar.height() + 1:
                issues.append([name, 'misaligned history commands', right.x(), right.width(), bar.width()])
                write = True
            if managing and abs(find('historyManageToggle').y() - find('historyDeleteSelected').y()) > 1:
                issues.append([name, 'orphaned done button'])
                write = True
        for prefix in ('', 'toolbox-'):
            if prefix + 'parseButton' not in ids:
                continue
            parse = find(prefix + 'parseButton')
            manage = find(prefix + 'cookieManagementButton')
            toggle = find(prefix + 'useCookieSwitch')
            action, gear, switch = map(bounds, (parse, manage, toggle))
            if prefix:
                aligned = parse.size() == manage.size() and abs(action.right() - gear.right()) <= 1
            else:
                surface = bounds(find('linkSurface'))
                aligned = (all(surface.contains(rect) for rect in (bounds(find('urlInput')), action, gear, switch))
                           and action.bottom() <= min(switch.top(), gear.top())
                           and gear.right() < action.left()
                           and abs(switch.center().y() - gear.center().y()) <= 1
                           and 32 <= gear.width() <= 40 and 32 <= gear.height() <= 40)
            if not aligned or switch.right() >= gear.left():
                issues.append([name, 'mismatched actions', action.getRect(), gear.getRect(), switch.getRect()])
                write = True
        if write:
            image.scaledToWidth(w.root.width(), Qt.SmoothTransformation).save(str(out / (name + '.png')))
        scenes += 1
    media = sample_video()
    page = w.download_page
    page.set_url(media.url)
    page.add_task(DownloadRequest("demo", media, media.formats[0], Path("D:/Videos"), media.title))
    w.toolbox_page.set_url(media.url)
    cover = 'https://example.org/cover.jpg'
    w.toolbox_page.show_video(replace(
        media, thumbnails=(ThumbnailOption(cover, 1920, 1080),),
        subtitles=tuple(SubtitleTrack(lang, 'srt', '', data='Example') for lang in ('en', 'zh-CN', 'ja')),
    ))
    w.toolbox_page.set_tool_preview(cover, media.thumbnail_bytes)
    w.toolbox_page.selectToolSubtitle('zh-CN', True)
    w.history_page.set_records([
        HistoryRecord(f'h-{n}', media.video_id, media.url, media.title, Path('D:/Videos/sample.mp4'),
                      '1080p', 100_000_000, None, status, '2026-12-01 09:05')
        for n, status in enumerate((TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED))
    ])
    languages = w.i18n.languages
    if args.locale:
        languages = [lang for lang in languages if lang['locale'] == args.locale]
        if not languages:
            parser.error('Unsupported locale')
    for lang in languages[:1] if args.quick else languages:
        w.i18n.setLanguage(lang['locale'])
        for theme in ('light', 'dark'):
            w.theme.set_mode(theme)
            for width, height in ((1200, 800), (500, 560)):
                key = f"{lang['locale']}-{theme}-{width}"
                w.root.resize(width, height)
                w._select_page(0)
                page.set_parse_state(ParseState.RUNNING)
                page.update_task(DownloadProgress("demo", TaskStatus.DOWNLOADING_VIDEO, 14.81,
                                                  384000000, 2592000000, 5500000, 411))
                check(key + '-parse', 'linkSurface', 'parseButton', 'urlInput', 'useCookieSwitch',
                      'cookieManagementButton', write=args.quick)
                page.set_parse_state(ParseState.SUCCEEDED)
                page.show_video(media)
                details = 'resultMetadata' if width == 1200 else 'technicalSummary'
                check(key + '-panel', 'collapseResult', 'downloadButton', details, write=args.quick)
                page.setPanelOpen(False)
                check(key + '-queue', 'reopenResult', 'urlInput', 'taskQueueBar', write=args.quick)
                assert not find('parseButton').isVisible()
                w._select_page(1)
                check(key + '-history', 'historyHeader', 'historyList', 'historySearch',
                      'historyManageButton', 'historyMore', 'historyRowMore-h-0', write=args.quick)
                w.history_page.manage(True)
                w.history_page.selectAll(True)
                check(key + '-selection', 'historySelectAll', 'historyDeleteSelected',
                      'historyClear', 'historyManageToggle', 'historySelect-h-0', write=args.quick)
                w.history_page.manage(False)
                w.history_page.setQuery('no-match')
                check(key + '-no-matches', 'historyClearSearch', 'historyEmpty', write=args.quick)
                w.history_page.setQuery('')
                w._select_page(3)
                for category in (0, 1, 2, 3, 4, 5):
                    w.settings_page.selectCategory(category)
                    check(key + f'-prefs-{category}', 'settingsScroll', write=args.quick)
                w._select_page(2)
                # The two asset types share one page and may be selected together.
                w.toolbox_page.selectCategory(0)
                w.toolbox_page.toggleAsset(1)
                check(key + '-assets', 'toolboxNavigation', 'toolboxMode-0', 'toolboxMode-1',
                      'toolbox-parseButton', 'toolbox-cookieManagementButton', write=args.quick)
                w.toolbox_page.selectCategory(2)
                check(key + '-browser', 'toolboxNavigation', 'browser-install-guide', 'browserCompanionLoader', write=args.quick)
    report = dict(scenes=scenes, dpr=w.root.devicePixelRatio(), warnings=w.qml_warnings, issues=issues)
    (out / ('quick.json' if args.quick else 'matrix.json')).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out, scenes, len(issues), 'issues', len(w.qml_warnings), 'warnings', flush=True)
    w.update(allowClose=True)
    w.close()
    w.dispose()
    assert not issues and not w.qml_warnings, report


if __name__ == '__main__':
    main()
