from dataclasses import replace
from types import SimpleNamespace

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from conftest import click_item, find_item, run_frames
from test_history_repository import _record
from yt_downloader.core.models import TaskStatus
from yt_downloader.ui.quick_history import HistoryPresenter


def sample_records(tmp_path):
    return [
        replace(_record(tmp_path, 'first', TaskStatus.COMPLETED), title='Coastline 日出', source_site='YouTube',
                file_path=tmp_path / 'Ocean.MKV', created_at='2025-10-02T12:00:00', playlist_title='Nature'),
        replace(_record(tmp_path, 'second', TaskStatus.FAILED), title='Test record', quality_label='720p'),
        replace(_record(tmp_path, 'running', TaskStatus.DOWNLOADING_VIDEO), title='Coastline 月光'),
    ]


def test_filtered_select_all_and_delete_only_act_on_visible_terminal_records(qapp, tmp_path):
    prompts, deleted = [], []
    page = HistoryPresenter(SimpleNamespace(confirm=lambda *args, **_: prompts.append(args)))
    page.delete_many_requested.connect(deleted.append)
    records = sample_records(tmp_path)
    page.set_records(records)
    page.select('second')
    page.manage(True)
    page.selectAll(True)
    page.setQuery('coastLINE')
    assert page.state['checkedCount'] == 1 and not page.selected_record()
    assert page.model.count == 2 and page.state['totalCount'] == 3
    page.toggle('second')
    page.selectAll(True)
    page.clearTerminal()
    assert not prompts
    page.deleteChecked()
    prompts.pop()[3](True)
    assert deleted == [('first',)]
    for term in ['yOuTuBe 日出', 'OCean', '2025-10', 'Nature １０８０Ｐ']:
        page.setQuery(term)
        assert page.model.count == 1 and page.model.get(0)['id'] == 'first'
    page.setQuery('720p')
    assert not page.state['checkedCount']
    page.select('second')
    assert page.state['selectedIndex'] == 0
    page.set_records([replace(records[1], quality_label='144p')])
    assert page.model.count == 0 and not page.selected_record()
    page.setQuery('')
    assert page.model.count == 1 and not page.state['filtered']


def test_history_find_shortcut_clear_and_management(quick_window, qapp, tmp_path):
    w = quick_window
    w.root.resize(500, 580)
    page = w.history_page
    page.set_records(sample_records(tmp_path))
    w._select_page(1)
    run_frames(qapp)
    field = find_item(w, 'historySearch')
    QTest.keyClick(w.root, Qt.Key_F, Qt.ControlModifier)
    assert field.hasActiveFocus()
    for key in (Qt.Key_T, Qt.Key_E, Qt.Key_S, Qt.Key_T):
        QTest.keyClick(w.root, key)
    run_frames(qapp)
    assert page.model.count == 1 and page.model.get(0)['id'] == 'second'
    QTest.keyClick(w.root, Qt.Key_Return)
    assert page.selected_record().task_id == 'second'
    click_item(w, find_item(w, 'historyManageButton'))
    run_frames(qapp)
    assert not find_item(w, 'historyClear').isVisible()
    click_item(w, find_item(w, 'historyClearSearch'))
    run_frames(qapp)
    assert page.model.count == 3 and find_item(w, 'historyClear').isVisible()
    assert field.hasActiveFocus()
    QTest.keyClick(w.root, Qt.Key_Z)
    run_frames(qapp)
    assert find_item(w, 'historyEmpty').isVisible()
    QTest.keyClick(w.root, Qt.Key_Escape)
    assert not page.state['query'] and page.model.count == 3


def test_address_shortcut_selects_only_current_page(quick_window, qapp):
    w = quick_window
    for index, presenter, name in ((0, w.download_page, 'urlInput'), (2, w.toolbox_page, 'toolbox-urlInput')):
        presenter.set_url('https://example.org/test')
        w._select_page(index)
        run_frames(qapp)
        QTest.keyClick(w.root, Qt.Key_L, Qt.ControlModifier)
        field = find_item(w, name)
        assert field.hasActiveFocus()
        assert field.property('selectedText') == presenter.state['url']


def test_matching_query_does_not_probe_selected_file_for_every_character(qapp, tmp_path, monkeypatch):
    page = HistoryPresenter(None)
    rows = sample_records(tmp_path)
    rows[0].file_path.touch()
    page.set_records(rows)
    page.select('first')
    assert page.state['fileExists']
    with monkeypatch.context() as patch:
        def no_probe(path):
            raise AssertionError(f'File check while typing: {path}')

        patch.setattr(type(tmp_path), 'is_file', no_probe)
        for term in ('c', 'co', 'coa', 'coast', 'coastline 日出'):
            page.setQuery(term)
            assert page.selected_record() == rows[0] and page.state['fileExists']
    available = []
    page.open_file_requested.connect(available.append)
    page.action('open')
    assert available == [str(rows[0].file_path)]


def test_history_menu_closes_when_its_row_is_filtered_out(quick_window, qapp, tmp_path):
    w = quick_window
    page = w.history_page
    page.set_records(sample_records(tmp_path))
    w._select_page(1)
    run_frames(qapp)
    click_item(w, find_item(w, 'historyRowMore-first'))
    run_frames(qapp)
    menu = find_item(w, 'historyMenu')
    assert menu.property('visible') and page.state['selectedId'] == 'first'
    page.setQuery('720p')
    run_frames(qapp)
    assert not menu.property('visible')
    assert page.model.count == 1 and not page.selected_record()
