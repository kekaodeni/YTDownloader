import QtQuick
Item {
    id: root
    property bool current: false
    visible: current || opacity > 0.001
    enabled: current
    // Fade the composed surface so controls do not show through each other.
    layer.enabled: visible && opacity < 1
    opacity: current ? 1 : 0
    z: current ? 1 : 0
    Rectangle { anchors.fill: parent; color: theme.state.canvas; z: -1 }
    transform: Translate {
        y: root.current ? 0 : motion.pageOffset
        Behavior on y { NumberAnimation { duration: motion.reduced ? 0 : motion.page; easing.type: motion.easing } }
    }
    Behavior on opacity { NumberAnimation { duration: motion.page; easing.type: motion.easing } }
}
