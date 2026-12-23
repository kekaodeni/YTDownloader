import QtQuick
import QtQuick.Controls.Basic

Switch {
    id: control
    implicitHeight: 36
    hoverEnabled: true
    // The content label already reserves the 54 px occupied by the track.
    implicitWidth: text.length ? Math.max(62, implicitContentWidth + 4) : 40
    padding: 0
    font.family: theme.fontFamily("Body", text)
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    spacing: 12
    opacity: enabled ? 1 : .62
    Behavior on opacity { NumberAnimation { duration: motion.micro } }
    indicator: Rectangle {
        x: 0; y: (control.height - height) / 2
        width: 40; height: 21; radius: 11
        color: control.checked ? (control.hovered ? theme.state.accentHover : theme.state.accent) : control.hovered ? theme.state.subtle : theme.state.canvas
        border.width: control.visualFocus ? 2 : control.checked ? 0 : 1
        border.color: control.visualFocus ? theme.state.text : theme.state.muted
        Behavior on color { ColorAnimation { duration: motion.fast } }
        Rectangle {
            width: control.down ? 17 : control.hovered ? 14 : 12; height: control.hovered ? 14 : 12
            radius: height / 2; anchors.verticalCenter: parent.verticalCenter
            Behavior on width { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
            Behavior on height { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
            property real knobCenter: control.checked ? 29.5 : 10.5
            x: knobCenter - width / 2
            color: control.checked ? theme.state.onAccent : theme.state.secondary
            Behavior on color { ColorAnimation { duration: motion.fast } }
            Behavior on knobCenter { NumberAnimation { duration: motion.reduced ? 0 : motion.fast; easing.type: motion.easing } }
        }
    }
    contentItem: UiText { text: control.text; leftPadding: control.text.length ? 54 : 0; color: control.enabled ? theme.state.text : theme.state.disabled }
}
