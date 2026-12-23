import QtQuick
import QtQuick.Controls.Basic

FocusScope {
    id: bar
    required property var model
    required property string itemPrefix
    required property int currentIndex
    signal activated(int index)
    readonly property int count: items.count
    readonly property var selectedItem: row.children[currentIndex] || null
    readonly property real naturalWidth: {
        let total = 0
        const children = row.children
        for (let i = 0; i < count; ++i) {
            const tab = children[i]
            if (tab && tab.fullWidth) total += tab.fullWidth + (i ? row.spacing : 0)
        }
        return total
    }
    // Spend some horizontal padding before hiding every label. Use the same
    // metrics in both states so selecting a tab cannot move its neighbours.
    readonly property int trim: count ? Math.max(0, Math.ceil((naturalWidth - width) / count)) : 0
    readonly property bool compact: trim > 14
    implicitHeight: 42
    activeFocusOnTab: true
    function move(delta) { activated((currentIndex + count + delta) % count) }
    Keys.onLeftPressed: move(-1)
    Keys.onRightPressed: move(1)
    Keys.onUpPressed: move(-1)
    Keys.onDownPressed: move(1)
    Rectangle {
        anchors.bottom: parent.bottom; width: parent.width; height: 1
        color: theme.state.stroke
    }
    Row {
        id: row
        spacing: 4
        Repeater {
            id: items
            model: bar.model
            UiNavItem {
                id: tab
                required property int index
                required property var modelData
                objectName: bar.itemPrefix + index
                text: i18n.messages[modelData.key]
                iconName: modelData.icon
                compact: bar.compact
                TextMetrics { id: metrics; font: tab.font; text: tab.text }
                TextMetrics {
                    id: selectedMetrics
                    font.family: tab.font.family; font.pointSize: tab.font.pointSize
                    font.weight: Font.DemiBold
                    text: tab.text
                }
                readonly property int fullWidth: Math.ceil(Math.max(metrics.advanceWidth, selectedMetrics.advanceWidth)) + 60
                implicitWidth: fullWidth
                width: compact ? Math.min(60, Math.floor((bar.width + row.spacing) / bar.count) - row.spacing) : fullWidth - bar.trim
                height: 38
                leftPadding: compact ? (width - 20) / 2 : Math.max(6, 12 - Math.ceil(bar.trim / 2))
                rightPadding: leftPadding
                selected: index === bar.currentIndex
                onClicked: { bar.forceActiveFocus(Qt.MouseFocusReason); bar.activated(index) }
            }
        }
    }
    Rectangle {
        objectName: bar.objectName + "-selection"
        y: bar.height - height; height: 3; radius: 1.5; border.width: 0
        x: bar.selectedItem ? bar.selectedItem.x + 10 : 0
        width: bar.selectedItem ? bar.selectedItem.width - 20 : 0
        color: theme.state.accent
        Behavior on x { NumberAnimation { duration: motion.movement; easing.type: motion.easing } }
        Behavior on width { NumberAnimation { duration: motion.movement; easing.type: motion.easing } }
    }
}
