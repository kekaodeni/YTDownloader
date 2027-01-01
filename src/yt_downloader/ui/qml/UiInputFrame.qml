import QtQuick

Rectangle {
    id: frame
    required property bool focused
    required property bool interactive
    required property bool hovered
    property int outset: 2
    property bool flat: false
    property bool integrated: false
    visible: !integrated
    radius: uiSizes.controlRadius
    color: integrated ? "transparent" : frame.interactive && (!flat || focused || hovered) ? uiColors.surface : uiColors.subtle
    border.width: 1
    border.color: frame.focused ? uiColors.accent
                : integrated && !uiColors.highContrast ? "transparent"
                : flat && !hovered && !uiColors.highContrast ? "transparent"
                : frame.interactive && frame.hovered ? Qt.tint(uiColors.controlStroke, Qt.alpha(uiColors.secondary, .36))
                : uiColors.controlStroke
    Behavior on border.color { ColorAnimation { duration: motion.reduced ? 0 : motion.micro } }

    // The outer stroke stays outside the text box and never affects layout.
    Rectangle {
        anchors.fill: parent; anchors.margins: -frame.outset
        radius: parent.radius + frame.outset
        color: "transparent"
        border.width: frame.outset
        border.color: uiColors.accent
        opacity: frame.focused ? (uiColors.dark ? .18 : .14) : 0
        Behavior on opacity { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
    }
}
