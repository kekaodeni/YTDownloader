import QtQuick
import QtQuick.Controls.Basic

UiText {
    id: label
    property string detail: ""
    readonly property bool hasDetail: detail.length > 0 && detail !== text
    elide: Text.ElideRight
    HoverHandler { id: hover }
    // A clipboard URL or remote title can be thousands of characters long.
    // Keep its preview bounded and plain text, just like the label itself.
    ToolTip {
        id: preview
        visible: label.visible && (label.truncated || label.hasDetail) && hover.hovered
        delay: 650; padding: 9; margins: 12
        x: 0; y: label.height + 5
        width: Math.min(implicitWidth, 440, Math.max(0, label.Window.width - 24))
        background: Rectangle {
            radius: 7; color: uiColors.elevated
            border.color: uiColors.controlStroke
        }
        contentItem: UiText {
            text: hover.hovered ? (label.hasDetail ? label.detail : label.text) : ""
            role: "Secondary"
            wrapMode: Text.Wrap; maximumLineCount: 5; elide: Text.ElideRight
        }
    }
}
