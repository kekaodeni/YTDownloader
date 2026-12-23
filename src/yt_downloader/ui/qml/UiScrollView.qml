import QtQuick
import QtQuick.Controls.Basic

// Fixed content reserve; hover/drag only changes the inner thumb.
ScrollView {
    id: host
    rightPadding: 20
    property WheelSmoother wheel: WheelSmoother { view: host.contentItem }
    ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) host.wheel.stop() }
}
