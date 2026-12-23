import QtQuick
import QtQuick.Controls.Basic

MenuItem {
    id: control
    property bool destructive: false
    implicitHeight: 36
    leftPadding: 10
    rightPadding: 12
    spacing: 10
    font.family: theme.fontFamily("Body", text)
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    property bool pointerHovered: pointerHover.hovered
    HoverHandler { id: pointerHover }
    icon.source: destructive ? assetsBase + "icons/delete_regular.svg" : ""
    icon.width: 18
    icon.height: 18
    icon.color: !enabled ? theme.state.disabled : destructive ? theme.state.danger : theme.state.secondary
    property color foreground: !enabled ? theme.state.disabled : destructive ? theme.state.danger : theme.state.text
    palette.text: foreground
    palette.windowText: foreground
    palette.highlightedText: foreground
    Accessible.name: text
    background: Rectangle {
        radius: 6
        id: menuHighlight
        objectName: "menuHighlight-" + control.text
        color: theme.state.selection
        readonly property bool active: control.enabled && (control.highlighted || control.pointerHovered)
        // Retire the old row even if its fade-in has not yet finished.
        property real intensity: active ? 1 : 0
        opacity: active ? intensity : 0
        Behavior on intensity { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
        border.width: control.visualFocus ? 1 : 0
        border.color: theme.state.accent
    }
}
