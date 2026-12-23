import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def verifier():
    spec = importlib.util.spec_from_file_location('quick_package_verifier', Path(__file__).resolve().parents[1] / 'scripts/verify_quick_package.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frozen_identity_rejects_wrong_version_or_source_before_launch(verifier, tmp_path):
    exe = tmp_path / 'YTDownloader.exe'
    exe.write_bytes(b'test-only')
    info = tmp_path / 'BUILD-INFO.json'
    info.write_text(json.dumps(dict(app_version='0.4.1', source_commit='a'*40)))
    with pytest.raises(ValueError, match='version'):
        verifier.verify_identity(exe, '0.4.2', 'a'*40)
    info.write_text(json.dumps(dict(app_version='0.4.2', source_commit='a'*40)))
    with pytest.raises(ValueError, match='source'):
        verifier.verify_identity(exe, '0.4.2', 'b'*40)
    assert verifier.verify_identity(exe, '0.4.2', 'a'*40)['app_version'] == '0.4.2'


def test_health_must_match_explicit_version_and_transaction(verifier):
    health = dict(status='ok', transaction_id='acceptance-unique', app_version='0.4.1')
    with pytest.raises(ValueError):
        verifier.verify_health(health, '0.4.2', 'acceptance-unique')
    health['app_version'] = '0.4.2'
    with pytest.raises(ValueError):
        verifier.verify_health(health, '0.4.2', 'another-transaction')
    verifier.verify_health(health, '0.4.2', 'acceptance-unique')


@pytest.mark.parametrize('relative', [False, True])
def test_frozen_verifier_writes_current_settings_schema(verifier, tmp_path, monkeypatch, relative):
    from yt_downloader.core.models import AppSettings
    from yt_downloader.services.settings_service import SettingsService

    data, videos = tmp_path/'data', tmp_path/'Videos'
    monkeypatch.chdir(tmp_path)
    verifier.write_isolated_settings(Path('data') if relative else data,
                                     Path('Videos') if relative else videos)
    payload = json.loads((data/'settings.json').read_text('utf-8'))
    assert payload['schema_version'] == AppSettings().schema_version
    assert 'codec_preference' not in payload  # profile projection, not a persisted setting
    restored = SettingsService(data/'settings.json', default_download_directory=videos).load()
    assert restored.download_directory == str(videos)
    assert restored.codec_preference == AppSettings().codec_preference
    assert not restored.auto_check_updates


@pytest.mark.parametrize('mode', ['interactive', 'preview', 'smoke', 'health'])
def test_only_interactive_startup_offers_a_clipboard_link(qapp, tmp_path, monkeypatch, mode):
    """An automatic screenshot must never include the desktop user's clipboard."""
    from unittest.mock import Mock

    from yt_downloader import app
    from yt_downloader.infrastructure.paths import AppPaths

    paths = AppPaths.discover(tmp_path / 'data')
    paths.ensure()
    clipboard = Mock()
    link = 'https://example.org/watch/clipboard-sample'
    clipboard.return_value.text.return_value = link
    monkeypatch.setattr(app, 'QGuiApplication', Mock(clipboard=clipboard))
    monkeypatch.setattr(app, 'QTimer', Mock())  # Do not quit the shared QApplication.
    controller = app.AppController(qapp, paths)
    runner = Mock()
    runner.exec.return_value = 0
    monkeypatch.setattr(app, 'create_application', lambda *args, **kwargs: (runner, controller))
    arguments = {
        'interactive': [],
        'preview': ['--render-preview', str(tmp_path / 'preview.png')],
        'smoke': ['--smoke-test'],
        'health': ['--update-health-check', 'trial', str(tmp_path / 'update-trial/startup-health.json')],
    }
    assert app.main(arguments[mode]) == 0
    if mode == 'interactive':
        clipboard.assert_called_once_with()
        assert link in controller.window.download_page.state['clipboardHint']
    else:
        clipboard.assert_not_called()
        assert not controller.window.download_page.state['clipboardHint']
