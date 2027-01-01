"""SQLite-backed history for tasks created by this application only."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import json
from typing import Iterator

from yt_downloader.core.models import HistoryRecord, TaskStatus


_TERMINAL_VALUES = (
    TaskStatus.COMPLETED.value,
    TaskStatus.FAILED.value,
    TaskStatus.CANCELLED.value,
)


@dataclass(frozen=True, slots=True)
class HistoryDeleteResult:
    deleted_count: int
    retained_count: int


class HistoryRepository:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=10000")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _migrate(self) -> None:
        with self._connection() as connection:
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if version == 0:
                connection.executescript("""
                    CREATE TABLE downloads (
                        task_id TEXT PRIMARY KEY,
                        video_id TEXT NOT NULL,
                        url TEXT NOT NULL,
                        title TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        quality_label TEXT NOT NULL,
                        file_size INTEGER,
                        thumbnail_path TEXT,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        completed_at TEXT,
                        error_summary TEXT
                    );
                    CREATE INDEX idx_downloads_created_at ON downloads(created_at DESC);
                    PRAGMA user_version=1;
                """)
                version = 1
            if version not in {1, 2, 3}:
                raise RuntimeError(f"Unsupported history database version: {version}")
            has_extension = connection.execute("SELECT 1 FROM sqlite_master WHERE name='history_extension'").fetchone()
            revision = connection.execute('SELECT revision FROM history_extension').fetchone()[0] if has_extension else 0
            if revision == 4:
                return
            if revision:
                raise RuntimeError(f'Unsupported history extension: {revision}')
            backup = self.database_path.with_suffix(self.database_path.suffix + f'.v{version}.bak')
            if not backup.exists():
                with sqlite3.connect(backup) as destination:
                    connection.backup(destination)
            connection.execute('BEGIN IMMEDIATE')
            if version == 1:
                self._migrate_media_fields(connection)
            if version in {1, 2}:
                for field, default in (('subtitle_languages', '[]'), ('subtitle_format', 'srt')):
                    connection.execute(f"ALTER TABLE downloads ADD COLUMN {field} TEXT NOT NULL DEFAULT '{default}'")
                for field in ('subtitle_embedded', 'subtitle_auto_used'):
                    connection.execute(f'ALTER TABLE downloads ADD COLUMN {field} INTEGER NOT NULL DEFAULT 0')
            for field in ('extractor', 'source_site', 'playlist_id', 'playlist_title', 'batch_id'):
                connection.execute(f"ALTER TABLE downloads ADD COLUMN {field} TEXT NOT NULL DEFAULT ''")
            connection.execute('CREATE TABLE history_extension (revision INTEGER NOT NULL)')
            connection.execute('INSERT INTO history_extension VALUES (4)')
            # The legacy core remains fully compatible: v0.4.2 uses named columns
            # and ignores extensions. Keep it readable after an installation rollback.
            connection.execute('PRAGMA user_version=1')

    @staticmethod
    def _migrate_media_fields(connection):
        for field, default in (('media_mode', 'video_audio'), ('audio_codec', 'original'),
                               ('audio_bitrate', 'original'), ('container', '')):
            connection.execute(f"ALTER TABLE downloads ADD COLUMN {field} TEXT NOT NULL DEFAULT '{default}'")

    def upsert(self, record: HistoryRecord) -> None:
        self.upsert_many((record,))

    def upsert_many(self, records) -> None:
        """Publish the whole submission, or none of it, before any worker starts."""
        with self._connection() as connection:
            for record in records:
                self._write_record(connection, record)

    def cancel_pending_batch(self, batch_id: str) -> None:
        """Handle a stop request racing a collection commit before queue admission."""
        if not batch_id:
            raise ValueError("A batch ID is required")
        with self._connection() as connection:
            connection.execute("UPDATE downloads SET status=? WHERE batch_id=? AND status=?",
                               (TaskStatus.CANCELLED.value, batch_id, TaskStatus.PENDING.value))

    @staticmethod
    def _write_record(connection: sqlite3.Connection, record: HistoryRecord) -> None:
        connection.execute("""
            INSERT INTO downloads (
                task_id, video_id, url, title, file_path, quality_label,
                file_size, thumbnail_path, status, created_at, completed_at, error_summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(task_id) DO UPDATE SET
                video_id=excluded.video_id,
                url=excluded.url,
                title=excluded.title,
                file_path=excluded.file_path,
                quality_label=excluded.quality_label,
                file_size=excluded.file_size,
                thumbnail_path=excluded.thumbnail_path,
                status=excluded.status,
                completed_at=excluded.completed_at,
                error_summary=excluded.error_summary
        """, (
            record.task_id, record.video_id, record.url, record.title,
            str(record.file_path), record.quality_label, record.file_size,
            str(record.thumbnail_path) if record.thumbnail_path else None,
            record.status.value, record.created_at, record.completed_at,
            record.error_summary,
        ))
        connection.execute('UPDATE downloads SET media_mode=?, audio_codec=?, audio_bitrate=?, container=? WHERE task_id=?',
                           (record.media_mode, record.audio_codec, record.audio_bitrate, record.container, record.task_id))
        connection.execute('UPDATE downloads SET subtitle_languages=?, subtitle_format=?, subtitle_embedded=?, subtitle_auto_used=? WHERE task_id=?',
                           (json.dumps(record.subtitle_languages), record.subtitle_format, record.subtitle_embedded, record.subtitle_auto_used, record.task_id))
        connection.execute('UPDATE downloads SET extractor=?, source_site=?, playlist_id=?, playlist_title=?, batch_id=? WHERE task_id=?',
                           (record.extractor, record.source_site, record.playlist_id, record.playlist_title, record.batch_id, record.task_id))

    def update_media_identity(self, task_id, media, option):
        from urllib.parse import urlsplit
        with self._connection() as connection:
            connection.execute('UPDATE downloads SET title=?, extractor=?, source_site=?, quality_label=?, container=? WHERE task_id=?',
                               (media.title, media.extractor, urlsplit(media.webpage_url or media.url).hostname or '',
                                option.label, option.final_ext, task_id))

    def update_subtitle_result(self, task_id, *, embedded, automatic):
        with self._connection() as connection:
            connection.execute('UPDATE downloads SET subtitle_embedded=?, subtitle_auto_used=? WHERE task_id=?',
                               (embedded, automatic, task_id))

    def update_status(
        self,
        task_id: str,
        status: TaskStatus,
        *,
        file_path: str | Path | None = None,
        file_size: int | None = None,
        completed_at: str | None = None,
        error_summary: str | None = None,
    ) -> None:
        fields = ["status=?", "completed_at=?", "error_summary=?"]
        values: list[object] = [status.value, completed_at, error_summary]
        if file_path is not None:
            fields.append("file_path=?")
            values.append(str(file_path))
        if file_size is not None:
            fields.append("file_size=?")
            values.append(file_size)
        values.append(task_id)
        with self._connection() as connection:
            connection.execute(f"UPDATE downloads SET {', '.join(fields)} WHERE task_id=?", values)

    def update_thumbnail(self, task_id: str, thumbnail_path: str | Path | None) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE downloads SET thumbnail_path=? WHERE task_id=?",
                (str(thumbnail_path) if thumbnail_path else None, task_id),
            )

    def mark_interrupted(self) -> int:
        terminal = (TaskStatus.COMPLETED.value, TaskStatus.FAILED.value, TaskStatus.CANCELLED.value)
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE downloads SET status=?, error_summary=? WHERE status NOT IN (?, ?, ?)",
                (TaskStatus.CANCELLED.value, "上次运行中断", *terminal),
            )
            return int(cursor.rowcount)

    def get(self, task_id: str) -> HistoryRecord | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM downloads WHERE task_id=?", (task_id,)).fetchone()
        return self._from_row(row) if row else None

    def delete(self, task_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM downloads WHERE task_id=?", (task_id,))
            return cursor.rowcount > 0

    def delete_many(self, task_ids: tuple[str, ...] | list[str]) -> HistoryDeleteResult:
        unique_ids = tuple(dict.fromkeys(str(task_id) for task_id in task_ids if task_id))
        if not unique_ids:
            return HistoryDeleteResult(0, 0)
        placeholders = ",".join("?" for _ in unique_ids)
        terminal_placeholders = ",".join("?" for _ in _TERMINAL_VALUES)
        with self._connection() as connection:
            cursor = connection.execute(
                f"DELETE FROM downloads WHERE task_id IN ({placeholders}) "
                f"AND status IN ({terminal_placeholders})",
                (*unique_ids, *_TERMINAL_VALUES),
            )
            deleted = max(0, int(cursor.rowcount))
        return HistoryDeleteResult(deleted, len(unique_ids) - deleted)

    def clear_terminal(self) -> HistoryDeleteResult:
        placeholders = ",".join("?" for _ in _TERMINAL_VALUES)
        with self._connection() as connection:
            cursor = connection.execute(
                f"DELETE FROM downloads WHERE status IN ({placeholders})",
                _TERMINAL_VALUES,
            )
            deleted = max(0, int(cursor.rowcount))
            retained = int(connection.execute("SELECT COUNT(*) FROM downloads").fetchone()[0])
        return HistoryDeleteResult(deleted, retained)

    def list_records(self, *, limit: int = 500) -> list[HistoryRecord]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM downloads ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._from_row(row) for row in rows]

    @staticmethod
    def _from_row(row: sqlite3.Row) -> HistoryRecord:
        return HistoryRecord(
            task_id=row["task_id"],
            video_id=row["video_id"],
            url=row["url"],
            title=row["title"],
            file_path=Path(row["file_path"]),
            quality_label=row["quality_label"],
            file_size=row["file_size"],
            thumbnail_path=Path(row["thumbnail_path"]) if row["thumbnail_path"] else None,
            status=TaskStatus(row["status"]),
            created_at=row["created_at"],
            completed_at=row["completed_at"],
            error_summary=row["error_summary"],
            media_mode=row['media_mode'], audio_codec=row['audio_codec'],
            audio_bitrate=row['audio_bitrate'], container=row['container'],
            subtitle_languages=tuple(json.loads(row['subtitle_languages'])), subtitle_format=row['subtitle_format'],
            subtitle_embedded=bool(row['subtitle_embedded']), subtitle_auto_used=bool(row['subtitle_auto_used']),
            extractor=row['extractor'], source_site=row['source_site'], playlist_id=row['playlist_id'],
            playlist_title=row['playlist_title'], batch_id=row['batch_id'],
        )
