import QtQuick
import QtQuick.Controls.Basic

ToolButton {
    required property string name
    property int size: 18
    property color tint: theme.state.secondary
    Accessible.ignored: true
    focusPolicy: Qt.NoFocus
    enabled: false
    padding: 0
    background: null
    implicitWidth: size; implicitHeight: size
    icon.source: assetsBase + "icons/" + name + "_regular.svg"
    icon.width: size; icon.height: size; icon.color: tint
}
