import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

UiButton {
    id: navButton
    property bool compact: false
    property bool secondary: false
    property string iconName: ""
    property bool filledIcon: false
    property color foreground: !enabled ? theme.state.disabled : selected ? theme.state.accent : theme.state.text
    Behavior on foreground { ColorAnimation { duration: motion.micro } }
    appearance: "nav"
    hint: compact || label.truncated ? text : ""
    leftPadding: compact ? 14 : 12
    rightPadding: 12
    implicitHeight: secondary ? Math.max(38, label.implicitHeight + 12) : 44
    Accessible.role: Accessible.PageTab
    Accessible.selected: selected
    background: Rectangle {
        radius: 10
        // Press feedback comes from UiButton's existing scale, not darkening.
        color: navButton.selected ? "transparent" : theme.state.navHover
        opacity: (!navButton.selected && navButton.hovered) || navButton.visualFocus ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: motion.micro } }
        border.width: navButton.visualFocus ? 2 : 0
        border.color: theme.state.accent
    }
    contentItem: RowLayout {
        spacing: 12
        ToolButton {
            Layout.preferredWidth: 20; Layout.preferredHeight: 20
            padding: 0; enabled: false; Accessible.ignored: true
            icon.source: assetsBase + "icons/" + navButton.iconName + (navButton.selected && navButton.filledIcon ? "_filled.svg" : "_regular.svg")
            icon.width: 20; icon.height: 20; icon.color: navButton.foreground
            background: null
        }
        UiText {
            id: label
            Layout.fillWidth: true
            visible: !navButton.compact
            text: navButton.text
            font.family: navButton.font.family
            font.pointSize: navButton.font.pointSize
            font.weight: navButton.selected ? Font.DemiBold : Font.Normal
            color: navButton.foreground
            wrapMode: navButton.secondary ? Text.Wrap : Text.NoWrap
            elide: navButton.secondary ? Text.ElideNone : Text.ElideRight
        }
    }
}
