"""Exercise the same incremental model used by tasks, history and subtitles."""
from random import Random

from PySide6.QtCore import QPersistentModelIndex

from test_history_repository import _record
from yt_downloader.core.models import TaskStatus
from yt_downloader.ui.quick_history import HistoryPresenter
from yt_downloader.ui.quick_state import RowModel


def test_bulk_model_changes_keep_surviving_rows_and_group_signals(qapp):
    model = RowModel()
    inserted, removed, resets = [], [], []
    model.rowsInserted.connect(lambda _, a, b: inserted.append((a, b)))
    model.rowsRemoved.connect(lambda _, a, b: removed.append((a, b)))
    model.modelReset.connect(lambda: resets.append(True))
    model.replace([dict(id=str(i)) for i in range(1200)])
    assert inserted == [(0, 1199)]
    keep = QPersistentModelIndex(model.index(600))
    model.remove_many({str(i) for i in range(1200) if i != 600})
    assert removed == [(601, 1199), (0, 599)]
    assert keep.isValid() and keep.row() == 0 and model.count == 1

    rng = Random(42)
    for version in range(50):
        ids = rng.sample(range(100), rng.randrange(80))
        ids.insert(rng.randrange(len(ids) + 1), 600)
        rows = [dict(id=str(i), version=version) for i in ids]
        model.replace(rows)
        assert model.rows == rows
        assert keep.isValid() and keep.row() == ids.index(600)
        assert keep.data(model.ItemRole) == dict(id='600', version=version)
    assert not resets


def test_history_selection_only_notifies_changed_rows(qapp, tmp_path, monkeypatch):
    page = HistoryPresenter(None)
    page.set_records([_record(tmp_path, str(i), TaskStatus.COMPLETED) for i in range(1200)])
    changes = []
    page.model.dataChanged.connect(lambda a, b, _: changes.append((a.row(), b.row())))

    def unexpected_replace(_):
        raise AssertionError('Selecting one item triggered a full rebuild')

    monkeypatch.setattr(page.model, 'replace', unexpected_replace)
    page.manage(True)
    page.toggle('211')
    assert changes == [(211, 211)] and page.state['checkedCount'] == 1
    page.selectAll(True)
    assert changes[-1] == (0, 1199) and page.state['checkedCount'] == 1200
    page.manage(False)
    assert len(changes) == 3 and not any(row['checked'] for row in page.model.rows)
