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
        self._accessibility.contrastPreferenceChanged.connect(self._apply)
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

    def _apply(self, *_):
        dark = self.mode == 'dark' or (self.mode == 'system' and self._hints.colorScheme() is Qt.ColorScheme.Dark)
        colors = dict(
            dark=dark, highContrast=False, canvas='#131820' if dark else '#F5F7FB',
            sidebar='#181F29' if dark else '#EAF0FA', surface='#1E2530' if dark else '#FFFFFF',
            elevated='#252E3B' if dark else '#FFFFFF', subtle='#283240' if dark else '#F3F6FA',
            text='#F1F4FA' if dark else '#142238', secondary='#C6D0DE' if dark else '#364962',
            muted='#A1B0C5' if dark else '#596A81', disabled='#909EB3' if dark else '#748196',
            stroke='#303946' if dark else '#E1E7F0', controlStroke='#455366' if dark else '#CFD9E7',
            divider='#323B49' if dark else '#E9EDF3', badge='#273342' if dark else '#E6EBF3',
            accent='#82B6FF' if dark else '#155ED6', accentHover='#A5D7FF' if dark else '#104FB9',
            accentPressed='#65ADEA' if dark else '#0A418E', navHover='#263140' if dark else '#F5F9FF',
            onAccent='#072844' if dark else '#FFFFFF', selection='#233D60' if dark else '#EAF2FF',
            primary='#276BD3' if dark else '#155ED6', primaryText='#FFFFFF',
            primaryHover='#3274DD' if dark else '#104FB9', primaryPressed='#225BB0' if dark else '#0A418E',
            navActive='#283447' if dark else '#FCFDFF', navEnd='#192330' if dark else '#E8F0FA',
            warning='#FFC665' if dark else '#955300',
            danger='#FF9EA4' if dark else '#B4233B', success='#60DCBC' if dark else '#14795E')
        if self._accessibility.contrastPreference() == Qt.ContrastPreference.HighContrast and self.app.platformName() == 'windows':
            self._apply_contrast_colors(colors)
        self.resolved_mode = 'dark' if colors['dark'] else 'light'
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

    @staticmethod
    def _apply_contrast_colors(colors):
        # Read Windows' actual contrast theme, independent of our custom QPalette.
        import ctypes
        def system(index):
            rgb = ctypes.windll.user32.GetSysColor(index)
            return QColor(rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255).name()

        background, text = system(5), system(8)
        highlight, selected_text = system(13), system(14)
        colors.update(highContrast=True, dark=QColor(background).lightness() < 128)
        for key in ('canvas', 'sidebar', 'surface', 'elevated', 'subtle', 'navHover', 'navActive',
                    'navEnd', 'badge', 'selection'):
            colors[key] = background
        for key in ('text', 'secondary', 'muted', 'controlStroke', 'stroke', 'divider', 'success',
                    'warning', 'danger', 'accent', 'accentHover', 'accentPressed'):
            colors[key] = text
        colors.update(disabled=system(17), onAccent=background, primary=highlight,
                      primaryText=selected_text, primaryHover=highlight, primaryPressed=highlight)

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
