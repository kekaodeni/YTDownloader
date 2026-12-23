import QtQuick

// One target in logical, origin-relative pixels. Retargeting never restarts
// an easing curve. Pixel events already include the OS acceleration/inertia.
Item {
    id: root
    objectName: "wheel-" + view.objectName
    required property var view
    property var outer: null
    property real destination: 0
    property real speed: 0
    property real elapsed: 0
    property int eventCount: 0
    readonly property real maximum: Math.max(0, view.contentHeight - view.height)
    readonly property real offset: view.contentY - view.originY
    signal started()
    function limit(y) { return Math.max(0, Math.min(maximum, y)) }
    function stop() {
        frame.running = false
        speed = 0
        elapsed = 0
    }
    function move(delta, direct) {
        if (!delta) return
        started()
        view.cancelFlick()
        const reverse = (destination - offset) * delta < 0
        if (direct || reverse) stop()
        const base = frame.running ? limit(destination) : limit(offset)
        destination = limit(base + delta)
        const remaining = delta - (destination - base)
        if (direct || motion.reduced) {
            stop()
            view.contentY = view.originY + destination
        } else if (destination !== offset) {
            elapsed = 0
            frame.running = true
        }
        if (outer && Math.abs(remaining) > 0.001) outer.move(remaining, direct)
    }
    FrameAnimation {
        id: frame
        running: false
        onTriggered: {
            const dt = Math.min(0.05, frameTime)
            if (!dt) return
            root.elapsed += dt
            const goal = root.limit(root.destination)
            const d = root.offset - goal
            const omega = 62
            const v = root.speed + omega * d
            const decay = Math.exp(-omega * dt)
            const rest = (d + v * dt) * decay
            root.speed = (root.speed - omega * v * dt) * decay
            if (root.elapsed >= 0.138 || Math.abs(rest) < .25 || rest * d <= 0) {
                root.stop()
                root.view.contentY = root.view.originY + goal
            } else root.view.contentY = root.view.originY + goal + rest
        }
    }
    // Behind child controls so embedded lists and popups get first refusal.
    // MouseArea also receives pixel-only events with zero angleDelta.
    MouseArea {
        parent: root.view.contentItem
        y: root.view.contentY
        width: root.view.width; height: root.view.height
        z: -1
        acceptedButtons: Qt.NoButton
        onWheel: function(event) {
            const pixels = event.pixelDelta.y
            const delta = pixels || event.angleDelta.y * motion.wheelStep / 120
            event.accepted = delta !== 0
            if (!delta) return
            root.eventCount++
            root.move(-delta, pixels !== 0)
        }
    }
    Connections {
        target: root.view
        function onDraggingChanged() { if (root.view.dragging) root.stop() }
        function onVisibleChanged() { if (!root.view.visible) root.stop() }
    }
    Connections { target: motion; function onReducedChanged() {
        if (frame.running && motion.reduced) {
            root.stop()
            root.view.contentY = root.view.originY + root.limit(root.destination)
        }
    } }
}
