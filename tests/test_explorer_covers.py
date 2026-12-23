from __future__ import annotations

import hashlib
import threading
from types import SimpleNamespace
import zipfile

import pytest

from yt_downloader.infrastructure import cover_registry as registry, cover_setup as setup
from yt_downloader.infrastructure.cover_registry import Support
from yt_downloader.services import explorer_covers as service


@pytest.fixture
def selection(tmp_path, monkeypatch):
    store = registry.CoverRegistry(tmp_path)
    values = [["old", 1], None, [0, 4]]
    monkeypatch.setattr(registry, "_read", lambda hive, path, name: values[registry.KEYS.index((path, name))])
    monkeypatch.setattr(registry, "_write", lambda index, data: values.__setitem__(index, data))
    monkeypatch.setattr(registry, "_notify", lambda: None)
    monkeypatch.setattr(store, "inspect", lambda: Support("active" if tuple(values) == registry.TARGET else "inactive"))
    return store, values


def test_preserve_later_edits_and_original_backup(selection):
    store, values = selection
    store.enable(lambda: True)
    assert tuple(values) == registry.TARGET
    saved = store.backup.read_bytes()
    store.enable(lambda: True)
    assert saved == store.backup.read_bytes()
    values[1] = ["subsequent-handler", 1]
    with pytest.raises(setup.SetupError, match="conflict"):
        store.enable(lambda: True)
    store.restore()
    assert values == [["old", 1], ["subsequent-handler", 1], [0, 4]]
    assert not store.backup.exists()


@pytest.mark.parametrize("failure", ["partial", "error", "mismatch"])
def test_setup_is_reversible_on_failure(monkeypatch, selection, failure):
    store, values = selection
    original = list(values)

    def write(i, data):
        if i == 1 and data and failure == "partial":
            raise PermissionError
        values[i] = data

    def verify():
        if failure == "error":
            raise OSError
        return False

    monkeypatch.setattr(registry, "_write", write)
    with pytest.raises((OSError, setup.SetupError)):
        store.enable(verify)
    assert values == original and not store.backup.exists()


def test_restore_rejects_modified_backup(selection):
    store, values = selection
    store.enable(lambda: True)
    store.backup.write_text('{"before":[["bad",2],null,null]}', encoding="utf8")
    with pytest.raises(setup.SetupError):
        store.restore()
    assert tuple(values) == registry.TARGET


@pytest.mark.parametrize("case", ["valid", "wrong", "truncated", "oversized", "cancel", "offline"])
def test_verified_fixed_download_and_cancel(tmp_path, monkeypatch, case):
    event = threading.Event()
    calls = []
    path = tmp_path / "example.zip"
    monkeypatch.setattr(setup, "SIZE", 4)
    monkeypatch.setattr(setup, "SHA256", hashlib.sha256(b"good").hexdigest())

    def blocks(size):
        yield b"go"
        if case == "cancel":
            event.set()
        if case == "offline":
            raise OSError
        yield {"wrong": b"oo", "truncated": b"o", "oversized": b"odd"}.get(case, b"od")

    def open_stream(url, timeout):
        calls.append(url)
        return SimpleNamespace(iter_content=blocks, close=lambda: calls.append("closed"))

    args = SimpleNamespace(open_stream=open_stream), path, event, lambda *args: None
    if case == "valid":
        setup.download(*args)
        assert path.read_bytes() == b"good"
    else:
        reason = {"offline": "network", "cancel": "cancelled"}.get(case, "integrity")
        with pytest.raises(setup.SetupError, match=reason):
            setup.download(*args)
    assert calls == [setup.URL, "closed"]


def test_stage_lzma_for_windows_installer(tmp_path, monkeypatch):
    archive = tmp_path / "original.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_LZMA) as source:
        source.mkdir("64-bit/")
        source.writestr("64-bit/IcarosThumbnailProvider.dll", b"component")
        source.writestr("Licenses/Icaros License.txt", b"license")
    monkeypatch.setattr(setup, "SIZE", archive.stat().st_size)
    monkeypatch.setattr(setup, "SHA256", hashlib.sha256(archive.read_bytes()).hexdigest())
    event = threading.Event()
    one, two = tmp_path / "one.zip", tmp_path / "two.zip"
    setup._stage_archive(archive, one, event)
    setup._stage_archive(archive, two, event)
    assert one.read_bytes() == two.read_bytes()
    with zipfile.ZipFile(one) as staged:
        assert all(item.compress_type == zipfile.ZIP_STORED for item in staged.infolist())
        assert {item.filename: staged.read(item) for item in staged.infolist()} == {
            "64-bit/IcarosThumbnailProvider.dll": b"component", "Licenses/Icaros License.txt": b"license"}
    event.set()
    with pytest.raises(setup.SetupError, match="cancelled"):
        setup._stage_archive(archive, tmp_path / "stop.zip", event)
    event.clear()
    archive.write_bytes(b"x" + archive.read_bytes()[1:])
    with pytest.raises(setup.SetupError, match="integrity"):
        setup._stage_archive(archive, tmp_path / "bad.zip", event)
    assert not (tmp_path / "bad.zip").exists()


@pytest.mark.parametrize("status,action", [("blocked", "install"), ("missing", "repair"), ("conflict", "install")])
def test_never_elevate_without_correct_consent(monkeypatch, status, action):
    svc = service.ExplorerCovers(registry=SimpleNamespace(inspect=lambda: Support(status)))
    monkeypatch.setattr(setup, "install", lambda *a: pytest.fail("unexpected setup"))
    with pytest.raises(setup.SetupError):
        svc.run(action, None, threading.Event(), lambda *a: None)


def test_uac_cancel_stops_before_associations(monkeypatch, selection):
    store, values = selection
    previous = list(values)
    monkeypatch.setattr(store, "inspect", lambda: Support("missing"))
    def declined(*args):
        raise setup.SetupError("cancelled")
    monkeypatch.setattr(setup, "install", declined)
    with pytest.raises(setup.SetupError, match="cancelled"):
        service.ExplorerCovers(store).run("install", None, threading.Event(), lambda *a: None)
    assert previous == values and not store.backup.exists()


def test_settings_support_needs_explicit_confirmation(quick_window, qapp, qtbot, monkeypatch):
    from conftest import find_item, run_frames, click_item
    support = quick_window.cover_support
    monkeypatch.setattr(support.service.registry, "inspect", lambda: Support("missing"))
    calls = []
    def run(action, target, event, progress):
        calls.append(action)
        progress("download", 33)
        event.wait(4)
        return "cancelled"
    monkeypatch.setattr(support.service, "run", run)
    quick_window._select_page(3)
    quick_window.settings_page.selectCategory(5)
    run_frames(qapp)
    assert support.state["status"] == "missing"
    assert find_item(quick_window, "coverSupportSetup").isVisible()
    support.open("setup")
    run_frames(qapp)
    assert not calls and find_item(quick_window, "supportLicense").isVisible()
    click_item(quick_window, find_item(quick_window, "supportAccept"))
    support.accept()
    qtbot.waitUntil(lambda: support.state["percent"] == 33)
    support._session.reject()
    qtbot.waitUntil(lambda: not support.state["busy"])
    assert calls == ["install"] and support.state["outcome"] == "cancelled"
    support._session.reject()
    run_frames(qapp)
    assert not quick_window.qml_warnings


def test_first_failed_mkv_offers_once_then_manual_repair(quick_window, monkeypatch, tmp_path, qtbot, qapp):
    from conftest import run_frames
    from test_thumbnail_dialog import _FakeCoverService
    from yt_downloader.ui.quick_cover import CoverSession
    media = tmp_path / "user.mkv"
    media.write_bytes(b"fixture")
    support = quick_window.cover_support
    support.preference = tmp_path / "skip"
    monkeypatch.setattr(support.service.registry, "inspect", lambda: Support("inactive", "3.3.6"))
    monkeypatch.setattr("yt_downloader.ui.quick_cover.icaros_status", lambda ext: registry.IcarosStatus.NONE)
    editor = CoverSession(media, "result", tmp_path, _FakeCoverService(), quick_window)
    editor.show()
    qtbot.waitUntil(lambda: editor.state["previewEnabled"])
    editor.generatePreview()
    qtbot.waitUntil(lambda: editor.state["applyEnabled"])
    editor.apply()
    qtbot.waitUntil(lambda: support._session is not None)
    run_frames(qapp)
    assert support.state["action"] == "repair"
    support._session.reject()
    run_frames(qapp)
    assert support.preference.is_file()
    support._dismissed = False
    support.offer(editor, automatic=True)
    assert not support._session
    editor.openExplorerSupport()
    calls = []
    def verify(action, target, event, progress):
        calls.append((action, target.media, bool(target.preview)))
        return "verified"
    monkeypatch.setattr(support.service, "run", verify)
    support.accept()
    qtbot.waitUntil(lambda: not support.state["busy"])
    assert calls == [("repair", media, True)]
    assert not editor.state["explorerNeedsSupport"]
    assert not quick_window.qml_warnings
    support._session.reject()
    editor.reject()
