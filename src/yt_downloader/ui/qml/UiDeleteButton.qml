import QtQuick

UiButton {
    id: control
    appearance: "danger"
    icon.source: assetsBase + "icons/delete_regular.svg"
    icon.width: 17; icon.height: 17
    readonly property bool emphasized: enabled && (hovered || down || visualFocus)
    palette.buttonText: !enabled ? theme.state.disabled : emphasized ? theme.state.danger : theme.state.text
    background: Rectangle {
        radius: 7
        color: !control.enabled ? theme.state.subtle : control.emphasized
             ? Qt.tint(theme.state.surface, Qt.alpha(theme.state.danger, control.down ? .13 : .06))
             : theme.state.surface
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? theme.state.accent : control.emphasized
                    ? Qt.tint(theme.state.controlStroke, Qt.alpha(theme.state.danger, .4)) : theme.state.controlStroke
        Behavior on color { ColorAnimation { duration: motion.micro } }
        Behavior on border.color { ColorAnimation { duration: motion.micro } }
        Rectangle {
            visible: control.enabled
            anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
            width: Math.max(0, parent.width - 7); height: 1
            color: Qt.alpha(control.palette.buttonText, .1)
        }
    }
}
