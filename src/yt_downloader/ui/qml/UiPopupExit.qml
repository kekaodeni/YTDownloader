import QtQuick
Transition {
    id: transition
    property int duration: motion.popup
    ParallelAnimation {
        NumberAnimation { property: "opacity"; to: 0; duration: transition.duration; easing.type: motion.exitEasing }
        NumberAnimation { property: "scale"; to: transition.duration === 0 ? 1 : motion.popupScale; duration: motion.reduced ? 0 : transition.duration; easing.type: motion.exitEasing }
    }
}
