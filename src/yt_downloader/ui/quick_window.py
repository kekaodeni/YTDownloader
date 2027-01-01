"""Qt Quick shell and the application-facing presentation ports."""
from __future__ import annotations

import logging
import os
import sys
from functools import cache
from pathlib import Path

import PySide6
from PySide6.QtCore import QCoreApplication, QEvent, QObject, Property, QResource, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QIcon, QPainter, QWheelEvent
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent, QJSValue
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtQuick import QQuickWindow

from yt_downloader import __version__
from yt_downloader.infrastructure.runtime import resource_path
from yt_downloader.services.error_report_service import redact_sensitive
from yt_downloader.ui.quick_dialogs import DialogBridge, ExitSession
from yt_downloader.ui.quick_download import DownloadPresenter
from yt_downloader.ui.quick_toolbox import ToolboxPresenter
from yt_downloader.ui.quick_browser_companion import BrowserCompanionPresenter
from yt_downloader.ui.quick_history import HistoryPresenter
from yt_downloader.ui.quick_explorer_covers import CoverSupportPresenter
from yt_downloader.ui.quick_images import ImageStore
from yt_downloader.ui.quick_settings import SettingsPresenter
from yt_downloader.ui.quick_state import ViewState
from yt_downloader.ui.quick_theme import QuickTheme
from yt_downloader.ui.quick_cookies import CookiePresenter
from yt_downloader.ui.localization import Translator

PROJECT_URL = 'https://github.com/kekaodeni/YTDownloader'


@cache
def _icon_base() -> QUrl:
    # Keep one resource registration for the lifetime of the Qt process.
    # Recoloring the same SVG on every button should not reopen files.
    bundle = resource_path('assets', 'ui-icons.rcc')
    if bundle.is_file() and QResource.registerResource(str(bundle)):
        return QUrl('qrc:/yt-downloader/icons/')
    return QUrl.fromLocalFile(str(resource_path('assets', 'icons')) + '/')


def _colorref(color: str) -> int:
    rgb = QColor(color)
    return rgb.red() | (rgb.green() << 8) | (rgb.blue() << 16)


# Source launches on Windows can use a restricted DLL search path. Keep the
# installed Qt directory registered for plugins loaded lazily by the QML engine.
# Frozen launches register their bundled libraries in __main__.
if sys.platform == 'win32' and not getattr(sys, 'frozen', False):
    _qt_dll_directory = os.add_dll_directory(str(Path(PySide6.__file__).resolve().parent))


class QuickCatalog(QObject):
    """Convert the active catalog once per language, not per QML binding."""

    changed = Signal()

    def __init__(self, engine, translator):
        super().__init__(engine)
        self._translator = translator
        self._refresh()
        translator.catalogChanged.connect(self._refresh)

    @Slot()
    def _refresh(self):
        self._messages = self.parent().toScriptValue(self._translator.messages)
        self.changed.emit()

    @Property(QJSValue, notify=changed)
    def messages(self):
        return self._messages

    @Property('QVariantList', constant=True)
    def languages(self):
        return self._translator.languages

    @Slot(str, result=str)
    def sourceText(self, source):
        return self._translator.sourceText(source)


class MainWindow(ViewState):
    recovery_details_requested = Signal()
    cancel_all_requested = Signal()
    cancel_update_requested = Signal()
    show_update_requested = Signal()
    check_update_requested = Signal()
    scrollToTopRequested = Signal()

    def __init__(self, settings, *, ytdlp_version, ffmpeg_description, theme=None, icons=None):
        super().__init__(None, page=0, reduceMotion=settings.reduce_motion, allowClose=False,
                         updateVisible=False, updateText='', version=__version__, projectError='',
                         recoveryVisible=False, recoveryBusy=False, recoveryText='', updateStatus='尚未检查', updateChecking=False, updateAction='检查更新', updateReview=False)
        self.update(notificationVisible=False, notificationTitle='', notificationBody='',
                    updateIssue='', updateDetails='')
        self._notification_timer = QTimer(self)
        self._notification_timer.setSingleShot(True)
        self._notification_timer.timeout.connect(lambda: self.update(notificationVisible=False))
        self._busy = False
        self._toolbox_busy = False
        self._update_busy = False
        self._closing_after_cancel = False
        self._exit_prompt = None
        self.theme = theme or QuickTheme(QGuiApplication.instance())
        self.i18n = Translator(settings.language, self)
        self._recovery_text_source = ''
        self._update_status_source = '尚未检查'
        self._update_ready = False
        self._update_banner_version = ''
        self._project_error_source = ''
        self.i18n.languageChanged.connect(self._refresh_localized_shell)
        self._refresh_localized_shell()
        self.images = ImageStore()
        self.dialogs = DialogBridge(self, self.i18n)
        self.cover_support = CoverSupportPresenter(self)
        self.cookies = CookiePresenter(self, translator=self.i18n)
        self.dialogs.sessionsChanged.connect(self._finish_close)
        self.download_page = DownloadPresenter(settings.download_directory, self.images, self, translator=self.i18n)
        self.toolbox_page = ToolboxPresenter(settings.download_directory, self.images, self, translator=self.i18n)
        self.browser_companion = BrowserCompanionPresenter(self.i18n, self, dialogs=self.dialogs)
        self.history_page = HistoryPresenter(self.dialogs, self, self.i18n)
        self.i18n.languageChanged.connect(self.history_page.refresh_localized)
        self.settings_page = SettingsPresenter(settings, ytdlp_version=ytdlp_version,
                                               ffmpeg_description=ffmpeg_description, translator=self.i18n, parent=self)
        from yt_downloader.ui.engine_update import EngineUpdateService
        self.engines = EngineUpdateService(self)
        self.settings_page.language_changed.connect(self.i18n.setLanguage)
        self.settings_page.theme_preview_requested.connect(self.theme.set_mode)
        self.settings_page.changed.connect(self._sync_motion)
        self.cookies.editor_requested.connect(self._open_cookie_editor)
        self.cookies.profiles_changed.connect(self._sync_cookie_state)
        self.download_page.browse_requested.connect(lambda: self.dialogs.pick_directory(
            '选择下载目录', self.download_page.state['directory'], lambda value: self.download_page.setField('directory', value)))
        self.toolbox_page.browse_requested.connect(lambda: self.dialogs.pick_directory(
            '选择下载目录', self.toolbox_page.state['directory'], lambda value: self.toolbox_page.setField('directory', value)))
        self.settings_page.browse_requested.connect(self._browse_setting)
        QQuickWindow.setTextRenderType(QQuickWindow.TextRenderType.QtTextRendering)
        if QQuickStyle.name() != 'Basic':
            QQuickStyle.setStyle('Basic')
        self.engine = QQmlApplicationEngine(self)
        self._disposed = False
        self.qml_warnings = []
        self.engine.warnings.connect(self._qml_warning)
        self.engine.addImageProvider('thumbnails', self.images)
        context = self.engine.rootContext()
        self._catalog = QuickCatalog(self.engine, self.i18n)
        for name, value in (('shell', self), ('theme', self.theme), ('download', self.download_page),
                            ('toolbox', self.toolbox_page),
                            ('browserCompanion', self.browser_companion),
                            ('coverSupport', self.cover_support),
                            ('history', self.history_page), ('engines', self.engines), ('settings', self.settings_page), ('dialogs', self.dialogs), ('cookies', self.cookies), ('i18n', self._catalog)):
            context.setContextProperty(name, value)
        context.setContextProperty('iconsBase', _icon_base())
        context.setContextProperty('assetsBase', QUrl.fromLocalFile(str(resource_path('assets')) + '/'))
        motion_component = QQmlComponent(self.engine, QUrl.fromLocalFile(str(Path(__file__).parent / 'qml' / 'MotionTokens.qml')))
        self.motion = motion_component.create(context)
        if self.motion is None:
            raise RuntimeError('\n'.join(error.toString() for error in motion_component.errors()))
        self.motion.setParent(self.engine)
        context.setContextProperty('motion', self.motion)
        self.engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / 'qml' / 'Main.qml')))
        if not self.engine.rootObjects():
            self.settings_page.close_tools()
            raise RuntimeError('无法加载界面：' + '\n'.join(self.qml_warnings))
        self.root = self.engine.rootObjects()[0]
        self.theme.theme_changed.connect(self._set_backdrop)
        self._style_hints = QGuiApplication.styleHints()
        self._accessibility = self._style_hints.accessibility()
        self._accessibility.contrastPreferenceChanged.connect(self._refresh_frame)
        self.root.installEventFilter(self)
        self.cookies.pickRequested.connect(self._open_cookie_picker)
        # Basic controls finish their native font initialization after the
        # component tree is loaded; apply the fallback stack after that pass.
        QTimer.singleShot(80, self._apply_qml_typography)
        self.root.setIcon(QIcon(str(resource_path('assets', 'app.ico'))))

    def _sync_cookie_state(self, _value=None):
        self.download_page.set_cookie_state(self.cookies.profiles)
        self.toolbox_page.set_cookie_state(self.cookies.profiles)

    @Slot()
    def _sync_motion(self):
        self.set_reduce_motion(self.settings_page.state['reduce_motion'])

    def _open_cookie_editor(self, profile):
        def save(values, session):
            saved = self.cookies.saveEditor(values)
            if not saved:
                session.update(message=self.cookies.state['message'])
            return saved
        def test(session):
            source = session.state['source']
            browser = session.state['browser']
            path = session.state['filePath']
            if source == 'file':
                from yt_downloader.services.cookie_service import cookie_options
                from yt_downloader.core.models import CookieProfile
                try:
                    cookie_options(CookieProfile('test', 'test', 'file', cookie_file=path))
                    session.update(message='Cookie 文件格式有效；开启后可用于解析和下载。')
                except ValueError as error:
                    session.update(message=str(error))
            else:
                session.update(message='将使用当前浏览器的登录状态；开启后在解析和下载时读取。')
        self.cookies._editor_session = self.dialogs.cookie_editor(
            profile, save, test, lambda: self.cookies.pickRequested.emit())

    def eventFilter(self, watched, event):
        # Qt Quick drops update-phase wheel events with no angular delta
        # before delivering them to the scene, even with a real pixelDelta.
        # Resend just that sample once, retaining device, position and pixels.
        if (event.type() == QEvent.Type.Wheel and event.phase() == Qt.ScrollUpdate
                and event.angleDelta().isNull() and not event.pixelDelta().isNull()):
            sample = QWheelEvent(event.position(), event.globalPosition(), event.pixelDelta(),
                                 event.angleDelta(), event.buttons(), event.modifiers(),
                                 Qt.NoScrollPhase, event.inverted(), event.source(), event.pointingDevice())
            sample.setTimestamp(event.timestamp())
            QCoreApplication.sendEvent(watched, sample)
            event.setAccepted(sample.isAccepted())
            return True
        return False

    def _apply_qml_typography(self):
        if self._disposed:
            return
        try:
            field = self.root.findChild(QObject, 'urlInput')
        except RuntimeError:
            return
        if field is not None:
            try:
                self.theme.applyFont(field, 'Body', field.property('text') or field.property('placeholderText'))
            except RuntimeError:
                return

    @Slot()
    def openCookieSettings(self):
        self.settings_page.selectCategory(2)
        self._select_page(3)

    @Slot()
    def _open_cookie_picker(self):
        if self._disposed:
            return
        picker = self.root.findChild(QObject, 'cookiePicker')
        if picker is not None:
            picker.open()

    def dispose(self):
        # Destroy the QML object tree while all context objects are still alive.
        if not self._disposed:
            import shiboken6
            self._disposed = True
            self.root.hide()
            self.browser_companion.close()
            self.history_page.close()
            self.engines.close()
            self.settings_page.close_tools()
            shiboken6.delete(self.engine)

    def _cover_busy(self):
        return any(getattr(session, '_workers', None) for session in self.dialogs.sessions)

    def _qml_warning(self, errors):
        for error in errors:
            message = error.toString()
            self.qml_warnings.append(message)
            logging.getLogger(__name__).warning('QML: %s', message)

    def _browse_setting(self, name):
        if name in {'download_directory', 'ffmpeg_directory'}:
            self.dialogs.pick_directory('选择目录', self.settings_page.state[name],
                                         lambda value: self.settings_page.edit(name, value))

    @Slot(int)
    def _select_page(self, index):
        if index == 4:  # Preserve existing preview and error-action deep links.
            self.settings_page.selectCategory(4)
            index = 3
        if 0 <= index < 4:
            self.update(page=index)

    def apply_theme(self, _theme):
        # QML consumes the single semantic palette directly.
        pass

    @Slot()
    def _refresh_frame(self):
        self._set_backdrop(self.theme.resolved_mode)

    @Slot(str)
    def _set_backdrop(self, mode):
        if self._disposed or sys.platform != "win32" or QGuiApplication.platformName() != "windows":
            return
        build = sys.getwindowsversion().build
        if build < 22000:
            return
        import ctypes as ct
        try:
            hwnd = ct.c_void_p(int(self.root.winId()))
            dwm = ct.windll.dwmapi
            def attribute(key, value):
                arg = ct.c_uint32(value)
                return dwm.DwmSetWindowAttribute(hwnd, key, ct.byref(arg), ct.sizeof(arg)) == 0
            # Immersive dark mode alone can still leave a light system backdrop
            # when the app and Windows use different color schemes.
            dark = mode == "dark"
            contrast = self._accessibility.contrastPreference()
            high_contrast = contrast == Qt.ContrastPreference.HighContrast
            attribute(20, dark)  # DWMWA_USE_IMMERSIVE_DARK_MODE
            mica = False
            if build >= 22621:
                use_mica = not dark and not high_contrast and self.root.format().alphaBufferSize() > 0
                margins = (ct.c_int * 4)(*([-1 if use_mica else 0] * 4))
                backdrop = attribute(38, 2 if use_mica else 1)  # MAINWINDOW / NONE
                extended = dwm.DwmExtendFrameIntoClientArea(hwnd, ct.byref(margins)) == 0
                mica = use_mica and backdrop and extended
            palette = self.theme.state
            custom = dark and not high_contrast
            default = 0xFFFFFFFF  # DWMWA_COLOR_DEFAULT restores system colors.
            attribute(34, _colorref(palette["stroke"]) if custom else default)
            attribute(35, _colorref(palette["canvas"]) if custom else default)
            attribute(36, _colorref(palette["text"]) if custom else default)
            self.root.setProperty("mica", mica)
        except (OSError, AttributeError):
            self.root.setProperty("mica", False)

    def show(self):
        self.root.show()
        self._refresh_frame()

    def show_notification(self, title, body):
        self.update(notificationVisible=True, notificationTitle=title, notificationBody=body)
        self._notification_timer.start(4500)

    def hide(self):
        self.root.hide()

    def close(self):
        self.root.close()

    def grab(self):
        """Capture the application without exposing the desktop behind Mica."""
        image = self.root.grabWindow()
        # grabWindow omits the system backdrop. Composite the same fallback
        # canvas we use without Mica so dark image viewers do not bleed through.
        if not image.isNull() and image.hasAlphaChannel() and self.root.property('translucentSidebar'):
            with QPainter(image) as painter:
                painter.setCompositionMode(QPainter.CompositionMode_DestinationOver)
                painter.fillRect(image.rect(), QColor(self.theme.state['canvas']))
        return image

    def isVisible(self):
        return self.root.isVisible()

    def show_update_available(self, version):
        self._update_banner_version = str(version)
        self.update(updateVisible=True, updateText=self.i18n.text('update.available_banner', {'version': version}))

    def set_update_state(self, text, *, busy=False, review=False, ready=False):
        self._update_status_source = str(text)
        self._update_ready = bool(ready)
        self.update(updateChecking=busy, updateReview=review, updateIssue='', updateDetails='')
        self._refresh_localized_shell()

    def set_update_issue(self, error):
        issue = error.body_message_id or 'update.issue_unknown'
        details = redact_sensitive(error.technical_message).strip() if error.body_message_id else ''
        self.update(updateIssue=issue, updateDetails=details or error.code)

    @Slot()
    def copyUpdateReport(self):
        issue = self._state['updateIssue']
        if issue:
            QGuiApplication.clipboard().setText(
                f"YT Downloader {__version__} · {issue}\n{self.i18n.text(issue)}\n{self._state['updateDetails']}"
            )

    def set_recovery_text(self, text, **values):
        self._recovery_text_source = str(text)
        self.update(recoveryText=self.i18n.sourceText(self._recovery_text_source), **values)

    def _refresh_localized_shell(self, _locale=None):
        if hasattr(self, 'i18n'):
            self.update(notificationVisible=False, updateStatus=self.i18n.sourceText(self._update_status_source),
                        updateAction=self.i18n.text('update.action_pending' if self._update_ready
                                                    else 'update.action_progress' if self._state['updateReview']
                                                    else 'update.action_check'),
                        projectError=self.i18n.sourceText(self._project_error_source),
                        recoveryText=self.i18n.sourceText(self._recovery_text_source),
                        updateText=(self.i18n.text('update.available_banner', {'version': self._update_banner_version})
                                    if self._update_banner_version else self._state['updateText']))

    @Slot()
    def updateAction(self):
        if self._state['updateChecking']:
            return
        if self._state['updateReview']:
            self.show_update_requested.emit()
        else:
            self.check_update_requested.emit()

    @Slot()
    def hideUpdate(self):
        self.update(updateVisible=False)

    def set_download_busy(self, busy, *, toolbox_busy=False):
        self._toolbox_busy = toolbox_busy
        self._busy = busy or toolbox_busy
        self._finish_close()

    def set_update_busy(self, busy):
        self._update_busy = busy
        self._finish_close()

    def set_reduce_motion(self, enabled):
        self.update(reduceMotion=bool(enabled))

    @Slot()
    def requestClose(self):
        if self.cover_support.state['busy']:
            self.cover_support.cancel()
            return
        if self._state['recoveryBusy'] or self._closing_after_cancel or self._exit_prompt:
            return
        if not self._busy and not self._update_busy and not self._cover_busy():
            self.update(allowClose=True)
            QTimer.singleShot(0, self.root.close)
            return
        self._exit_prompt = ExitSession(self.dialogs, self._close_answer, self._paused_exit_count())
        self._exit_prompt.show()

    def _paused_exit_count(self):
        other_work = self._toolbox_busy or self._update_busy or self._cover_busy()
        return 0 if other_work else self.download_page.paused_only_count()

    def _close_answer(self, accepted):
        self._exit_prompt = None
        if accepted:
            self._closing_after_cancel = True
            if self._busy:
                self.cancel_all_requested.emit()
            if self._update_busy:
                self.cancel_update_requested.emit()
            for session in tuple(self.dialogs.sessions):
                if session.state['kind'] == 'cover':
                    session.reject()
            self.hide()
            self._finish_close()

    def _finish_close(self):
        busy = self._busy or self._update_busy or self._cover_busy()
        if self._exit_prompt:
            if busy:
                self._exit_prompt.set_paused_count(self._paused_exit_count())
            else:
                self._exit_prompt.reject()
        if not busy and self._closing_after_cancel:
            self._closing_after_cancel = False
            self.update(allowClose=True)
            self.root.close()

    @Slot()
    def openProject(self):
        if QDesktopServices.openUrl(QUrl(PROJECT_URL)):
            self._project_error_source = ''
            self.update(projectError='')
        else:
            self._project_error_source = f'无法打开默认浏览器。你可以复制此地址：{PROJECT_URL}'
            self.update(projectError=self.i18n.sourceText(self._project_error_source))

    @Slot()
    def copyProject(self):
        QGuiApplication.clipboard().setText(PROJECT_URL)

    def scroll_download_to_top(self):
        self.scrollToTopRequested.emit()
