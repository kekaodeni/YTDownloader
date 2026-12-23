import QtQuick

Rectangle {
    property bool selected: false
    property bool secondary: false
    radius: 10
    color: theme.state.navActive
    border.color: Qt.alpha(theme.state.text, theme.state.dark ? .07 : .045)
    opacity: selected ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
    Rectangle {
        width: 3; height: parent.secondary ? 16 : 20; radius: 1.5
        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter
        color: theme.state.accent
    }
}
