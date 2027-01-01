import QtQuick

// Adjacent delegates share a single outline. Keep the 1px list spacing
// inside the surface so fractional Windows scaling cannot double the seam.
Item {
    id: row
    required property bool groupStart
    required property bool groupEnd
    property bool highlighted: false
    property bool insetSelection: false
    property bool pooled: false
    property color color: uiColors.surface
    property real inset: width >= 570 ? 20 : 12
    Behavior on color { enabled: !row.pooled; ColorAnimation { duration: motion.micro } }
    Rectangle {
        z: -2
        width: parent.width; height: parent.height + (row.groupEnd ? 0 : 1)
        topLeftRadius: row.groupStart ? uiSizes.corner : 0
        topRightRadius: topLeftRadius
        bottomLeftRadius: row.groupEnd ? uiSizes.corner : 0
        bottomRightRadius: bottomLeftRadius
        color: uiColors.stroke
        Rectangle {
            x: 1; y: row.groupStart ? 1 : 0
            width: Math.max(0, parent.width - 2)
            // Inset highlights already delimit adjacent records. Leave a
            // continuous surface behind them instead of doubling the edges.
            height: Math.max(0, parent.height - y - (row.insetSelection && !row.groupEnd ? 0 : 1))
            topLeftRadius: Math.max(0, parent.topLeftRadius - 1)
            topRightRadius: topLeftRadius
            bottomLeftRadius: Math.max(0, parent.bottomLeftRadius - 1)
            bottomRightRadius: bottomLeftRadius
            color: row.insetSelection ? uiColors.surface : row.color
        }
        Rectangle {
            visible: !row.groupEnd && !row.insetSelection
            x: 1; y: parent.height - 1; width: row.inset; height: 1; color: row.color
        }
        Rectangle {
            visible: !row.groupEnd && !row.insetSelection
            x: parent.width - row.inset - 1; y: parent.height - 1
            width: row.inset; height: 1; color: row.color
        }
    }
    Rectangle {
        visible: !row.insetSelection
        width: 3; height: Math.min(32, parent.height * .45)
        anchors.verticalCenter: parent.verticalCenter; x: 1
        radius: 2; color: uiColors.accent
        opacity: row.highlighted ? 1 : 0
        Behavior on opacity {
            enabled: !row.insetSelection
            NumberAnimation { duration: motion.micro }
        }
    }
}
