import QtQuick

UiField {
    leftPadding: 38
    elideWhenInactive: true
    UiGlyph {
        name: "folder"; size: 17
        anchors.left: parent.left; anchors.leftMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        tint: parent.activeFocus ? theme.state.accent : theme.state.secondary
    }
}
