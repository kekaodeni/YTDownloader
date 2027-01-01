"""Capture a playlist submission once. No Qt object is consulted on the worker."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType
from typing import Mapping
from urllib.parse import urlsplit
import uuid

from yt_downloader.core.errors import OperationCancelled
from yt_downloader.core.filename import sanitize_filename
from yt_downloader.core.formats import apply_codec_preference
from yt_downloader.core.models import (
    CodecPreference, CookieProfile, DownloadProfile, DownloadRequest, FormatOption,
    HistoryRecord, PlaylistEntry, ResolvedMedia, TaskStatus,
)
from yt_downloader.core.quality_target import choose_quality
from yt_downloader.services.error_report_service import redact_sensitive


@dataclass(frozen=True, slots=True)
class CollectionPlan:
    batch_id: str
    media: ResolvedMedia
    entries: tuple[PlaylistEntry, ...]
    output: Path
    defaults: DownloadProfile
    profile: CookieProfile | None
    language: str
    placeholder_label: str
    options: Mapping[str, object]

    def __post_init__(self):
        # Snapshot the mutable controls before the form can be edited again.
        values = dict(self.options)
        values['subtitleLanguages'] = tuple(values['subtitleLanguages'])
        object.__setattr__(self, 'options', MappingProxyType(values))

    def commit(self, history, cancelled):
        media, state, output = self.media, self.options, self.output
        profile, batch_id = self.profile, self.batch_id
        created = datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')
        codec_preference = CodecPreference(self.defaults.codec_preference)
        # Only embedded children know their formats up front. Other children
        # resolve after acquiring a slot in the shared worker queue.
        placeholder = FormatOption(self.placeholder_label, None, None, 'none', 'none', '', '', '', None, False, '')
        prepared, records = [], []
        for pos, entry in enumerate(self.entries):
            if cancelled.is_set():
                raise OperationCancelled()
            quality_target = entry.quality_target
            if quality_target == 'recommended':
                quality_target = self.defaults.quality_tier
            embedded = bool(entry.embedded)
            if embedded:
                entry_formats = (entry.audio_formats if state['mediaMode'] == 'audio_only'
                                 else entry.video_only_formats if state['mediaMode'] == 'video_only'
                                 else entry.formats)
                entry_formats = tuple(apply_codec_preference(option, codec_preference)
                                      for option in entry_formats)
                selected_format = choose_quality(entry_formats, quality_target)
                if selected_format is None:
                    continue
                child = replace(media, video_id=entry.id, url=media.url, title=entry.title,
                                duration=entry.duration, thumbnail_url=entry.thumbnail or None,
                                formats=entry.formats, audio_formats=entry.audio_formats,
                                video_only_formats=entry.video_only_formats, entries=(), playlist=None,
                                media_type='video', extractor_key=entry.extractor_key or media.extractor_key,
                                collection=None, chapters=entry.chapters,
                                thumbnail_bytes=None, thumbnails=(),
                                canonical_thumbnail_url=entry.thumbnail,
                                collection_thumbnail_url=media.thumbnail_url or '')
            else:
                child = ResolvedMedia(entry.id, entry.url, entry.title, media.channel, entry.duration,
                                      entry.thumbnail or None, None, (), extractor_key=entry.extractor_key,
                                      canonical_thumbnail_url=entry.thumbnail,
                                      collection_thumbnail_url=media.thumbnail_url or '')
                selected_format = placeholder
            request = DownloadRequest(uuid.uuid4().hex, child, selected_format, output,
                                      sanitize_filename(entry.title), media_mode=state['mediaMode'],
                                      audio_codec=state['audioCodec'], audio_quality=state['audioQuality'],
                                      subtitle_enabled=state['subtitleEnabled'], subtitle_languages=tuple(state['subtitleLanguages']),
                                      subtitle_auto=state['subtitleAuto'], subtitle_embed=state['subtitleEmbed'],
                                      embed_thumbnail=bool(state['embedThumbnail']),
                                      embed_metadata=bool(state['embedMetadata']),
                                      embed_chapters=bool(state['embedChapters']),
                                      metadata_language=self.language,
                                      remux_container=state['remuxContainer'],
                                      sponsorblock_mark=bool(state['sponsorblockMark'] and str(media.extractor_key or '').casefold().startswith('youtube')),
                                      subtitle_format=state['subtitleFormat'], cookie_profile=profile,
                                      cookie_profile_id=profile.id if profile else '',
                                      playlist_id=media.playlist.id if media.playlist else '', playlist_title=media.title,
                                      batch_id=batch_id,
                                      resolve_before_download=not embedded,
                                      preferred_quality=quality_target,
                                      codec_preference=codec_preference,
                                      playlist_item_index=entry.index if embedded else None)
            record = HistoryRecord(request.task_id, child.media_key, redact_sensitive(child.url), child.title,
                                   output / request.filename_stem, selected_format.label, selected_format.estimated_size, None, TaskStatus.PENDING, created,
                                   media_mode=str(request.media_mode), audio_codec=request.audio_codec,
                                   audio_bitrate=request.audio_quality, subtitle_languages=request.subtitle_languages,
                                   subtitle_format=request.subtitle_format, extractor=entry.extractor_key or media.extractor_key,
                                   source_site=urlsplit(child.url).hostname or '', playlist_id=request.playlist_id,
                                   playlist_title=media.title, batch_id=batch_id)
            records.append(record)
            prepared.append((pos, request))
        if cancelled.is_set():
            raise OperationCancelled()
        if len(records) == 1:
            history.upsert(records[0])
        elif records:
            history.upsert_many(records)
        return prepared
