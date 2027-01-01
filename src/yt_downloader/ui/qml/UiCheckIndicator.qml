import QtQuick

Rectangle {
    id: indicator
    required property var control
    readonly property bool selected: control.checkState !== Qt.Unchecked
    implicitWidth: 20
    implicitHeight: 20
    radius: 5
    x: control.leftPadding
    y: (control.height - height) / 2
    color: !control.enabled ? uiColors.subtle : selected ? uiColors.accent
        : control.hovered ? uiColors.subtle : uiColors.surface
    border.width: control.visualFocus ? 2 : 1
    border.color: selected || control.visualFocus ? uiColors.accent : uiColors.stroke
    Behavior on color { ColorAnimation { duration: motion.fast } }
    Behavior on border.color { ColorAnimation { duration: motion.fast } }
    Text {
        anchors.centerIn: parent
        text: indicator.control.checkState === Qt.PartiallyChecked ? "−" : "✓"
        color: indicator.control.enabled ? uiColors.accentText : uiColors.disabled
        font.pixelSize: 14
        font.bold: true
        opacity: indicator.selected ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
    }
}
