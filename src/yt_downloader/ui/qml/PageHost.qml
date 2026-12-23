import QtQuick
Item {
    id: root
    property bool current: false
    property color backgroundColor: theme.state.canvas
    property int fadeDuration: motion.page
    visible: current || opacity > 0.001
    enabled: current
    // Fade the composed surface so controls do not show through each other.
    layer.enabled: visible && opacity < 1
    opacity: 0
    z: current ? 1 : 0
    Rectangle { anchors.fill: parent; color: root.backgroundColor; z: -1 }
    // Keep headings anchored. The incoming page covers its predecessor before
    // the latter fades away, so the canvas never flashes between two pages.
    states: State {
        name: "shown"
        when: root.current
        PropertyChanges { root.opacity: 1 }
    }
    transitions: [
        Transition {
            to: "shown"
            NumberAnimation { property: "opacity"; duration: root.fadeDuration; easing.type: motion.easing }
        },
        Transition {
            from: "shown"
            NumberAnimation { property: "opacity"; duration: root.fadeDuration; easing.type: motion.exitEasing }
        }
    ]
}
