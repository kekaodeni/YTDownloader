import QtQuick

// Page gutters and surface geometry are expressed in device-independent pixels.
QtObject {
    readonly property int corner: 16
    readonly property int controlRadius: 9
    readonly property int popupRadius: 12
    readonly property int navWidth: 202
    readonly property int railWidth: 72
    readonly property int scrollGutter: 18
    function gutter(w) { return w < 620 ? 20 : w < 850 ? 28 : 38 }
    function top(w) { return w < 620 ? 16 : 22 }
}
