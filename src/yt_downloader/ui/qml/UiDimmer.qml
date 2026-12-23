import QtQuick

Rectangle {
    color: theme.state.dark ? "#75060911" : "#4A122037"
    Behavior on opacity { NumberAnimation { duration: motion.standard; easing.type: motion.easing } }
}
