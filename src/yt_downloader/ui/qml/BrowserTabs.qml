import QtQuick
import QtQuick.Layouts

Rectangle {
    id: tabs
    required property string currentBrowser
    required property string buttonPrefix
    signal chosen(string browser)
    implicitWidth: 390; implicitHeight: 42
    radius: 8; color: theme.state.subtle
    Accessible.role: Accessible.Grouping
    Accessible.name: i18n.messages["browser.choose_browser"]
    RowLayout {
        anchors.fill: parent; anchors.margins: 3; spacing: 2
        Repeater {
            model: ["chrome", "edge", "firefox"]
            delegate: UiButton {
                required property string modelData
                objectName: tabs.buttonPrefix + modelData
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.preferredWidth: modelData === "edge" ? Math.max((tabs.width - 10) / 3, implicitContentWidth + 12) : (tabs.width - 10) / 3
                Layout.minimumWidth: implicitContentWidth + 6
                text: modelData === "edge" ? "Microsoft Edge" : modelData === "chrome" ? "Chrome" : "Firefox"
                selected: tabs.currentBrowser === modelData
                Accessible.selected: selected
                leftPadding: 3; rightPadding: 3
                background: Rectangle {
                    radius: 6
                    // Interpolate between opaque surfaces. Transparent black
                    // would darken the tab while it loses hover or selection.
                    color: parent.selected ? theme.state.surface : parent.hovered ? theme.state.selection : tabs.color
                    border.width: parent.visualFocus ? 2 : parent.selected ? 1 : 0
                    border.color: parent.visualFocus ? theme.state.accent : theme.state.stroke
                    Behavior on color { ColorAnimation { duration: motion.micro } }
                }
                onClicked: tabs.chosen(modelData)
            }
        }
    }
}
