from __future__ import annotations

from pathlib import Path
import re
import tomllib

from yt_downloader import __version__


def test_package_and_runtime_versions_match() -> None:
    project_root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((project_root / "pyproject.toml").read_text(encoding="utf-8"))

    assert __version__ == "0.8.0"
    assert project["project"]["version"] == __version__
    build_script = (project_root / "scripts" / "build.ps1").read_text(encoding="utf-8")
    assert "--metadata-process-self-test" in build_script
    assert "YTDownloaderUpdater.spec" in build_script
    assert "Production update trust is not configured" in build_script
    assert 'SafePackageExtractor.validate_tree' in build_script
    assert '$RelativePath.Replace("\\", "/")' in build_script


def test_ui_and_updater_use_the_runtime_version(quick_window) -> None:
    from PySide6.QtCore import QObject
    from yt_downloader_updater.__main__ import UPDATER_VERSION

    assert UPDATER_VERSION == __version__ == "0.8.0"
    assert quick_window.state['version'] == __version__
    assert quick_window.settings_page.state['version'] == __version__
    texts = [item.property('text') for item in quick_window.root.findChildren(QObject)]
    assert quick_window.settings_page.state['version'] == UPDATER_VERSION
    assert quick_window.i18n.messages['about.version'].replace('{version}', __version__) in texts


def test_frozen_spec_includes_the_shared_translation_catalog() -> None:
    import ast

    root = Path(__file__).resolve().parents[1]
    spec = ast.parse((root / 'YTDownloader.spec').read_text(encoding='utf-8'))
    datas = next(node.value for node in spec.body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == 'datas' for target in node.targets))
    resource_literals = [node.value for node in ast.walk(datas)
                         if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    assert 'translations.json' in resource_literals
    assert 'yt_downloader/ui' in resource_literals


def test_readme_uses_stable_product_name() -> None:
    project_root = Path(__file__).resolve().parents[1]
    assert (project_root / "README.md").read_text(encoding="utf-8").startswith(
        "# YTDownloader\n"
    )


def test_readme_language_links_share_the_download_row() -> None:
    root = Path(__file__).resolve().parents[1]
    for page, link in [('README.md', '[简体中文](README.zh-CN.md)'), ('README.zh-CN.md', '[English](README.md)')]:
        text = (root / page).read_text(encoding='utf-8')
        row = next(line for line in text.splitlines() if '/releases/download/' in line)
        assert f' · {link} · ' in row, page


def test_bilingual_release_notes_keep_chinese_in_one_closed_section() -> None:
    docs = Path(__file__).resolve().parents[1] / 'docs'
    fold = '<details>\n<summary><strong>简体中文</strong></summary>'
    han = re.compile(r'[\u3400-\u9fff]')
    for path in docs.glob('release-notes-v*.md'):
        # Separate per-language files are inputs for older signed update manifests.
        if path.stem.endswith(('-zh', '-en')):
            continue
        text = path.read_text(encoding='utf-8').strip()
        english, marker, chinese = text.partition(fold)
        assert marker and text.count('<details') == text.count('</details>') == 1, path
        assert english.strip() and not han.search(english), path
        assert han.search(chinese) and chinese.endswith('</details>'), path


def test_frozen_browser_resources_exclude_development_tests() -> None:
    import ast
    root = Path(__file__).resolve().parents[1]
    spec = ast.parse((root / 'YTDownloader.spec').read_text('utf-8'))
    browser_data = [node for node in ast.walk(spec) if isinstance(node, ast.Tuple)
                    and len(node.elts) == 2 and 'browser-extension' in ast.unparse(node)]
    packaged = set()
    for node in browser_data:
        source, target = eval(compile(ast.Expression(node), '<spec browser data>', 'eval'), {'root': root})
        source = Path(source)
        files = list(source.rglob('*')) if source.is_dir() else [source]
        for file in files:
            if file.is_file():
                relative = file.relative_to(source).as_posix() if source.is_dir() else file.name
                packaged.add(target + '/' + relative)
    assert 'browser-extension/shared/popup.html' in packaged
    assert 'browser-extension/manifests/firefox.json' in packaged
    assert 'browser-extension/identity.json' in packaged
    assert not any('/tests/' in path or path.endswith('.test.mjs') for path in packaged)


def test_packaged_self_test_runs_before_qml_initialization(monkeypatch, tmp_path: Path) -> None:
    import yt_downloader.app as app_module

    class _Paths:
        cache = tmp_path / "cache"
        logs = tmp_path / "logs"

        def ensure(self) -> None:
            self.cache.mkdir()
            self.logs.mkdir()

    monkeypatch.setattr(app_module.AppPaths, "discover", staticmethod(lambda: _Paths()))
    monkeypatch.setattr(app_module, "configure_logging", lambda _path: None)
    monkeypatch.setattr(app_module, "FfmpegService", lambda: object())
    monkeypatch.setattr(app_module, "find_tool", lambda _name: None)
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(app_module, "run_packaged_self_test", lambda **kwargs: calls.append(kwargs))
    monkeypatch.setattr(
        app_module,
        "create_application",
        lambda _argv: (_ for _ in ()).throw(AssertionError("QML must not initialize for --self-test")),
    )

    assert app_module.main(["--self-test"]) == 0
    assert calls and calls[0]["cache_directory"] == tmp_path / "cache"
