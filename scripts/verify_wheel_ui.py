"""Measure real Qt wheel dispatch, settled position and time after the last event."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from PySide6.QtCore import QObject, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication

from verify_quick_ui import sample_video, wait
from yt_downloader.core.models import AppSettings, DownloadRequest
from yt_downloader.ui.quick_window import MainWindow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    window = MainWindow(AppSettings(download_directory=str(args.output.resolve()), auto_check_updates=False),
                        ytdlp_version='test', ffmpeg_description='test')
    window.root.setFlag(Qt.WindowDoesNotAcceptFocus, True)
    window.show()
    video = sample_video()
    for row in range(32):
        window.download_page.add_task(DownloadRequest(str(row), video, video.formats[0], args.output, 'test'))
    wait(700)
    view = window.root.findChild(QObject, 'taskList')
    assert view.property('contentHeight') - view.height() > 2000
    point = view.mapToScene(QPointF(110, 160))

    def dispatch(angle, pixels=0):
        event = QWheelEvent(point, window.root.mapToGlobal(point.toPoint()),
                            QPoint(0, pixels), QPoint(0, angle), Qt.NoButton, Qt.NoModifier,
                            Qt.ScrollUpdate if pixels else Qt.NoScrollPhase, False)
        app.sendEvent(window.root, event)

    def position():
        return view.property('contentY') - view.property('originY')

    samples = []
    for count, angle, interval in ((1, 120, 0), (5, 120, 20), (10, 120, 20),
                                    (10, 120, 50), (10, 120, 90), (40, 30, 8), (1, 1200, 0)):
        view.setProperty('contentY', view.property('originY'))
        wait(180)
        start = position()
        expected = count * angle * 88 / 120
        for index in range(count):
            if index:
                wait(interval)
            dispatch(-angle)
        last = perf_counter()
        while abs(position() - start - expected) > 2 and perf_counter() - last < .5:
            wait(4)
        settle = 1000 * (perf_counter() - last)
        wait(190)
        travelled = position() - start
        dispatch(0, 17)
        pixel_step = position() - start - travelled
        samples.append(dict(count=count, angle=angle, interval_ms=interval, expected=expected,
                            actual=round(travelled, 2), settle_2px_ms=round(settle, 1),
                            pixel_step=round(pixel_step, 2)))
    report = dict(platform=app.platformName(), dpr=window.root.devicePixelRatio(),
                  hz=window.root.screen().refreshRate(), results=samples, warnings=window.qml_warnings)
    (args.output / 'wheel.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    window.update(allowClose=True)
    window.close()
    window.dispose()
    print(report)
    assert not report['warnings']
    assert all(abs(s['actual'] - s['expected']) <= 2 and abs(s['pixel_step'] + 17) <= 1 for s in samples)


if __name__ == '__main__':
    main()
