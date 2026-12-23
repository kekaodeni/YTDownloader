import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

CheckBox {
    id: control
    required property string glyph
    hoverEnabled: true
    padding: 12
    implicitHeight: Math.max(44, contentItem.implicitHeight + 16)
    implicitWidth: Math.max(154, contentItem.implicitWidth + 24)
    nextCheckState: function() { return checkState }
    scale: down ? motion.pressedScale : 1
    Behavior on scale { NumberAnimation { duration: motion.micro; easing.type: motion.easing } }
    indicator: null
    contentItem: RowLayout {
        spacing: 10
        UiGlyph { name: control.glyph; size: 20; tint: caption.color }
        UiText {
            id: caption
            Layout.fillWidth: true; Layout.minimumWidth: 0
            text: control.text; role: "Button"; wrapMode: Text.Wrap
            color: !control.enabled ? theme.state.disabled : control.checked ? theme.state.accent : theme.state.text
            Behavior on color { ColorAnimation { duration: motion.micro } }
        }
        Rectangle {
            implicitWidth: 17; implicitHeight: 17; radius: 9
            border.color: control.checked ? theme.state.accent : theme.state.controlStroke
            color: control.checked ? theme.state.accent : theme.state.surface
            Behavior on color { ColorAnimation { duration: motion.fast } }
            UiGlyph {
                anchors.centerIn: parent; name: "check"; size: 13; tint: theme.state.onAccent
                opacity: control.checked ? 1 : 0; scale: .65 + .35 * opacity
                Behavior on opacity { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
            }
        }
    }
    background: Rectangle {
        radius: 9
        color: control.checked ? theme.state.selection : control.hovered ? theme.state.subtle : theme.state.surface
        border.color: control.visualFocus ? theme.state.accent : control.checked || control.hovered ? Qt.alpha(theme.state.accent, .48) : theme.state.stroke
        border.width: control.visualFocus ? 2 : 1
        Behavior on color { ColorAnimation { duration: motion.fast } }
        Behavior on border.color { ColorAnimation { duration: motion.fast } }
    }
}
