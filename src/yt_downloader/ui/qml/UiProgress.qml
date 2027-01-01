import QtQuick

Rectangle {
    id: root
    property real value: 0
    property bool indeterminate: false
    property bool immediate: false
    property color fillColor: uiColors.accent
    property color endColor: uiColors.dark ? "#99DFF8" : "#369DF5"
    property real visualValue: Math.max(0, Math.min(1, value))
    implicitHeight: 4
    radius: height / 2
    color: uiColors.subtle
    clip: true
    Accessible.role: Accessible.ProgressBar
    Accessible.name: i18n.messages["ui.download_progress"]
    Accessible.description: indeterminate ? i18n.messages["ui.processing"] : Math.round(value * 100) + "%"
    Behavior on visualValue {
        enabled: !root.immediate && !motion.reduced && root.visible && !root.indeterminate
        SmoothedAnimation { duration: motion.fast; velocity: -1 }
    }
    Rectangle {
        width: root.width * root.visualValue
        height: parent.height; radius: height / 2
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: root.fillColor }
            GradientStop { position: 1; color: root.endColor }
        }
        visible: !root.indeterminate
    }
    Loader {
        anchors.fill: parent
        active: root.indeterminate && root.visible
        sourceComponent: UiFlowLine { busy: true }
    }
}
