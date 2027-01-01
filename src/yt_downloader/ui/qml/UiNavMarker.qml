import QtQuick

Rectangle {
    property bool selected: false
    property bool secondary: false
    radius: 10
    color: uiColors.navActive
    border.width: uiColors.highContrast ? 1 : 0
    border.color: uiColors.text
    opacity: selected ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
    Rectangle {
        width: 3; height: parent.secondary ? 16 : 22; radius: 1.5
        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter
        color: uiColors.accent
    }
}
