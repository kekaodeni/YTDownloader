import QtQuick

PageHost {
    id: root
    property int index: 0
    property int selectedIndex: 0
    fadeDuration: motion.standard
    property real visualOffset: current ? 0 : (index < selectedIndex ? -motion.categoryOffset : motion.categoryOffset)
    Behavior on visualOffset { NumberAnimation { duration: motion.movement; easing.type: motion.easing } }
    transform: Translate { x: root.visualOffset }
}
