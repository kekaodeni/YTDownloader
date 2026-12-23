"""One semantic palette and the existing script-aware typography for Qt Quick."""
from PySide6.QtCore import QObject, Property, Qt, Signal, Slot
from PySide6.QtGui import QFont, QPalette, QColor

from yt_downloader.ui.quick_state import ViewState
from yt_downloader.ui.typography import (
    FONT_SPECS,
    FontRole,
    TypographyManager,
    _CHINESE_CANDIDATES,
    _EMOJI_CANDIDATES,
    _JAPANESE_CANDIDATES,
    _KOREAN_CANDIDATES,
    _LATIN_CANDIDATES,
    _NUMERIC_CANDIDATES,
    resolve_font_families,
)


class QuickTheme(ViewState):
    theme_changed = Signal(str)

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.mode = 'system'
        self.resolved_mode = 'light'
        # Quick/QML tests and packaged rendering use the same semantic family
        # contract even when the host's offscreen font database is empty.
        semantic_families = set(
            _CHINESE_CANDIDATES + _EMOJI_CANDIDATES + _JAPANESE_CANDIDATES
            + _KOREAN_CANDIDATES + _LATIN_CANDIDATES + _NUMERIC_CANDIDATES
        )
        self.typography = TypographyManager(resolve_font_families(semantic_families))
        self._hints = app.styleHints()
        self._accessibility = self._hints.accessibility()
        self._hints.colorSchemeChanged.connect(self._system_scheme_changed)
        self._apply()

    @Slot()
    def _system_scheme_changed(self):
        if self.mode == 'system':
            self._apply()

    @Slot(str)
    def set_mode(self, mode):
        # Qt's Windows plugin also repaints native caption buttons. Keep its
        # application-local preference in sync and release it in system mode.
        self.mode = mode
        if self.app.platformName() == 'windows':
            if mode == 'system' or self._accessibility.contrastPreference() == Qt.ContrastPreference.HighContrast:
                self._hints.unsetColorScheme()
            else:
                self._hints.setColorScheme(Qt.ColorScheme.Dark if mode == 'dark' else Qt.ColorScheme.Light)
        self._apply()

    def _apply(self):
        dark = self.mode == 'dark' or (self.mode == 'system' and self._hints.colorScheme() is Qt.ColorScheme.Dark)
        self.resolved_mode = 'dark' if dark else 'light'
        colors = dict(
            dark=dark, canvas='#1C1E22' if dark else '#F6F8FC',
            sidebar='#191D25' if dark else '#E8EFF9', surface='#26292F' if dark else '#FFFFFF',
            elevated='#30343C' if dark else '#FFFFFF', subtle='#353A44' if dark else '#EBF0F7',
            text='#F3F5FA' if dark else '#172238', secondary='#C0C9D7' if dark else '#4C5D73',
            muted='#ABB6C6' if dark else '#596B83', disabled='#9199A9' if dark else '#748196',
            stroke='#3A3F48' if dark else '#E0E6EF', controlStroke='#525A67' if dark else '#D4DBE6',
            accent='#7CC6FF' if dark else '#0766CA', accentHover='#9DD6FF' if dark else '#095AB4',
            onAccent='#072844' if dark else '#FFFFFF', selection='#223F60' if dark else '#E1EEFF',
            navActive='#343D4D' if dark else '#FAFCFF', navEnd='#1B1C21' if dark else '#EFF1F7',
            danger='#FF9EA4' if dark else '#B4233B', success='#74DDB1' if dark else '#12734D')
        # Native file pickers and Qt accessibility use the same broad palette.
        palette = QPalette()
        for role, key in ((QPalette.ColorRole.Window, 'canvas'), (QPalette.ColorRole.Base, 'surface'),
                          (QPalette.ColorRole.Text, 'text'), (QPalette.ColorRole.WindowText, 'text'),
                          (QPalette.ColorRole.Button, 'surface'), (QPalette.ColorRole.ButtonText, 'text'),
                          (QPalette.ColorRole.Highlight, 'selection'), (QPalette.ColorRole.HighlightedText, 'text')):
            palette.setColor(role, QColor(colors[key]))
        self.app.setPalette(palette)
        self.update(**colors)
        self.theme_changed.emit(self.resolved_mode)

    @Slot(str, str, result=QFont)
    def fontFor(self, role, text):
        return self.typography.font_for(FontRole(role), text)

    @Slot(str, str, result=str)
    def fontFamily(self, role, text):
        """Return the first semantic family for direct QML font binding.

        Passing a Python QFont through a QML font property makes Qt resolve
        the whole fallback stack against the host font database. Binding the
        selected family as a QML string keeps the application's typography
        contract deterministic while preserving the Python fallback stack for
        widgets and direct callers.
        """
        return self.typography.preferred_family(FontRole(role), text)

    @Slot(str, result=float)
    def fontSize(self, role):
        return FONT_SPECS[FontRole(role)].point_size

    @Slot(str, result=int)
    def fontWeight(self, role):
        return FONT_SPECS[FontRole(role)].weight

    @Slot(QObject, str, str)
    def applyFont(self, item, role, text):
        """Apply the complete fallback stack after a QML text edit.

        QML's declarative family binding is used for deterministic initial
        display. An imperative update keeps the complete Python fallback stack
        when the text changes, which is needed for mixed Latin/CJK input.
        """
        if item is not None:
            item.setProperty('font', self.typography.font_for(FontRole(role), text))
