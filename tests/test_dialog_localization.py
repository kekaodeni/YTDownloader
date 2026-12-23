from PySide6.QtCore import QObject, Qt
from PySide6.QtTest import QTest
from PySide6.QtQml import QQmlExpression
from yt_downloader.core.errors import AppError, ErrorContext
from yt_downloader.services.error_actions import COOKIE_ERRORS
from yt_downloader.ui.quick_dialogs import ErrorSession
from yt_downloader.ui.quick_dialogs import UpdateSession
from yt_downloader.ui.localization import ACTION_TEXT, install_qt_zh_cn_translator
from yt_downloader.updates.models import UpdateCapability, UpdateProgress, UpdateState
from types import SimpleNamespace
from conftest import run_frames, find_item, click_item


def test_cookie_alerts_share_layout_and_keep_their_own_actions(quick_window, qapp):
    window = quick_window
    sites = {
        'COOKIE_INVALID': 'X', 'COOKIE_REQUIRED': 'YouTube', 'AUTH_REQUIRED': 'Bilibili',
        'COOKIE_DECRYPT_FAILED': 'Douyin', 'BROWSER_COOKIE_READ_FAILED': '',
        'BROWSER_PROFILE_LOCKED': 'media.example.org',
    }
    assert COOKIE_ERRORS.keys() == sites.keys()
    assert len({title for title, _, _ in COOKIE_ERRORS.values()}) == len(sites)
    for index, (code, site) in enumerate(sites.items()):
        window.i18n.setLanguage(('zh-CN', 'en-US', 'ru-RU')[index % 3])
        window.theme.set_mode('dark' if index % 2 else 'light')
        title, body, actions = COOKIE_ERRORS[code]
        error = AppError(code, '', 'Offline diagnostic\n' * 40, ErrorContext(cookie_site=site), title, body)
        calls = []
        session = ErrorSession(error, 'report', window, actions=actions,
                               action_callbacks={a: lambda a=a: calls.append(a) for a in actions})
        session.show()
        run_frames(qapp)
        assert session.state['cookieError'] and session.state['title'] == window.i18n.text(title)
        assert '{site}' not in session.state['message']
        if code == 'COOKIE_INVALID':
            assert site in session.state['message']
        close = find_item(window, 'cookieErrorClose')
        assert close.isVisible() and not find_item(window, 'dialogCancel').isVisible()
        primary, secondary = [find_item(window, 'errorAction-' + a) for a in actions]
        assert primary.x() > secondary.x() and primary.y() == secondary.y()
        assert primary.width() == secondary.width()
        assert max(primary.implicitWidth(), secondary.implicitWidth()) <= primary.width()
        assert not find_item(window, 'errorCopyReport').isVisible()
        if index == 0:
            click_item(window, find_item(window, 'errorDetails'))
            run_frames(qapp)
            view = find_item(window, 'errorDetailsViewport')
            assert view.property('contentHeight') > view.height() > 0
            assert find_item(window, 'errorCopyReport').isVisible()
            click_item(window, close)
            assert calls == []
        else:
            click_item(window, primary)
            assert calls == [actions[0]]
        assert not session.state['open']
        run_frames(qapp, 230)


def test_all_application_dialog_actions_are_localized(quick_window,qapp):
    session = quick_window.dialogs.confirm('删除历史记录','只删除记录，文件会保留。','删除记录',lambda _:None)
    run_frames(qapp)
    popup = find_item(quick_window,'dialog-confirm')
    assert popup.property('visible') and popup.property('opened')
    buttons = [x for x in popup.findChildren(QObject) if x.property('text') is not None and x.property('visible')]
    labels = {x.property('text') for x in buttons}
    assert {'取消','删除记录'} <= labels
    assert labels.isdisjoint({'Cancel','OK','Delete','Close'})
    session.reject()

def test_confirm_uses_delete_icon_only_for_removal(quick_window, qapp):
    answers = []
    for removal, label in ((True, '删除记录'), (False, '继续')):
        session = quick_window.dialogs.confirm('确认', '确定？', label, answers.append, removal=removal)
        run_frames(qapp, 350)
        button = find_item(quick_window, 'confirmAccept')
        source, undefined = QQmlExpression(quick_window.engine.rootContext(), button, 'icon.source.toString()').evaluate()
        assert button.isVisible() and not undefined
        assert source.endswith('/icons/delete_regular.svg') if removal else not source
        session.reject()
        run_frames(qapp, 300)
    assert answers == [False, False]


def test_action_map_covers_required_dialog_verbs():
    assert ACTION_TEXT == {'cancel':'取消','ok':'确定','close':'关闭','retry':'重试','open':'打开','delete':'删除'}

def test_qt_simplified_chinese_translation_is_available(qapp):
    assert install_qt_zh_cn_translator(qapp)

def test_update_error_dialog_retry_copy_close(quick_window,qapp):
    retries=[]
    dialog=ErrorSession(AppError('update','更新失败','detail'),'report',quick_window,title_text='更新失败',retry_callback=lambda:retries.append(True))
    dialog.show(); run_frames(qapp)
    popup=find_item(quick_window,'dialog-error')
    buttons=[x for x in popup.findChildren(QObject) if x.property('visible') and x.property('text')]
    assert {'重试','关闭'} <= {x.property('text') for x in buttons}
    assert '复制错误报告' not in {x.property('text') for x in buttons}
    click_item(quick_window, find_item(quick_window, 'errorDetails'))
    run_frames(qapp)
    copy_report = find_item(quick_window, 'errorCopyReport')
    assert copy_report.isVisible() and copy_report.property('text') == '复制错误报告'
    details = find_item(quick_window, 'errorDetailsText')
    assert details.isVisible() and details.property('text') == 'detail'
    assert details.height() > 0 and details.width() > 0
    assert details.height() <= find_item(quick_window, 'errorDetailsViewport').height()
    click_item(quick_window,next(x for x in buttons if x.property('text')=='重试'))
    dialog.retry()
    assert retries == [True]

def test_escape_cancels_once_and_restores_input_focus(quick_window,qapp):
    field=find_item(quick_window,'urlInput');field.forceActiveFocus()
    results=[]
    session=quick_window.dialogs.confirm('删除','确定？','删除',results.append)
    run_frames(qapp)
    assert find_item(quick_window,'dialog-confirm').property('opened')
    QTest.keyClick(quick_window.root,Qt.Key_Escape)
    run_frames(qapp)
    assert results == [False]
    assert field.hasActiveFocus()

def test_dialog_stack_preserves_existing_session(quick_window,qapp):
    first=ErrorSession(AppError('one','one','detail'),'report',quick_window)
    first.show();run_frames(qapp)
    original=find_item(quick_window,'dialog-error')
    second=quick_window.dialogs.confirm('确认','继续？','继续',lambda _:None)
    run_frames(qapp)
    assert find_item(quick_window,'dialog-error') is original
    second.reject();run_frames(qapp)
    assert original.property('opened') and first.state['open']


def test_dialog_source_messages_retranslate_while_open(quick_window,qapp):
    session=quick_window.dialogs.info(
        'Cookie 的用途与隐私说明',
        'Cookie 可代表网站登录状态，属于敏感凭据。浏览器来源由 yt-dlp 在解析或下载时读取；cookies.txt 文件仍保留在你选择的位置。请只配置自己有权访问的网站，不要分享 Cookie 文件。关闭下载页的“使用 Cookie”后，本次任务匿名访问。')
    assert session.state['title'] == 'Cookie 的用途与隐私说明'

    quick_window.i18n.setLanguage('en-US')
    run_frames(qapp)

    assert session.state['title'] == 'Cookie use and privacy'
    assert session.state['message'].startswith('Cookies can represent your signed-in state')


def test_update_dialog_dynamic_progress_retranslates_live(quick_window, qapp):
    manifest = SimpleNamespace(
        version='0.6.0', notes_zh_cn='原始中文发布说明', notes_en='Original English release notes',
        package=SimpleNamespace(compressed_size=2048),
    )
    session = UpdateSession(manifest, UpdateCapability.DOWNLOAD_AND_VERIFY, quick_window)
    session.show()
    session.set_state(UpdateState.DOWNLOADING)
    session.set_progress(UpdateProgress(512, 2048, speed=128, eta=12))
    assert session.state['progressText'].startswith('25%')

    quick_window.i18n.setLanguage('ru-RU')
    run_frames(qapp)

    assert 'осталось' in session.state['progressText']
    assert session.state['title'] == 'Обновление YT Downloader 0.6.0'
    assert session.state['notes'] == '原始中文发布说明'
    session.reject()


def test_parse_error_actions_and_history_removal_layout(quick_window, qapp):
    window = quick_window
    actions = []
    error = ErrorSession(AppError('login', '登录已失效', 'detail'), 'report', window,
                         title_text='解析失败', actions=['OPEN_COOKIE_MANAGER', 'REPARSE'],
                         action_callbacks={'OPEN_COOKIE_MANAGER': lambda: actions.append('manage')})
    error.show()
    run_frames(qapp)
    manage = find_item(window, 'errorAction-OPEN_COOKIE_MANAGER')
    reparse = find_item(window, 'errorAction-REPARSE')
    assert manage.property('appearance') == 'primary' and manage.x() > reparse.x()
    assert not find_item(window, 'errorCopyReport').isVisible()
    click_item(window, manage)
    run_frames(qapp)
    assert actions == ['manage']
    window.dialogs.confirm('删除历史记录？', '已下载的文件会保留。', '删除', actions.append, removal=True)
    run_frames(qapp)
    accept = find_item(window, 'confirmAccept')
    cancel = find_item(window, 'dialogCancel')
    assert accept.width() == cancel.width() and accept.height() == cancel.height()
    assert accept.x() > cancel.x() and accept.y() == cancel.y()
    click_item(window, cancel)
    assert actions == ['manage', False]
