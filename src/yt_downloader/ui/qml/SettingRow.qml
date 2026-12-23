import QtQuick
import QtQuick.Layouts

Item {
    id: row
    default property alias controls: actions.data
    property string label: ""
    property string symbol: ""
    property string description: ""
    property real controlWidth: 240
    property bool separator: false
    readonly property real effectiveControlWidth: Math.min(width, Math.max(controlWidth, actions.implicitWidth))
    implicitHeight: Math.max(54, grid.implicitHeight + 16)
    HoverHandler { id: pointer }
    Rectangle {
        anchors.fill: parent; anchors.leftMargin: -8; anchors.rightMargin: -8
        color: theme.state.subtle; radius: 6
        opacity: pointer.hovered ? .48 : 0
        Behavior on opacity { NumberAnimation { duration: motion.micro } }
    }
    GridLayout {
        id: grid
        anchors.left: parent.left; anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        columns: row.width - row.effectiveControlWidth < 180 ? 1 : 2
        columnSpacing: 24; rowSpacing: 10
        RowLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 12
            UiGlyph { visible: row.symbol !== ""; name: visible ? row.symbol : "info"; size: 20 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                UiText { objectName: "settingRowLabel"; Layout.fillWidth: true; text: row.label; wrapMode: Text.Wrap }
                UiText { objectName: "settingRowDescription"; Layout.fillWidth: true; visible: text.length > 0; text: row.description; role: "Caption"; color: theme.state.secondary; wrapMode: Text.WrapAnywhere }
            }
        }
        RowLayout {
            id: actions
            // A zero control width keeps adjacent actions together, even
            // when the label wraps onto a separate line.
            Layout.fillWidth: grid.columns === 1 && row.controlWidth > 0
            Layout.preferredWidth: row.effectiveControlWidth
            Layout.maximumWidth: grid.columns === 1 ? row.width : row.effectiveControlWidth
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            spacing: 8
        }
    }
    Rectangle { visible: row.separator; height: 1; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; color: theme.state.stroke; opacity: .45 }
}
