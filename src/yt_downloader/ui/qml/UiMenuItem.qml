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
    // Let Menu own the single active row when switching input devices.
    hoverEnabled: true
    icon.source: destructive ? iconsBase + "delete_regular.svg" : ""
    icon.width: 18
    icon.height: 18
    icon.color: !enabled ? uiColors.disabled : destructive ? uiColors.danger : uiColors.secondary
    property color foreground: !enabled ? uiColors.disabled : destructive ? uiColors.danger : uiColors.text
    palette.text: foreground
    palette.windowText: foreground
    palette.highlightedText: foreground
    Accessible.name: text
    background: Rectangle {
        radius: 6
        id: menuHighlight
        objectName: "menuHighlight-" + control.text
        color: uiColors.selection
        readonly property bool active: control.enabled && control.highlighted
        // Retire the old row even if its fade-in has not yet finished.
        property real intensity: active ? 1 : 0
        opacity: active ? intensity : 0
        Behavior on intensity { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
        border.width: control.visualFocus ? 1 : 0
        border.color: uiColors.accent
    }
}
