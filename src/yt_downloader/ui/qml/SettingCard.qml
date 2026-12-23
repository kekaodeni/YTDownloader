import QtQuick
import QtQuick.Layouts

Rectangle {
    id: card
    default property alias contents: content.data
    property string title: ""
    property int verticalPadding: 16
    property alias spacing: content.spacing
    color: theme.state.surface
    radius: 9
    border.color: theme.state.stroke
    property bool expanded: true
    property real reveal: expanded ? 1 : 0
    visible: expanded || reveal > 0
    enabled: expanded
    clip: reveal < 1
    opacity: reveal
    implicitHeight: (content.implicitHeight + 2 * verticalPadding) * reveal
    Behavior on reveal { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.leftMargin: 16; anchors.rightMargin: 16
        anchors.topMargin: card.verticalPadding
        spacing: 8
        UiText { Layout.fillWidth: true; visible: card.title.length > 0; text: card.title; role: "SectionTitle"; wrapMode: Text.Wrap }
    }
}
