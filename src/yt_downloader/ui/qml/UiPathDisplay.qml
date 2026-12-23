import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: strip
    required property string path
    required property string label
    property string fieldName: ""
    property string copyName: ""
    property string glyph: "folder"
    property string copyHint: i18n.messages["common.copy_path"]
    property string openName: ""
    property string openLabel: ""
    property bool canOpen: true
    signal openRequested()
    property bool showIcon: true
    UiGlyph {
        visible: strip.showIcon
        anchors.left: parent.left; anchors.leftMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        name: strip.glyph; size: 17
    }
    Layout.fillWidth: true; Layout.minimumWidth: 0
    implicitHeight: Math.max(42, pathField.implicitHeight)
    color: theme.state.subtle; radius: 7
    border.color: pathField.activeFocus ? theme.state.accent : "transparent"
    TextArea {
        id: pathField
        objectName: strip.fieldName
        anchors.leftMargin: strip.showIcon ? 29 : 0
        anchors.left: parent.left; anchors.right: openAction.left
        anchors.verticalCenter: parent.verticalCenter
        text: strip.path
        readOnly: true; selectByMouse: true; persistentSelection: true
        wrapMode: TextEdit.WrapAnywhere; textFormat: TextEdit.PlainText
        padding: 10
        color: theme.state.secondary; selectionColor: theme.state.selection; selectedTextColor: theme.state.text
        font.family: theme.fontFamily("Secondary", text); font.pointSize: theme.fontSize("Secondary")
        Accessible.name: strip.label
        background: null
        onTextChanged: copied.stop()
    }
    UiButton {
        id: openAction
        objectName: strip.openName
        anchors.right: copyPath.left
        anchors.verticalCenter: parent.verticalCenter
        visible: strip.openLabel.length > 0
        enabled: visible && strip.canOpen
        appearance: "quiet"
        text: strip.openLabel
        // Keep the path readable at small widths and with long translations.
        TextMetrics { id: openText; font: openAction.font; text: openAction.text }
        readonly property bool compact: strip.width < 270 + openText.advanceWidth
        display: compact ? AbstractButton.IconOnly : AbstractButton.TextOnly
        icon.source: compact && visible ? assetsBase + "icons/open_regular.svg" : ""
        icon.width: 17; icon.height: 17
        hint: compact ? text : ""
        Accessible.name: text
        width: !visible ? 0 : compact ? 34 : implicitWidth
        height: 34; leftPadding: 8; rightPadding: 8
        palette.buttonText: enabled ? theme.state.accent : theme.state.disabled
        onClicked: strip.openRequested()
    }
    UiButton {
        id: copyPath
        objectName: strip.copyName
        anchors.right: parent.right; anchors.rightMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        appearance: "quiet"
        width: 34; height: 34; padding: 0; leftPadding: 0; rightPadding: 0
        icon.width: 17; icon.height: 17
        icon.source: assetsBase + (copied.running ? "icons/check_regular.svg" : "icons/copy_regular.svg")
        icon.color: copied.running ? theme.state.success : theme.state.accent
        hint: strip.copyHint
        enabled: pathField.text.length > 0
        onClicked: {
            pathField.selectAll()
            pathField.copy()
            pathField.deselect()
            copied.restart()
        }
        Timer { id: copied; interval: 1500 }
    }
}
