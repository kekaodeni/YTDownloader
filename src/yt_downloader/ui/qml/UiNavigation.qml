import QtQuick

FocusScope {
    id: root
    property var model: []
    property int currentIndex: 0
    property bool compact: false
    property bool secondary: false
    property string itemPrefix: "nav-"
    readonly property int count: items.count
    readonly property var selectedItem: currentIndex >= 0 && items.count > currentIndex ? items.itemAt(currentIndex) : null
    signal activated(int index)
    activeFocusOnTab: true
    implicitHeight: column.implicitHeight
    Keys.onUpPressed: activated((currentIndex + count - 1) % count)
    Keys.onDownPressed: activated((currentIndex + 1) % count)
    UiNavMarker {
        id: marker
        objectName: root.objectName + "-selection"
        width: root.width
        secondary: root.secondary
        selected: !!root.selectedItem
        // Preserve the last position when focus moves to the docked Settings
        // entry. On return fade in at the destination, without crossing rows.
        property Item entry
        Binding {
            target: marker; property: "entry"
            when: !!root.selectedItem
            value: root.selectedItem
            restoreMode: Binding.RestoreNone
        }
        height: entry ? entry.height : 44
        y: entry ? entry.y : 0
        Behavior on y {
            enabled: !motion.reduced && marker.selected && marker.opacity > .95
            NumberAnimation { duration: motion.movement; easing.type: motion.easing }
        }
    }
    Column {
        id: column
        width: parent.width; spacing: root.secondary ? 4 : 5
        Repeater {
            id: items
            model: root.model
            UiNavItem {
                required property var modelData
                required property int index
                objectName: root.itemPrefix + index
                width: column.width
                compact: root.compact; secondary: root.secondary
                text: i18n.messages[modelData.key]
                selected: root.currentIndex === index
                iconName: modelData.icon; filledIcon: modelData.filled || false
                onClicked: { root.forceActiveFocus(Qt.MouseFocusReason); root.activated(index) }
            }
        }
    }
}
