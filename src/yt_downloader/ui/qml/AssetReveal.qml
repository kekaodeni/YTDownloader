import QtQuick
import QtQuick.Layouts

Item {
    id: root
    required property bool expanded
    default property alias panel: body.data
    Layout.fillWidth: true
    property real progress: expanded ? 1 : 0
    Behavior on progress { NumberAnimation { duration: motion.geometry; easing.type: Easing.InOutSine } }
    enabled: expanded
    visible: expanded || progress > 0
    implicitHeight: (body.childrenRect.height + 24) * progress
    clip: progress < 1
    Rectangle { y: 12; width: parent.width; height: 1; color: theme.state.stroke; opacity: root.progress }
    Item {
        id: body
        y: 24; width: parent.width; height: childrenRect.height
        opacity: root.progress
        layer.enabled: root.progress > 0 && root.progress < 1
    }
}
