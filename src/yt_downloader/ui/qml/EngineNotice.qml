import QtQuick
import QtQuick.Layouts

Rectangle {
    id: notice
    property var m: i18n.messages
    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 24
    width: Math.min(430, parent.width - 48); height: content.implicitHeight + 36
    color: theme.state.elevated; radius: 10; border.color: theme.state.controlStroke
    enabled: engines.state.notice && !shell.state.notificationVisible
    opacity: enabled ? 1 : 0; visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: motion.fast } }
    Timer { running: notice.enabled; interval: 16000; onTriggered: engines.later() }
    MouseArea { anchors.fill: parent }
    ColumnLayout {
        id: content; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 18; spacing: 10
        UiText { Layout.fillWidth: true; role: "SectionTitle"; text: "yt-dlp  ·  " + notice.m["update.available"]; wrapMode: Text.Wrap }
        UiText { Layout.fillWidth: true; text: engines.state.active + "   →   " + engines.state.available; wrapMode: Text.WrapAnywhere }
        Flow {
            Layout.fillWidth: true; spacing: 8
            UiButton { text: notice.m["common.later"]; onClicked: engines.later() }
            UiButton { text: notice.m["common.view_update"]; appearance: "primary"; onClicked: engines.openSettings() }
        }
    }
}
