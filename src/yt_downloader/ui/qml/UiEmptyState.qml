import QtQuick

// A quiet, static illustration. Only the transition into the empty state moves.
Column {
    id: stateView
    required property string glyph
    required property string title
    required property string detail
    required property bool shown
    readonly property bool fits: parent.height > implicitHeight + 72
    anchors.centerIn: parent
    anchors.horizontalCenterOffset: -10
    width: Math.min(400, parent.width - 48)
    spacing: 8
    opacity: shown && fits ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
    Item {
        height: 106; width: 142
        anchors.horizontalCenter: parent.horizontalCenter
        Accessible.ignored: true
        Rectangle {
            x: 19; y: 9; width: 94; height: 65; radius: 12; rotation: -9
            color: Qt.tint(theme.state.canvas, Qt.alpha(theme.state.accent, .12))
            border.color: Qt.alpha(theme.state.accent, .12)
        }
        Rectangle {
            x: 24; y: 16; width: 96; height: 66; radius: 12
            color: theme.state.surface; border.color: Qt.alpha(theme.state.accent, .24)
            Row {
                x: 12; y: 10; spacing: 4
                Repeater {
                    model: 3
                    Rectangle {
                        required property int index
                        width: 4; height: 4; radius: 2
                        color: Qt.alpha(theme.state.accent, .55 - index * .12)
                    }
                }
            }
            Rectangle { x: 1; y: 22; height: 1; width: parent.width - 2; color: theme.state.stroke }
            Rectangle { x: 13; y: 35; height: 4; width: 44; radius: 2; color: Qt.alpha(theme.state.accent, .26) }
            Rectangle { x: 13; y: 47; height: 4; width: 30; radius: 2; color: theme.state.stroke }
        }
        Rectangle {
            x: 84; y: 48; width: 46; height: 46; radius: 15
            color: theme.state.canvas
            Rectangle {
                anchors.fill: parent; anchors.margins: 3; radius: 12
                gradient: Gradient {
                    GradientStop { position: 0; color: theme.state.accent }
                    GradientStop { position: 1; color: theme.state.accentHover }
                }
                UiGlyph { anchors.centerIn: parent; name: stateView.glyph; size: 23; tint: theme.state.onAccent }
            }
        }
    }
    UiText {
        width: parent.width; text: stateView.title; role: "SectionTitle"
        horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
    }
    UiText {
        width: parent.width; text: stateView.detail; role: "Secondary"
        color: theme.state.secondary; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
    }
}
