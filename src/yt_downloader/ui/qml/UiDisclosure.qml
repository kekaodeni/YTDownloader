import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Button {
    id: control
    property string iconName: "settings"
    property string label: ""
    property bool expanded: false
    property bool compact: false

    objectName: "advancedOptionsToggle"
    leftPadding: compact ? 4 : 12; rightPadding: compact ? 4 : 12
    implicitHeight: 42
    implicitWidth: 260
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    font.family: theme.fontFamily("Button", label)
    font.pointSize: theme.fontSize("Button")
    font.weight: theme.fontWeight("Button")
    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.description: expanded ? i18n.messages["download.advanced_expanded"] : i18n.messages["download.advanced_collapsed"]
    background: Rectangle {
        radius: uiSizes.controlRadius
        color: !control.enabled ? uiColors.subtle
             : control.down ? uiColors.stroke
             : control.hovered ? uiColors.subtle
             : uiColors.surface
        border.width: control.visualFocus ? 2 : control.compact && !uiColors.highContrast ? 0 : 1
        border.color: control.visualFocus ? uiColors.accent : uiColors.stroke
        Behavior on color { ColorAnimation { duration: motion.micro } }
    }

    contentItem: RowLayout {
        spacing: control.compact ? 8 : 12
        ToolButton {
            padding: 0; enabled: false; Accessible.ignored: true; background: null
            icon.source: iconsBase + control.iconName + "_regular.svg"
            icon.color: control.compact ? uiColors.muted : uiColors.text; icon.width: 18; icon.height: 18
            Layout.preferredWidth: 18
            Layout.preferredHeight: 18
            opacity: control.enabled ? 1 : 0.55
        }
        UiText {
            Layout.fillWidth: true
            text: control.label
            role: "Button"
            color: control.enabled ? (control.compact ? uiColors.secondary : uiColors.text) : uiColors.disabled
            elide: Text.ElideRight
        }
        Image {
            visible: !control.compact
            source: iconsBase + (uiColors.dark ? "chevron_down_dark.svg" : "chevron_down_light.svg")
            sourceSize.width: 14
            sourceSize.height: 14
            Layout.preferredWidth: 14
            Layout.preferredHeight: 14
            rotation: control.expanded ? 0 : -90
            Behavior on rotation { NumberAnimation { duration: motion.reduced ? 0 : motion.fast; easing.type: motion.easing } }
        }
    }
}
