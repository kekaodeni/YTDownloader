import QtQuick

UiButton {
    id: control
    appearance: "quiet"
    spacing: 8
    icon.width: 17; icon.height: 17
    icon.color: theme.state.accent
    palette.buttonText: theme.state.accent
    palette.brightText: theme.state.accent
    implicitWidth: Math.ceil(implicitContentWidth) + leftPadding + rightPadding + 2
    background: Rectangle {
        radius: 7
        color: control.down ? theme.state.stroke : control.hovered || control.checked ? theme.state.selection : theme.state.surface
        border.color: control.visualFocus ? theme.state.accent : control.hovered ? theme.state.controlStroke : theme.state.stroke
        border.width: control.visualFocus ? 2 : 1
        Behavior on color { ColorAnimation { duration: motion.micro } }
    }
}
