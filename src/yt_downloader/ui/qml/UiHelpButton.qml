import QtQuick

UiButton {
    id: control
    appearance: "quiet"
    spacing: 8
    icon.width: 17; icon.height: 17
    icon.color: uiColors.accent
    palette.buttonText: uiColors.accent
    palette.brightText: uiColors.accent
    implicitWidth: Math.ceil(implicitContentWidth) + leftPadding + rightPadding + 2
    background: Rectangle {
        radius: 7
        color: control.down ? uiColors.stroke : control.hovered || control.checked ? uiColors.selection : uiColors.surface
        border.color: control.visualFocus ? uiColors.accent : control.hovered ? uiColors.controlStroke : uiColors.stroke
        border.width: control.visualFocus ? 2 : 1
        Behavior on color { ColorAnimation { duration: motion.micro } }
    }
}
