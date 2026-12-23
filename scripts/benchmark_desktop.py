"""Compare the real Qt Quick shell on the same desktop, offline, with no profile writes."""
import argparse
import json
import statistics
import subprocess
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from verify_quick_ui import sample_video, wait
from yt_downloader import __version__
from yt_downloader.core.models import AppSettings, DownloadProgress, DownloadRequest, ParseState, TaskStatus
from yt_downloader.ui.quick_window import MainWindow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--inline", action="store_true", help="Measure and record the UI2 inline transitions.")
    parser.add_argument("--steady-idle", action="store_true",
                        help="Record four extra 2.5 s idle intervals after the initial warm-up.")
    parser.add_argument("--repeat-navigation", type=int, default=1,
                        help="Cycle navigation to measure pooled frame intervals per destination.")
    args = parser.parse_args()
    if args.repeat_navigation < 1:
        parser.error("repeat-navigation must be positive")
    out = args.output / __version__
    out.mkdir(parents=True, exist_ok=True)
    process = psutil.Process()
    start = time.perf_counter()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow(AppSettings(download_directory="D:/Videos", auto_check_updates=False, language="zh-CN"),
                   ytdlp_version="2026.8.19", ffmpeg_description="")
    w.theme.set_mode("light")
    frames = []
    def stamp():
        frames.append(time.perf_counter())
    w.root.frameSwapped.connect(stamp, Qt.QueuedConnection if args.capture else Qt.DirectConnection)
    if args.capture:
        w.root.setFlag(Qt.WindowStaysOnTopHint, True)
    w.show()
    w.root.raise_()
    w.root.requestActivate()
    if args.capture:
        wait(150)
        w.root.resize(1200, 800)
    wait(950)
    stats = dict(version=__version__, platform=app.platformName(), dpr=w.root.devicePixelRatio(),
                 refresh=w.root.screen().refreshRate(), first_frame_ms=round((frames[0]-start)*1000, 1))
    process.cpu_percent()
    wait(2500)
    stats.update(idle_cpu=process.cpu_percent(), rss_mib=round(process.memory_info().rss / 1048576, 2))
    if args.steady_idle:
        idle = []
        for _ in range(4):
            before = len(frames)
            process.cpu_percent()
            wait(2500)
            idle.append(dict(cpu=process.cpu_percent(), frames=len(frames) - before,
                             rss_mib=round(process.memory_info().rss / 1048576, 2)))
        stats.update(idle_intervals=idle, steady_cpu=round(statistics.mean(i['cpu'] for i in idle), 2),
                     steady_rss_mib=round(statistics.mean(i['rss_mib'] for i in idle), 2))
    page = w.download_page
    media = sample_video()
    page.set_url(media.url)
    page.add_task(DownloadRequest("demo", media, media.formats[0], Path("D:/Videos"), media.title))
    observations = []
    tick = QTimer()
    begin = time.perf_counter()
    def advance():
        elapsed = time.perf_counter() - begin
        size = int(188_900_000 + elapsed * 5_300_000)
        rate = (5_100_000, None, 7_500_000, 4_400_000, 5_000_000)[int(elapsed * 10) % 5]
        page.update_task(DownloadProgress("demo", TaskStatus.DOWNLOADING_VIDEO,
                         size / 24000000, size, 2400000000, rate, 436))
        if args.capture:
            values = page.cards["demo"].values
            observations.append(dict(elapsed=round(elapsed, 3), downloaded=size, raw=rate,
                                     display=values["speed"], eta=values.get("etaTime", values.get("eta"))))
    advance()
    tick.timeout.connect(advance)
    tick.start(100)
    wait(420)
    if args.capture:
        wait(400)
    def shot(name):
        if args.capture:
            if not w.root.isExposed():
                raise RuntimeError("Recording window is not exposed at " + name)
            assert (w.root.width(), w.root.height()) == (1200, 800)
            assert w.grab().scaledToWidth(1200, Qt.SmoothTransformation).save(str(out / (name + ".png")))
    shot("queue")
    video = None
    capture = QTimer()
    if args.capture:
        video = subprocess.Popen([str(Path("vendor/tools/ffmpeg/ffmpeg.exe").resolve()), "-loglevel", "error",
            "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "1200x800", "-r", "25", "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            str(out / "demo.mp4")], stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        def record():
            image = w.grab().scaled(1200, 800).convertToFormat(QImage.Format_ARGB32)
            video.stdin.write(image.constBits())
        capture.setTimerType(Qt.PreciseTimer)
        capture.timeout.connect(record)
        capture.start(40)
    measurements = {}
    intervals = {}
    def measure(name, duration):
        frames.clear()
        wait(duration)
        times = frames.copy()
        gaps = sorted(1000 * (y - x) for x, y in zip(times, times[1:]))
        if gaps:
            samples = intervals.setdefault(name, [])
            samples.extend(gaps)
            gaps = sorted(samples)
            measurements[name] = dict(frames=len(times) + measurements.get(name, {}).get('frames', 0), p95=round(gaps[int(len(gaps)*.95)], 2),
                                      median=round(statistics.median(gaps), 2), max=round(max(gaps), 2))
    wait(380)
    page.set_parse_state(ParseState.RUNNING)
    wait(260)
    measure("parse", 2500)
    shot("parse")
    page.set_parse_state(ParseState.IDLE)
    page.show_video(media)
    if args.inline:
        measure("expand", 265)
        wait(415)
    else:
        wait(680)
    shot("result")
    wait(520)
    if args.inline:
        page.setAdvancedToggle('advancedExpanded', True)
        measure('advanced', 225)
        wait(320)
        shot("advanced")
        page.setAdvancedToggle('advancedExpanded', False)
        wait(380)
    if hasattr(page, 'setPanelOpen'):
        page.setPanelOpen(False)
    if args.inline:
        measure("collapse", 205)
        wait(195)
    else:
        wait(400)
    tick.stop()
    for cycle in range(args.repeat_navigation):
        if cycle:
            w._select_page(0)
            wait(455)
        for step, index in enumerate((1, 2, 3, 0, 3), 1):
            w._select_page(index)
            measure("page-" + str(step), 245)
            wait(210)
        for index in (1, 2, 3, 4, 5, 0):
            w.settings_page.selectCategory(index)
            measure("settings-" + str(index), 204)
            wait(135)
    shot("settings")
    w.theme.set_mode("dark")
    w._select_page(0)
    wait(450)
    shot("dark")
    if video:
        capture.stop()
        (out / "samples.json").write_text(json.dumps(observations, ensure_ascii=False, indent=2), encoding="utf-8")
        video.stdin.close()
        assert video.wait() == 0
    if args.inline:
        stats.update(mica_requested=bool(w.root.property("mica")))
    stats.update(animations=measurements, warnings=w.qml_warnings, exposed=w.root.isExposed())
    if not args.capture and (len(measurements) != (15 if args.inline else 12) or any(case["frames"] < 4 for case in measurements.values())):
        raise RuntimeError(f"Incomplete frame trace. Check window visibility. {stats}")
    if not args.capture:
        stats['navigation_repeats'] = args.repeat_navigation
        (out / "intervals.json").write_text(json.dumps(intervals), encoding='utf-8')
    path = out / ("recording.json" if args.capture else "metrics.json")
    path.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(stats)
    w.update(allowClose=True)
    w.close()
    w.dispose()


if __name__ == "__main__":
    main()
