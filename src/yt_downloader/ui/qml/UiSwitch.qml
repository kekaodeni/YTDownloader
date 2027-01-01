import QtQuick
import QtQuick.Controls.Basic

Switch {
    id: control
    property bool trailing: false
    implicitHeight: 36
    hoverEnabled: true
    // The content label already reserves the 54 px occupied by the track.
    implicitWidth: text.length ? Math.max(62, implicitContentWidth + (control.trailing ? 0 : 4)) : 40
    padding: 0
    font.family: theme.fontFamily("Body", text)
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    spacing: 12
    opacity: enabled ? 1 : .62
    Behavior on opacity { NumberAnimation { duration: motion.micro } }
    indicator: Rectangle {
        x: control.trailing ? control.width - width : 0; y: (control.height - height) / 2
        width: control.trailing ? 34 : 40; height: control.trailing ? 18 : 21; radius: 11
        color: control.checked ? (control.hovered ? uiColors.accentHover : uiColors.accent) : control.hovered ? uiColors.subtle : uiColors.canvas
        border.width: control.visualFocus ? 2 : control.checked ? 0 : 1
        border.color: control.visualFocus ? uiColors.text : uiColors.muted
        Behavior on color { ColorAnimation { duration: motion.fast } }
        Rectangle {
            width: control.down ? 17 : control.hovered ? 14 : 12; height: control.hovered ? 14 : 12
            radius: height / 2; anchors.verticalCenter: parent.verticalCenter
            Behavior on width { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
            Behavior on height { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
            property real knobCenter: control.checked ? parent.width - parent.height / 2 : parent.height / 2
            x: knobCenter - width / 2
            color: control.checked ? uiColors.accentText : uiColors.secondary
            Behavior on color { ColorAnimation { duration: motion.fast } }
            Behavior on knobCenter { NumberAnimation { duration: motion.reduced ? 0 : motion.fast; easing.type: motion.easing } }
        }
    }
    contentItem: UiText { text: control.text; leftPadding: !control.trailing && control.text.length ? 54 : 0; rightPadding: control.trailing ? 46 : 0; color: control.enabled ? (control.trailing ? uiColors.secondary : uiColors.text) : uiColors.disabled }
}
