"""Layout contracts for the asset card and paths shown by the Quick UI."""
import pytest
from PySide6.QtCore import QPointF

from conftest import click_item, find_item, run_frames
from yt_downloader.services.media_metadata import resolve_metadata


@pytest.mark.parametrize("width", [500, 1200])
def test_empty_asset_choice_collapses_and_preserves_destination(quick_window, qapp, width, tmp_path):
    window = quick_window
    window.root.resize(width, 800)
    window._select_page(2)
    page = window.toolbox_page
    page.show_video(resolve_metadata(dict(id="one", title="Example", thumbnail="https://example.org/art.png"),
                                     "https://example.org/watch"))
    page.setField("directory", str(tmp_path))
    run_frames(qapp, 350)
    card = find_item(window, "assetCard")
    original = card.height()
    click_item(window, find_item(window, "toolboxMode-0"))
    run_frames(qapp)
    assert not find_item(window, "assetOptions").isVisible()
    assert card.height() < original - 70
    field = find_item(window, "assetDirectory")
    action = find_item(window, "toolbox-action")
    assert field.property("text") == str(tmp_path)
    assert not field.property("readOnly") and not action.isEnabled()
    assert field.mapToScene(QPointF()).y() <= action.mapToScene(QPointF()).y() + 1
    if width == 1200:
        assert abs(field.mapToScene(QPointF()).y() - action.mapToScene(QPointF()).y()) < 1
    click_item(window, find_item(window, "toolboxMode-0"))
    run_frames(qapp)
    assert action.isEnabled() and field.property("text") == str(tmp_path)


@pytest.mark.parametrize("width,theme", [(500, "dark"), (1200, "light")])
def test_ffmpeg_path_is_selectable_and_wraps(quick_window, qapp, width, theme):
    window = quick_window
    window.root.resize(width, 850)
    window.theme.set_mode(theme)
    window._select_page(3)
    window.settings_page.selectCategory(5)
    path = "D:\\程序文件\\" + "long directory\\" * 12 + "ffmpeg.exe"
    window.settings_page.update(ffmpegPath=path)
    run_frames(qapp, 400)
    field = find_item(window, "ffmpegPath")
    button = find_item(window, "copyFfmpegPath")
    assert field.property("text") == path and field.property("readOnly")
    assert field.property("selectByMouse") and button.isEnabled()
    assert field.property("contentWidth") <= field.width() - 19
    assert field.height() >= field.property("contentHeight") + 20
    assert field.x() + field.width() <= button.x() + .1
    if qapp.platformName() == "offscreen":
        # Never overwrite the system clipboard on desktop test runs.
        button.click()
        assert qapp.clipboard().text() == path
        assert not field.property("selectedText")
        qapp.clipboard().clear()


@pytest.mark.parametrize("width,reduced", [(500, False), (1200, False), (1200, True)])
def test_asset_controls_stay_put_during_interrupted_reveals(quick_window, qapp, width, reduced):
    from PySide6.QtCore import QTimer
    window = quick_window
    window.set_reduce_motion(reduced)
    window.root.resize(width, 800)
    window._select_page(2)
    page = window.toolbox_page
    page.show_video(resolve_metadata(dict(id="one", title="Example", thumbnail="https://example.org/art.png",
        subtitles={"en": [dict(ext="srt", data="Hello")]}), "https://example.org/watch"))
    run_frames(qapp, 420)
    controls = [find_item(window, name) for name in
                ("toolboxMode-0", "toolboxMode-1", "assetDirectory", "toolbox-action")]
    card = find_item(window, "assetCard")
    samples = []

    def record():
        samples.append(([item.mapToScene(QPointF()).y() for item in controls], card.height()))

    record()
    timer = QTimer()
    timer.timeout.connect(record)
    timer.start(10)
    try:
        for index in (1, 0, 1, 0, 1):
            click_item(window, controls[index])
            run_frames(qapp, 70)
        run_frames(qapp, 400)
    finally:
        timer.stop()
    assert page.state["saveCover"] and page.state["saveSubtitles"]
    assert all(max(values) - min(values) < 1 for values in zip(*(row[0] for row in samples)))
    assert samples[-1][1] > samples[0][1]
    if not reduced:
        assert len({round(h) for _, h in samples}) > 4
