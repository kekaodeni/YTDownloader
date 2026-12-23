import QtQuick
import QtQuick.Controls.Basic

TextField {
    id: control
    implicitHeight: 40
    implicitWidth: 200
    leftPadding: 12
    rightPadding: 12
    // Keep both ends of a long path or media address identifiable at rest.
    // The editable value, selection, clipboard and accessible text stay intact.
    property bool elideWhenInactive: false
    property string abbreviatedText: text
    readonly property bool abbreviated: elideWhenInactive && !activeFocus && text.length > 0
                                        && contentWidth > width - leftPadding - rightPadding
    readonly property color foreground: enabled ? theme.state.text : theme.state.disabled
    color: abbreviated ? "transparent" : foreground
    Text {
        anchors.left: parent.left; anchors.leftMargin: control.leftPadding
        anchors.verticalCenter: parent.verticalCenter
        width: Math.max(0, control.width - control.leftPadding - control.rightPadding)
        text: control.abbreviated ? control.abbreviatedText : ""
        visible: control.abbreviated
        color: control.foreground; font: control.font
        elide: Text.ElideMiddle; textFormat: Text.PlainText
        Accessible.ignored: true
    }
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
    background: UiInputFrame {
        focused: control.showFocus
        interactive: control.enabled
        hovered: control.hovered
        outset: control.focusOutset
    }
}
