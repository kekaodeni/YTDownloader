import QtQuick

// Use the resolved palette, including system mode. One live, non-interactive
// miniature shares the theme selector's row and never takes keyboard focus.
Rectangle {
    id: preview
    implicitWidth: 128; implicitHeight: 74
    Accessible.ignored: true
    color: uiColors.sidebar
    radius: 6; border.color: uiColors.controlStroke
    Behavior on color { ColorAnimation { duration: motion.fast } }
    Column {
        x: 6; y: 10; spacing: 5
        Repeater {
            model: 3
            Rectangle {
                required property int index
                width: 22; height: 4; radius: 2
                color: index ? uiColors.muted : uiColors.accent
                opacity: index ? .35 : 1
            }
        }
    }
    Rectangle {
        anchors.fill: parent; anchors.margins: 1; anchors.leftMargin: 34
        topRightRadius: 5; bottomRightRadius: 5
        color: uiColors.canvas
        Behavior on color { ColorAnimation { duration: motion.fast } }
        Rectangle { x: 7; y: 9; width: 34; height: 5; radius: 2; color: uiColors.text }
        Rectangle {
            x: 7; y: 19; width: parent.width - 14; height: 12; radius: 3
            color: uiColors.surface; border.color: uiColors.stroke
            Rectangle { width: 18; height: 12; anchors.right: parent.right; radius: 3; color: uiColors.accent }
        }
        Rectangle {
            x: 7; y: 36; width: parent.width - 14; height: 28; radius: 3
            color: uiColors.surface; border.color: uiColors.stroke
            Rectangle { x: 5; y: 5; width: 23; height: 18; radius: 2; color: uiColors.selection }
            Rectangle { x: 33; y: 8; width: 29; height: 3; radius: 1.5; color: uiColors.muted }
            Rectangle { x: 33; y: 16; width: 38; height: 3; radius: 1.5; color: uiColors.accent }
        }
    }
}
