import QtQuick

// One solid surface and a small lower rim. No per-card layer or blur pass.
Rectangle {
    id: card
    radius: 12
    color: theme.state.surface
    border.color: theme.state.stroke
    Rectangle {
        z: -1
        anchors.bottom: parent.bottom; anchors.bottomMargin: -2
        anchors.horizontalCenter: parent.horizontalCenter
        height: Math.min(parent.height, card.radius * 2 + 2)
        width: Math.max(0, parent.width - 2)
        radius: card.radius
        color: theme.state.dark ? "#25000000" : "#08183258"
    }
}
