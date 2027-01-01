import QtQuick

// Opaque content, two small rims. The shadow never covers the whole card or
// creates a texture for every list row, including on the software renderer.
Rectangle {
    id: card
    property bool raised: true
    radius: uiSizes.corner
    color: uiColors.surface
    border.color: uiColors.stroke
    Rectangle {
        visible: card.raised && !uiColors.highContrast
        z: -1
        anchors.bottom: parent.bottom; anchors.bottomMargin: -2
        anchors.horizontalCenter: parent.horizontalCenter
        height: Math.min(parent.height, card.radius * 2 + 2)
        width: Math.max(0, parent.width - 2)
        radius: card.radius
        color: uiColors.dark ? "#20000000" : "#09183258"
        Rectangle {
            anchors.fill: parent; anchors.topMargin: 2; anchors.bottomMargin: -2
            radius: parent.radius
            color: uiColors.dark ? "#13000000" : "#05183258"
        }
    }
}
