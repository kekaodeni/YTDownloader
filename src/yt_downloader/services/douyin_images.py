"""Save Douyin photo posts from their ordered image entries, never the soundtrack."""

from pathlib import PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile

from yt_dlp.cookies import YoutubeDLCookieJar
from yt_dlp.networking.common import Request
from yt_dlp.networking.exceptions import RequestError
from yt_dlp.utils import ExtractorError

from yt_downloader.core.errors import OperationCancelled
from yt_downloader.services.douyin import DouyinIE, _public_url


_EXTENSIONS = {'jpeg': 'jpg', 'jpg': 'jpg', 'webp': 'webp', 'png': 'png', 'gif': 'gif'}
_MAX_IMAGE_BYTES = 32 * 1024 * 1024


def image_sources(item):
    """Use the published download variants in order. Fail closed on missing slides."""
    images = item.get('images')
    if not isinstance(images, list) or not 1 <= len(images) <= 100:
        raise ExtractorError('Douyin video details unavailable', expected=True)
    slides = []
    for image in images:
        if not isinstance(image, dict) or image.get('is_drm') or image.get('has_drm'):
            raise ExtractorError('Douyin video details unavailable', expected=True)
        urls = image.get('download_url_list') or image.get('url_list')
        choices = []
        for url in urls[:8] if isinstance(urls, list) else ():
            if not _public_url({'url_list': [url]}, ('douyinpic.com', 'byteimg.com')):
                continue
            suffix = PurePosixPath(urlsplit(url).path).suffix.lower().lstrip('.')
            if suffix in _EXTENSIONS:
                choices.append((url, _EXTENSIONS[suffix]))
        if not choices:
            raise ExtractorError('Douyin video details unavailable', expected=True)
        slides.append(choices)
    return slides


def _read_image(ydl, urls, cancel, expected):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImageReader

    for url, extension in urls:
        if expected and expected != extension:
            continue
        if cancel.is_set():
            raise OperationCancelled()
        request = Request(url, headers={'Referer': 'https://www.douyin.com/'},
                          extensions={'cookiejar': YoutubeDLCookieJar()})
        try:
            with ydl.urlopen(request) as response:
                if response.status != 200:
                    continue
                data = response.read(_MAX_IMAGE_BYTES + 1)
        except (RequestError, OSError):
            continue
        if not data or len(data) > _MAX_IMAGE_BYTES:
            continue
        # A 200 HTML error page or a mislabeled file must never be committed.
        buffer = QBuffer()
        buffer.setData(data)
        buffer.open(QIODevice.ReadOnly)
        reader = QImageReader(buffer)
        actual = _EXTENSIONS.get(bytes(reader.format()).decode('ascii', 'ignore').lower())
        if actual == extension and not reader.read().isNull():
            return data, actual
    raise ExtractorError('Douyin video details unavailable', expected=True)


def save_images(ydl, media, output, cancel, progress):
    """Refresh the expiring URLs just before use. Keep the originals byte-for-byte."""
    if (not media.video_id.isascii() or not media.video_id.isdigit()
            or media.url != f'https://www.douyin.com/note/{media.video_id}'):
        raise ExtractorError('Douyin video details unavailable', expected=True)
    sources = image_sources(DouyinIE(ydl).share_item(media.video_id))
    if len(sources) != media.image_count:
        raise ExtractorError('Douyin video details unavailable', expected=True)
    if len(sources) == 1:
        data, _ = _read_image(ydl, sources[0], cancel, output.suffix[1:])
        with output.open('xb') as target:
            target.write(data)
        return
    with ZipFile(output, 'x') as album:
        for index, urls in enumerate(sources, 1):
            data, extension = _read_image(ydl, urls, cancel, None)
            album.writestr(f'{index:03}.{extension}', data)
            progress(index, len(sources))
