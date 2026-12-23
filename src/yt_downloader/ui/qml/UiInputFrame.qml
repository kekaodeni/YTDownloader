import QtQuick

Rectangle {
    id: frame
    required property bool focused
    required property bool interactive
    required property bool hovered
    property int outset: 2
    radius: 7
    color: frame.interactive ? theme.state.surface : theme.state.subtle
    border.width: 1
    border.color: frame.focused ? theme.state.accent
                : frame.interactive && frame.hovered ? Qt.tint(theme.state.controlStroke, Qt.alpha(theme.state.secondary, .36))
                : theme.state.controlStroke
    Behavior on border.color { ColorAnimation { duration: motion.reduced ? 0 : motion.micro } }

    // The outer stroke stays outside the text box and never affects layout.
    Rectangle {
        anchors.fill: parent; anchors.margins: -frame.outset
        radius: parent.radius + frame.outset
        color: "transparent"
        border.width: frame.outset
        border.color: theme.state.accent
        opacity: frame.focused ? (theme.state.dark ? .18 : .14) : 0
        Behavior on opacity { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
    }
}
