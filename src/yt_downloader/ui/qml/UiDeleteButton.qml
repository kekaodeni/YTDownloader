import QtQuick

UiButton {
    id: control
    appearance: "danger"
    icon.source: iconsBase + "delete_regular.svg"
    icon.width: 17; icon.height: 17
    readonly property bool emphasized: enabled && (hovered || down || visualFocus)
    palette.buttonText: !enabled ? uiColors.disabled : emphasized ? uiColors.danger : uiColors.text
    background: Rectangle {
        radius: 7
        color: !control.enabled ? uiColors.subtle : control.emphasized
             ? Qt.tint(uiColors.surface, Qt.alpha(uiColors.danger, control.down ? .13 : .06))
             : uiColors.surface
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? uiColors.accent : control.emphasized
                    ? Qt.tint(uiColors.controlStroke, Qt.alpha(uiColors.danger, .4)) : uiColors.controlStroke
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
