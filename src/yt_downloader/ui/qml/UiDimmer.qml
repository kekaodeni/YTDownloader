import QtQuick

Rectangle {
    color: uiColors.dark ? "#75060911" : "#4A122037"
    Behavior on opacity { NumberAnimation { duration: motion.standard; easing.type: motion.easing } }
}
