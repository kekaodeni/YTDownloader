"""Stable user actions for existing semantic error categories."""

from __future__ import annotations


COOKIE_ERRORS = {
    'COOKIE_INVALID': ('error.cookie_invalid.title', 'error.cookie_invalid.body',
                       ('OPEN_COOKIE_MANAGER', 'REPARSE')),
    'COOKIE_REQUIRED': ('error.cookie_required.title', 'error.cookie_required.body',
                        ('OPEN_COOKIE_MANAGER', 'REPARSE')),
    'AUTH_REQUIRED': ('error.auth_required.title', 'error.auth_required.body',
                      ('OPEN_COOKIE_MANAGER', 'REPARSE')),
    'COOKIE_DECRYPT_FAILED': ('error.cookie_decrypt.title', 'error.cookie_decrypt.body',
                              ('OPEN_COOKIE_MANAGER', 'REPARSE')),
    'BROWSER_COOKIE_READ_FAILED': ('error.cookie_read.title', 'download.cookie_read_hint',
                                   ('OPEN_COOKIE_MANAGER', 'REPARSE')),
    'BROWSER_PROFILE_LOCKED': ('error.browser_locked.title', 'error.browser_locked.body',
                               ('RETRY', 'OPEN_COOKIE_MANAGER')),
}

ERROR_PRESENTATION = {
    **COOKIE_ERRORS,
    'DOUYIN_DETAIL_UNAVAILABLE': ('error.douyin_detail.title', 'error.douyin_detail.body', ('REPARSE',)),
    'DOUYIN_IMAGES_UNAVAILABLE': ('error.douyin_images.title', 'error.douyin_images.body', ('REPARSE',)),
    'DOUYIN_VIDEO_LINK_REQUIRED': ('error.douyin_link.title', 'error.douyin_link.body', ()),
    'NO_DOWNLOADABLE_MEDIA': ('media.no_downloadable.title', 'media.no_downloadable.body', ()),
    'CONTENT_UNAVAILABLE': ('media.unavailable.title', 'media.unavailable.body', ()),
    'NO_VIDEO': ('error.no_video.title', 'error.no_video.body', ()),
    'forbidden': ('error.forbidden.title', 'error.forbidden.body', ()),
    'format_unavailable': ('error.format_stale.title', 'error.format_stale.body', ('REPARSE',)),
    'FORMAT_UNAVAILABLE': ('error.format_stale.title', 'error.format_stale.body', ('REPARSE',)),
    'NETWORK_ERROR': ('error.network.title', 'error.network.body', ('RETRY',)),
    'DOWNLOAD_INTERRUPTED': ('error.network.title', 'error.interrupted.body', ('RETRY',)),
    'FFMPEG_NETWORK_ERROR': ('error.network.title', 'error.ffmpeg_network.body', ('RETRY',)),
    'TEMPORARY_EXTRACTOR_ERROR': ('error.extractor.title', 'error.extractor.body',
                                  ('RETRY', 'CHECK_APP_UPDATE')),
}


def error_presentation(code: str, *, retry_available: bool = False):
    """Return message IDs and a bounded action set without inspecting raw stderr."""
    title, body, actions = ERROR_PRESENTATION.get(str(code), ('', '', ()))
    if retry_available and not actions and str(code) not in {'NO_DOWNLOADABLE_MEDIA', 'CONTENT_UNAVAILABLE'}:
        return '', '', ('RETRY',)
    return title, body, actions
