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
    palette.buttonText: !enabled ? uiColors.disabled : appearance === "primary" ? uiColors.primaryText : (appearance === "danger" || appearance === "destructive") ? uiColors.danger : selected ? uiColors.accent : uiColors.text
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
        radius: uiSizes.controlRadius
        readonly property bool quiet: control.appearance === "quiet" || control.appearance === "nav"
        // Keep RGB opaque; animate coverage separately to avoid a black midpoint.
        opacity: quiet && !control.selected && !control.down && !control.hovered && !control.visualFocus ? 0 : 1
        Behavior on opacity { NumberAnimation { duration: motion.micro } }
        color: !control.enabled ? uiColors.subtle
             : control.appearance === "destructive" ? Qt.tint(uiColors.elevated, Qt.alpha(uiColors.danger, control.down ? .21 : control.hovered ? .15 : .09))
             : control.appearance === "primary" ? (control.down ? uiColors.primaryPressed : control.hovered ? uiColors.primaryHover : uiColors.primary) : control.selected ? uiColors.selection : control.down ? uiColors.stroke : control.hovered ? uiColors.subtle : quiet ? uiColors.subtle : uiColors.surface
        border.width: control.visualFocus ? 2 : control.appearance === "normal" || control.appearance === "danger" ? 1 : 0
        border.color: control.visualFocus ? uiColors.accent
                    : control.enabled && control.hovered ? Qt.tint(uiColors.controlStroke, Qt.alpha(uiColors.accent, .32))
                    : uiColors.controlStroke
        Rectangle {
            visible: !parent.quiet && control.enabled && control.appearance !== "destructive"
            anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
            height: 1; width: Math.max(0, parent.width - 7)
            color: control.appearance === "primary" ? Qt.alpha(uiColors.primaryText, .18) : Qt.alpha(uiColors.text, .1)
        }
        Behavior on border.color { ColorAnimation { duration: motion.micro } }
        Behavior on color { ColorAnimation { duration: motion.micro } }
    }
}
