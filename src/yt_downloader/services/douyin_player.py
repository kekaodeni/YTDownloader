"""Read the selected Douyin video's renditions in a disposable Windows browser."""

import base64
from contextlib import ExitStack, suppress
import ctypes
from ctypes import wintypes
from itertools import count
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

from yt_downloader.infrastructure.windows_job import ProcessJob

PLAYER_ORIGIN = 'https://www.douyin.com/'
DETAIL_PATH = '/aweme/v1/web/aweme/detail/'


def _browsers():
    installed = []
    for relative in ('Microsoft/Edge/Application/msedge.exe', 'Google/Chrome/Application/chrome.exe'):
        for key in ('ProgramFiles(x86)', 'ProgramFiles', 'ProgramW6432'):
            if root := os.getenv(key):
                path = Path(root) / relative
                if path.is_absolute() and path.is_file():
                    installed.append(path)
                    break
    return installed


def _proxy_flags(proxy):
    if proxy is None:
        return []
    if not proxy:
        return ['--no-proxy-server']
    address = urlsplit(proxy)
    if (address.scheme in ('http', 'https', 'socks4', 'socks5') and address.hostname
            and address.username is None and address.port and not address.query
            and not address.fragment and address.path in ('', '/')):
        return [f'--proxy-server={address.scheme}://{address.netloc}']
    # Do not pass credentials on the command line or silently switch to direct access.
    raise ValueError('Unsupported browser proxy')


def _events(reader, cancel):
    """Read bounded, NUL-delimited pipe messages without blocking cancellation."""
    import msvcrt

    handle = wintypes.HANDLE(msvcrt.get_osfhandle(reader.fileno()))
    available = wintypes.DWORD()
    buffer = bytearray()
    deadline = time.monotonic() + 16
    while time.monotonic() < deadline and not (cancel and cancel.is_set()):
        if not ctypes.windll.kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(available), None):
            return
        if not available.value:
            time.sleep(0.02)
            continue
        chunk = reader.read(min(available.value, 65536))
        if not chunk:
            return
        buffer.extend(chunk)
        if len(buffer) > 8 * 1024 * 1024:
            return
        while (end := buffer.find(0)) >= 0:
            message = buffer[:end]
            del buffer[:end + 1]
            if (b'"id"' in message or b'"Fetch.requestPaused"' in message or b'"Network.responseReceived"' in message
                    or b'"Network.loadingFinished"' in message):
                yield json.loads(message)


def _matches_detail(address, video_id):
    url = urlsplit(address)
    return (url.scheme == 'https' and url.netloc == 'www.douyin.com'
            and url.path == DETAIL_PATH and parse_qs(url.query).get('aweme_id') == [video_id])


def _read_detail(video_id, events, send, *, cookies=(), capture=False, trace=None):
    # Commands must be unique when the player refreshes the same video
    # before the first reply. Reserve 1–12 for setup and shutdown.
    ids = count(20)
    bodies = {}
    pending = set()
    session = None
    target = f'{PLAYER_ORIGIN}video/{video_id}'
    ready = False

    def note(reason):
        if trace is not None:
            trace['status'] = reason

    def read_body(rid):
        number = next(ids)
        bodies[number] = rid
        send(number, 'Fetch.getResponseBody' if capture else 'Network.getResponseBody',
             session, requestId=rid)
        note('body-pending')

    note('opening')
    if cookies:
        # A separate off-the-record context keeps the user's selected site
        # session out of the browser's default profile, including the scratch one.
        send(10, 'Target.createBrowserContext', disposeOnDetach=True)
    else:
        send(1, 'Target.getTargets')
    for event in events:
        number = event.get('id')
        if session and event.get('sessionId') != session:
            continue
        if number in bodies:
            rid = bodies.pop(number)
            if capture:
                send(next(ids), 'Fetch.continueRequest', session, requestId=rid)
            if 'error' in event:
                note('body-unavailable')
                continue
            try:
                result = event['result']
                body = base64.b64decode(result['body']) if result.get('base64Encoded') else result['body']
                data = json.loads(body)
                item = data.get('aweme_detail') if isinstance(data, dict) else None
            except (KeyError, ValueError, TypeError):
                item = None
            if isinstance(item, dict) and str(item.get('aweme_id')) == video_id:
                note('received')
                return item
            note('empty-detail')
            continue
        if 'error' in event and number in (1, 2, 3, 4, 10, 11, 12):
            note('cookie-error' if number == 12 else 'browser-error')
            return None
        if number == 10 and cookies:
            send(11, 'Target.createTarget', url='about:blank', browserContextId=event['result']['browserContextId'])
        elif number == 11 and cookies:
            send(2, 'Target.attachToTarget', targetId=event['result']['targetId'], flatten=True)
        elif number == 1 and not cookies:
            page = next((t for t in event['result']['targetInfos'] if t['type'] == 'page'), None)
            if not page:
                return None
            send(2, 'Target.attachToTarget', targetId=page['targetId'], flatten=True)
        elif number == 2:
            session = event['result']['sessionId']
            if capture:
                # Read just this response while the browser still owns it.
                # A subsequent navigation can evict Network's response cache.
                send(3, 'Fetch.enable', session, patterns=[{
                    'urlPattern': PLAYER_ORIGIN.rstrip('/') + DETAIL_PATH + '*', 'requestStage': 'Response'}])
            else:
                send(3, 'Network.enable', session)
            if cookies:
                # Limit opt-in credentials to the HTTPS video-detail endpoint.
                # Keep them off document navigation, page scripts and CDN requests.
                send(12, 'Network.setCookies', session, cookies=[
                    {'url': PLAYER_ORIGIN, 'name': c.name, 'value': c.value,
                     'path': DETAIL_PATH, 'secure': True, 'httpOnly': True}
                    for c in cookies])
            else:
                ready = True
                note('waiting-detail')
                send(4, 'Page.navigate', session, url=target)
        elif not session:
            continue
        elif number == 12 and cookies and not ready:
            ready = True
            note('waiting-detail')
            send(4, 'Page.navigate', session, url=target)
        elif not ready:
            continue
        elif number == 4 and event.get('result', {}).get('errorText'):
            note('navigation-failed')
            return None
        elif capture and event.get('method') == 'Fetch.requestPaused':
            params = event['params']
            rid = params['requestId']
            request = params['request']
            if (request['method'] == 'GET' and params.get('responseStatusCode') == 200
                    and _matches_detail(request['url'], video_id)):
                read_body(rid)
            else:
                send(next(ids), 'Fetch.continueRequest', session, requestId=rid)
        elif not capture and event.get('method') == 'Network.responseReceived':
            params = event['params']
            response = params['response']
            if (params.get('type') != 'Preflight' and response['status'] == 200
                    and _matches_detail(response['url'], video_id)):
                pending.add(params['requestId'])
        elif event.get('method') == 'Network.loadingFinished':
            request_id = event['params']['requestId']
            if request_id in pending:
                pending.remove(request_id)
                read_body(request_id)
    return None


def _run_player(command, video_id, cancel, cookies, *, capture, trace):
    import msvcrt

    # Only this child inherits the two browser ends. No TCP listener, installed
    # profile, extensions, or data from any already-running browser are used.
    with ExitStack() as stack:
        job = ProcessJob()
        stack.callback(job.close)
        with ExitStack() as child:
            child_read, parent_write = os.pipe()
            child.callback(os.close, child_read)
            writer = stack.enter_context(os.fdopen(parent_write, 'wb', buffering=0))
            parent_read, child_write = os.pipe()
            child.callback(os.close, child_write)
            reader = stack.enter_context(os.fdopen(parent_read, 'rb', buffering=0))
            handles = []
            for fd in (child_read, child_write):
                os.set_inheritable(fd, True)
                handles.append(msvcrt.get_osfhandle(fd))
            startup = subprocess.STARTUPINFO(lpAttributeList={'handle_list': handles})
            proc = subprocess.Popen(
                [*command, '--remote-debugging-pipe',
                 f'--remote-debugging-io-pipes={handles[0]},{handles[1]}', 'about:blank'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)

        def send(number, method, session=None, **params):
            message = {'id': number, 'method': method, 'params': params}
            if session:
                message['sessionId'] = session
            writer.write(json.dumps(message).encode() + b'\0')

        try:
            job.assign(proc.pid)
            return _read_detail(video_id, _events(reader, cancel), send, cookies=cookies,
                                capture=capture, trace=trace)
        finally:
            with suppress(OSError):
                send(6, 'Browser.close')
            reader.close()
            writer.close()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)


def public_player_detail(video_id, *, proxy=None, cancel=None, cookies=(), attempt=0, diagnostics=None):
    """Try the web player using only the selected site's opt-in session."""
    if os.name != 'nt' or not video_id.isascii() or not video_id.isdigit() or (cancel and cancel.is_set()):
        return None
    trace = {'status': 'no-browser'}
    started = time.monotonic()
    agent = 'none'
    try:
        browsers = _browsers()
        if not browsers:
            return None
        browser = browsers[attempt % len(browsers)]
        agent = 'edge' if browser.name == 'msedge.exe' else 'chrome'
        trace['status'] = 'launch-failed'
        with tempfile.TemporaryDirectory(prefix='yt-douyin-', ignore_cleanup_errors=True) as folder:
            return _run_player([
                str(browser), '--headless', f'--user-data-dir={folder}', '--no-first-run',
                '--no-default-browser-check', '--disable-extensions', '--disable-background-networking',
                '--mute-audio', '--autoplay-policy=user-gesture-required', *_proxy_flags(proxy),
            ], video_id, cancel, cookies, capture=attempt == 0, trace=trace)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None
    finally:
        if diagnostics is not None:
            # Only local, fixed codes can cross the process boundary.
            diagnostics.append(f"{agent}/{trace['status']}/{time.monotonic() - started:.1f}s")
