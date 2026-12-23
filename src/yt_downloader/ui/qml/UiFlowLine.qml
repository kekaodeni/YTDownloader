import QtQuick
import QtQuick.Window

// Both crests share one clock. Reset the phase while the crest is fully clipped.
Item {
    id: line
    property bool busy: false
    property bool delayed: false
    property real phase: 0
    property bool shown: false
    readonly property bool exposed: visible && Window.window !== null &&
        Window.visibility !== Window.Hidden && Window.visibility !== Window.Minimized
    implicitHeight: 3
    clip: true
    opacity: shown ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
    function sync() {
        delay.stop()
        if (!busy || !exposed) shown = false
        else if (delayed) delay.start()
        else shown = true
    }
    onBusyChanged: sync()
    onExposedChanged: sync()
    Component.onCompleted: sync()
    Timer { id: delay; interval: motion.scanDelay; onTriggered: line.shown = line.busy && line.exposed }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: theme.state.accent
        opacity: motion.reduced ? .68 : .12
    }
    NumberAnimation on phase {
        running: line.exposed && line.shown && !motion.reduced
        from: 0; to: 1; duration: motion.scanDuration
        loops: Animation.Infinite
    }
    Repeater {
        model: motion.reduced ? 0 : 2
        Rectangle {
            required property int index
            readonly property real t: (line.phase + index * .5) % 1
            readonly property real swell: Math.sin(Math.PI * t)
            readonly property real travel: t - .055 * Math.sin(t * Math.PI * 2)
            height: line.height
            width: line.width * (.14 + .43 * swell)
            x: line.width * (-.14 + travel * 1.28) - width * .5
            opacity: Math.min(1, swell * 1.4)
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(theme.state.accent, 0) }
                GradientStop { position: .36; color: Qt.alpha(theme.state.accentHover, .62) }
                GradientStop { position: .64; color: theme.state.accent }
                GradientStop { position: .82; color: theme.state.dark ? "#96DBFF" : "#3BB9FA" }
                GradientStop { position: 1; color: Qt.alpha(theme.state.accent, 0) }
            }
        }
    }
}
