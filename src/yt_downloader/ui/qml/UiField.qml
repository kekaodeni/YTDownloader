import QtQuick
import QtQuick.Controls.Basic

TextField {
    id: control
    implicitHeight: 40
    implicitWidth: 200
    leftPadding: 12
    rightPadding: 12
    color: enabled ? theme.state.text : theme.state.disabled
    placeholderTextColor: theme.state.muted
    selectionColor: theme.state.selection
    selectedTextColor: theme.state.text
    // The Python-side font assignment preserves the complete fallback stack;
    // a declarative family binding would collapse it back to the host default.
    onTextChanged: theme.applyFont(control, "Body", text || placeholderText)
    onPlaceholderTextChanged: if (!text) theme.applyFont(control, "Body", placeholderText)
    selectByMouse: true
    hoverEnabled: true
    property bool parsing: false
    readonly property bool showFocus: enabled && activeFocus && !parsing
    readonly property int focusOutset: 2
    background: Rectangle {
        radius: 6
        color: control.enabled ? theme.state.surface : theme.state.subtle
        border.width: 1
        border.color: control.showFocus ? theme.state.accent
                    : control.enabled && control.hovered ? Qt.tint(theme.state.controlStroke, Qt.alpha(theme.state.secondary, .36))
                    : theme.state.controlStroke
        Behavior on border.color { ColorAnimation { duration: motion.reduced ? 0 : motion.micro } }

        // The outer stroke stays outside the text box and never affects layout.
        Rectangle {
            anchors.fill: parent; anchors.margins: -control.focusOutset
            radius: parent.radius + control.focusOutset
            color: "transparent"
            border.width: control.focusOutset
            border.color: theme.state.accent
            opacity: control.showFocus ? (theme.state.dark ? .18 : .14) : 0
            Behavior on opacity { NumberAnimation { duration: motion.reduced ? 0 : motion.micro } }
        }
    }
}
