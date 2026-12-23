from PySide6.QtGui import QColor
from PySide6.QtQuick import QSGRendererInterface

from conftest import run_frames
from yt_downloader.ui.quick_window import _colorref


def test_windows_caption_color_uses_bgr_order():
    assert _colorref("#123456") == 0x563412


def test_dark_sidebar_stays_opaque_over_a_light_backdrop(quick_window, qapp):
    w = quick_window
    w._select_page(3)
    w.settings_page.selectCategory(0)
    for mode in ('light', 'dark', 'system', 'dark'):
        w.theme.set_mode(mode)
        # Exercise both the native material and fallback paths even offscreen.
        for mica in (True, False):
            w.root.setProperty('mica', mica)
            run_frames(qapp, 120)
            dark = w.theme.state['dark']
            software = w.root.rendererInterface().graphicsApi() == QSGRendererInterface.GraphicsApi.Software
            assert w.root.property('translucentSidebar') == (mica and not dark and not software)
            if dark:
                assert w.root.color() == QColor(w.theme.state['canvas'])
            im = w.grab()
            dpr = w.root.devicePixelRatio()
            sidebar = im.pixelColor(round(5*dpr), round(280*dpr))
            canvas = im.pixelColor(round(220*dpr), round(280*dpr))
            assert sidebar.alpha() == 255
            assert canvas == QColor(w.theme.state['canvas'])
            assert abs(sidebar.lightness() - canvas.lightness()) < 10
