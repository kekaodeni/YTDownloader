import QtQuick
Item {
    id: root
    // Keep the last viewport for hidden pages. Rejoin the parent on entry,
    // including an interrupted fade, before the next scene graph sync.
    readonly property bool followViewport: visible || !ready
    Binding on width {
        when: root.followViewport
        value: root.parent ? root.parent.width : 0
        restoreMode: Binding.RestoreNone
    }
    Binding on height {
        when: root.followViewport
        value: root.parent ? root.parent.height : 0
        restoreMode: Binding.RestoreNone
    }
    property bool current: false
    property color backgroundColor: uiColors.canvas
    property int fadeDuration: motion.page
    visible: current || fadeOut.running
    enabled: current
    layer.enabled: visible && (fadeIn.running || fadeOut.running)
    opacity: 0
    z: current ? 1 : 0
    Rectangle { anchors.fill: parent; color: root.backgroundColor; z: -1 }
    // Animator updates its target only on completion. Stop both directions
    // explicitly, so an interrupted exit cannot hide a reactivated page.
    property bool ready: false
    Component.onCompleted: { opacity = current ? 1 : 0; ready = true }
    onCurrentChanged: {
        if (!ready) return
        fadeIn.stop()
        fadeOut.stop()
        if (fadeDuration <= 0 || !Window.window || !Window.window.visible) { opacity = current ? 1 : 0; return }
        opacity = current ? 0 : 1
        if (current) fadeIn.restart()
        else fadeOut.restart()
    }
    OpacityAnimator { id: fadeIn; target: root; from: 0; to: 1; duration:root.fadeDuration; easing.type:motion.easing }
    OpacityAnimator { id: fadeOut; target: root; from: 1; to: 0; duration:root.fadeDuration; easing.type:motion.exitEasing }
}
