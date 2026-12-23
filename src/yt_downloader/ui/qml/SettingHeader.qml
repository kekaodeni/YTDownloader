import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Keep commands against the common trailing edge. At narrow widths they
// move below the label, where they can wrap without shrinking their text.
Item {
    id: header
    default property alias controls: actions.data
    property string title: ""
    property string subtitle: ""
    property string statusText: ""
    property string titleRole: "CardTitle"
    property int labelSpace: 248
    property color subtitleColor: theme.state.secondary
    property string iconName: ""
    property int step: 0
    property bool appLogo: false
    Layout.fillWidth: true
    implicitHeight: grid.implicitHeight
    GridLayout {
        id: grid
        width: parent.width
        columns: header.width >= actions.naturalWidth + header.labelSpace ? 2 : 1
        columnSpacing: 20; rowSpacing: 12
        RowLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0
            spacing: header.appLogo ? 16 : 12
            Image {
                objectName: header.appLogo ? "aboutAppIcon" : ""
                visible: header.appLogo
                source: visible ? assetsBase + "app-icon.png" : ""
                Layout.preferredWidth: 54; Layout.preferredHeight: 54
                // Downsample the large transparent artwork before compositing it.
                readonly property int pixels: Math.round(54 * Screen.devicePixelRatio)
                sourceSize: Qt.size(pixels, pixels)
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
            Rectangle {
                visible: header.step > 0 || header.iconName.length > 0
                implicitWidth: header.step ? 30 : 36; implicitHeight: implicitWidth
                radius: header.step ? width / 2 : 9
                color: theme.state.selection
                UiText {
                    anchors.centerIn: parent; visible: header.step > 0
                    text: header.step; role: "CardTitle"; color: theme.state.accent
                }
                ToolButton {
                    anchors.centerIn: parent
                    visible: header.iconName.length > 0
                    enabled: false; Accessible.ignored: true; background: null
                    icon.source: header.iconName ? assetsBase + "icons/" + header.iconName + "_regular.svg" : ""
                    icon.color: theme.state.accent; icon.width: 20; icon.height: 20
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 4
                UiText {
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    role: header.titleRole; text: header.title
                    wrapMode: Text.Wrap
                }
                Flow {
                    Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.preferredWidth: 0
                    visible: header.subtitle.length > 0 || header.statusText.length > 0
                    spacing: 10
                    UiText {
                        width: Math.min(parent.width, implicitWidth)
                        text: header.subtitle; role: "Secondary"; color: header.subtitleColor; wrapMode: Text.Wrap
                    }
                    UiText {
                        visible: text.length > 0; width: Math.min(parent.width, implicitWidth)
                        text: header.statusText ? "·   " + header.statusText : ""
                        role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                    }
                }
            }
        }
        Flow {
            id: actions
            readonly property real naturalWidth: visibleChildren.reduce(
                (sum, child, index) => sum + child.implicitWidth + (index ? spacing : 0), 0)
            visible: children.length > 0
            Layout.alignment: (grid.columns === 2 || header.step ? Qt.AlignRight : Qt.AlignLeft) | Qt.AlignVCenter
            Layout.preferredWidth: Math.min(header.width, naturalWidth)
            Layout.minimumWidth: 0
            spacing: 8
        }
    }
}
