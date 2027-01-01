import QtQuick

// The old surface exists on the GPU for one crossfade only. No image is
// read back to Python or written to disk, and the live page stays interactive.
Loader {
    id: transition
    objectName: "themeTransition"
    required property Item scene
    property string pendingMode: ""
    active: false
    enabled: false
    focus: false
    Accessible.ignored: true
    function apply(mode) {
        if (settings.fields.theme !== mode) settings.setSetting("theme", mode)
    }
    function change(mode) {
        if (active || motion.reduced || uiColors.highContrast ||
                scene.GraphicsInfo.api === GraphicsInfo.Software || !scene.visible ||
                !Window.window || !Window.window.visible) {
            pendingMode = ""
            guard.stop()
            active = false
            apply(mode)
            return
        }
        pendingMode = mode
        guard.restart()
        active = true
    }
    function commit() {
        if (!pendingMode) return
        const mode = pendingMode
        pendingMode = ""
        guard.stop()
        apply(mode)
    }
    // The window could be occluded before the requested frame is rendered.
    Timer {
        id: guard
        interval: 100
        onTriggered: { transition.commit(); transition.active = false }
    }
    sourceComponent: ShaderEffectSource {
        id: oldFrame
        sourceItem: transition.scene
        live: false
        Component.onCompleted: scheduleUpdate()
        onScheduledUpdateCompleted: {
            if (transition.pendingMode) {
                transition.commit()
                fade.restart()
            }
        }
        OpacityAnimator {
            id: fade; target: oldFrame
            from: 1; to: 0; duration: motion.standard
            easing.type: motion.easing
            onFinished: transition.active = false
        }
    }
}
