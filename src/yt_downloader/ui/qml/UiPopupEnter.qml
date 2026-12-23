import QtQuick
Transition {
    id: transition
    property int duration: motion.popup
    ParallelAnimation {
        NumberAnimation { property: "opacity"; to: 1; duration: transition.duration; easing.type: motion.easing }
        NumberAnimation { property: "scale"; to: 1; duration: motion.reduced ? 0 : transition.duration; easing.type: motion.easing }
    }
}
