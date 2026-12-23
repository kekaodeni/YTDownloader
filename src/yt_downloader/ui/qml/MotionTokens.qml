import QtQuick

QtObject {
    objectName: "motionTokens"
    readonly property bool reduced: shell.state.reduceMotion
    readonly property int micro: reduced ? 70 : 100
    readonly property int press: reduced ? 0 : 70
    readonly property int release: reduced ? 0 : 140
    readonly property int fast: reduced ? 80 : 160
    readonly property int standard: reduced ? 80 : 200
    readonly property int page: reduced ? 80 : 240
    readonly property int geometry: reduced ? 0 : 220
    readonly property int movement: reduced ? 0 : standard
    readonly property int popup: reduced ? 80 : 150
    readonly property int sheet: reduced ? 80 : 260
    readonly property int dismiss: reduced ? 70 : 180
    readonly property int imageFade: reduced ? 70 : 180
    readonly property int wheelStep: 88
    readonly property int dialog: reduced ? 80 : 220
    readonly property int edgeIn: reduced ? 0 : 50
    readonly property int edgeOut: reduced ? 0 : 100
    readonly property int scanDuration: 1800
    readonly property int scanDelay: 120
    readonly property int easing: Easing.OutCubic
    readonly property int exitEasing: Easing.InQuad
    readonly property real pageOffset: reduced ? 0 : 8
    readonly property real categoryOffset: reduced ? 0 : 6
    readonly property real popupScale: reduced ? 1 : 0.985
    readonly property real pressedScale: reduced ? 1 : 0.985
}
