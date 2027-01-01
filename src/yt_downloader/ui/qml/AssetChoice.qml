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
            color: !control.enabled ? uiColors.disabled : control.checked ? uiColors.accent : uiColors.text
            Behavior on color { ColorAnimation { duration: motion.micro } }
        }
        Rectangle {
            implicitWidth: 17; implicitHeight: 17; radius: 9
            border.color: control.checked ? uiColors.accent : uiColors.controlStroke
            color: control.checked ? uiColors.accent : uiColors.surface
            Behavior on color { ColorAnimation { duration: motion.fast } }
            UiGlyph {
                anchors.centerIn: parent; name: "check"; size: 13; tint: uiColors.accentText
                opacity: control.checked ? 1 : 0; scale: .65 + .35 * opacity
                Behavior on opacity { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
            }
        }
    }
    background: Rectangle {
        radius: 9
        color: control.checked ? uiColors.selection : control.hovered ? uiColors.subtle : uiColors.surface
        border.color: control.visualFocus ? uiColors.accent : control.checked || control.hovered ? Qt.alpha(uiColors.accent, .48) : uiColors.stroke
        border.width: control.visualFocus ? 2 : 1
        Behavior on color { ColorAnimation { duration: motion.fast } }
        Behavior on border.color { ColorAnimation { duration: motion.fast } }
    }
}
