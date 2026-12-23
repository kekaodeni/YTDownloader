import QtQuick
import QtQuick.Controls.Basic

Button {
    id: control
    property string appearance: "normal"
    property bool selected: false
    property string hint: ""
    implicitHeight: 38
    implicitWidth: Math.max(38, implicitContentWidth + leftPadding + rightPadding)
    leftPadding: 14
    rightPadding: 14
    spacing: 8
    hoverEnabled: true
    font.family: theme.fontFamily("Button", text)
    font.pointSize: theme.fontSize("Button")
    font.weight: theme.fontWeight("Button")
    palette.buttonText: !enabled ? theme.state.disabled : appearance === "primary" ? theme.state.onAccent : (appearance === "danger" || appearance === "destructive") ? theme.state.danger : selected ? theme.state.accent : theme.state.text
    Behavior on palette.buttonText { ColorAnimation { duration: motion.micro } }
    icon.width: 20
    icon.height: 20
    icon.color: palette.buttonText
    Accessible.name: text || hint
    ToolTip.text: hint
    ToolTip.visible: hovered && hint.length > 0
    ToolTip.delay: 700
    scale: down ? motion.pressedScale : 1
    Behavior on scale { NumberAnimation { duration: control.down ? motion.press : motion.release; easing.type: motion.easing } }
    background: Rectangle {
        radius: 7
        readonly property bool quiet: control.appearance === "quiet" || control.appearance === "nav"
        // Keep RGB opaque; animate coverage separately to avoid a black midpoint.
        opacity: quiet && control.enabled && !control.selected && !control.down && !control.hovered && !control.visualFocus ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: motion.micro } }
        color: !control.enabled ? theme.state.subtle
             : control.appearance === "destructive" ? Qt.tint(theme.state.elevated, Qt.alpha(theme.state.danger, control.down ? .21 : control.hovered ? .15 : .09))
             : control.appearance === "primary" ? (control.down ? theme.state.accentPressed : control.hovered ? theme.state.accentHover : theme.state.accent) : control.selected ? theme.state.selection : control.down ? theme.state.stroke : control.hovered ? theme.state.subtle : quiet ? theme.state.subtle : theme.state.surface
        border.width: control.visualFocus ? 2 : control.appearance === "normal" || control.appearance === "danger" ? 1 : 0
        border.color: control.visualFocus ? theme.state.accent
                    : control.enabled && control.hovered ? Qt.tint(theme.state.controlStroke, Qt.alpha(theme.state.accent, .32))
                    : theme.state.controlStroke
        Rectangle {
            visible: !parent.quiet && control.enabled && control.appearance !== "destructive"
            anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
            height: 1; width: Math.max(0, parent.width - 7)
            color: control.appearance === "primary" ? Qt.alpha(theme.state.onAccent, .22) : Qt.alpha(theme.state.text, .1)
        }
        Behavior on border.color { ColorAnimation { duration: motion.micro } }
        Behavior on color { ColorAnimation { duration: motion.micro } }
    }
}
