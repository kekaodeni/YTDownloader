"""Exercise all supported languages and desktop densities in real Qt, offline."""
import argparse
import json
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QObject
from PySide6.QtWidgets import QApplication
from verify_quick_ui import sample_video, wait
from yt_downloader.core.models import AppSettings, DownloadProgress, DownloadRequest, ParseState, TaskStatus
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
        assert item is not None, name
        return item

    issues = []
    scenes = 0
    def check(name, *ids, write=False):
        nonlocal scenes
        wait(350 if args.quick else 150)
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
        if write:
            image.scaledToWidth(w.root.width(), Qt.SmoothTransformation).save(str(out / (name + '.png')))
        scenes += 1
    media = sample_video()
    page = w.download_page
    page.set_url(media.url)
    page.add_task(DownloadRequest("demo", media, media.formats[0], Path("D:/Videos"), media.title))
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
                check(key + '-parse', 'parseButton', 'urlInput', 'cookieManagementButton', write=args.quick)
                page.set_parse_state(ParseState.SUCCEEDED)
                page.show_video(media)
                check(key + '-panel', 'collapseResult', 'downloadButton', 'technicalSummary', write=args.quick)
                page.setPanelOpen(False)
                check(key + '-queue', 'reopenResult', 'parseButton', write=args.quick)
                w._select_page(3)
                for category in (0, 1, 2, 3, 4, 5):
                    w.settings_page.selectCategory(category)
                    check(key + f'-prefs-{category}', 'settingsScroll', write=args.quick)
                w._select_page(2)
                for category in (0, 1, 2):
                    w.toolbox_page.selectCategory(category)
                    check(key + f'-tools-{category}', 'toolboxPage', write=args.quick)
    report = dict(scenes=scenes, dpr=w.root.devicePixelRatio(), warnings=w.qml_warnings, issues=issues)
    (out / ('quick.json' if args.quick else 'matrix.json')).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out, scenes, len(issues), 'issues', len(w.qml_warnings), 'warnings', flush=True)
    w.update(allowClose=True)
    w.close()
    w.dispose()
    assert not issues and not w.qml_warnings, report


if __name__ == '__main__':
    main()
