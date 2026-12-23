import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: controls
    required property var s
    required property var session
    required property real availableHeight
    spacing: 12
    Rectangle {
        id: providerNotice
        objectName: "coverProviderNotice"
        Layout.fillWidth: true; visible: !!controls.s.icaros
        implicitHeight: noticeText.implicitHeight + 22
        readonly property color ink: theme.state.dark ? "#FFC676" : "#96550B"
        color: Qt.alpha(ink, .09); radius: 9
        UiGlyph { x: 12; y: 12; name: "info"; size: 18; tint: providerNotice.ink }
        ColumnLayout {
            id: noticeText
            x: 40; y: 11; width: parent.width - 52; spacing: 4
            UiText {
                objectName: "coverProviderTitle"
                Layout.fillWidth: true; text: i18n.messages["cover.blocked_title"]
                wrapMode: Text.Wrap; font.weight: Font.DemiBold; color: providerNotice.ink
            }
            UiText {
                objectName: "coverProviderDetail"
                Layout.fillWidth: true; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap
                text: i18n.messages[controls.s.icaros === "blocked" ? "cover.blocked_detail" : "cover.system_detail"]
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true; spacing: 12
        readonly property bool compare: !!controls.s.explorerPreview
        // Fit the preview around the actual translated notice and controls.
        readonly property real available: controls.availableHeight
            - (providerNotice.visible ? providerNotice.implicitHeight + 12 : 0)
            - (controls.s.completed ? (compare ? compareLabels.implicitHeight + 12 : 0) : timeControls.implicitHeight + 12)
        Layout.preferredHeight: Math.max(112, Math.min(controls.s.completed ? 270 : 350, available,
            width / (compare ? 2 : 1) / (controls.s.previewRatio || (16 / 9))))
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1
            Thumbnail {
                objectName: "coverPreview"; anchors.centerIn: parent
                width: Math.min(parent.width, parent.height * (controls.s.previewRatio || (16 / 9)))
                height: width / (controls.s.previewRatio || (16 / 9))
                imageFillMode: Image.PreserveAspectFit; surround: theme.state.elevated
                source: controls.s.preview || ""
                placeholder: controls.s.previewText || ""
            }
        }
        Item {
            visible: parent.compare
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 1
            Thumbnail {
                objectName: "coverExplorerPreview"; anchors.centerIn: parent
                width: Math.min(parent.width, parent.height * sourceAspectRatio)
                height: width / sourceAspectRatio
                decodeExtent: parent.width
                imageFillMode: Image.PreserveAspectFit; surround: theme.state.elevated
                source: controls.s.explorerPreview || ""
            }
        }
    }
    RowLayout {
        id: compareLabels
        Layout.fillWidth: true; visible: !!controls.s.explorerPreview; spacing: 12
        Repeater {
            model: ["cover.embedded_label", "cover.shell_label"]
            UiText {
                required property string modelData
                Layout.fillWidth: true; Layout.preferredWidth: 1
                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                text: i18n.messages[modelData]; role: "Caption"; color: theme.state.secondary
            }
        }
    }
    ColumnLayout {
        id: timeControls
        Layout.fillWidth: true; visible: !controls.s.completed; spacing: 4
        Slider {
            id: seek
            objectName: "coverSeek"
            Layout.fillWidth: true; implicitHeight: 28
            from: 0; to: controls.s.duration || 0; value: controls.s.timestamp || 0
            stepSize: 0.1; enabled: controls.s.controlsEnabled || false
            Accessible.name: i18n.messages["cover.time"]
            onMoved: controls.session.setTimestamp(value)
            background: Rectangle {
                x: seek.leftPadding; y: (seek.height - height) / 2
                width: seek.availableWidth; height: 4; radius: 2; color: theme.state.stroke
                Rectangle { width: seek.visualPosition * parent.width; height: parent.height; radius: 2; color: theme.state.accent }
            }
            handle: Rectangle {
                x: seek.leftPadding + seek.visualPosition * (seek.availableWidth - width)
                y: (seek.height - height) / 2; width: 20; height: 20; radius: 10
                color: theme.state.elevated
                border.color: seek.visualFocus ? theme.state.accent : theme.state.controlStroke
                Rectangle {
                    anchors.centerIn: parent; width: seek.pressed ? 8 : seek.hovered ? 14 : 11
                    height: width; radius: width / 2; color: theme.state.accent
                    Behavior on width { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 10
            UiText { Layout.fillWidth: true; text: controls.s.durationText || ""; role: "Caption"; color: theme.state.muted; wrapMode: Text.Wrap }
            UiText { text: i18n.messages["cover.time_seconds"]; role: "Caption" }
            UiField {
                objectName: "coverTimestamp"; Layout.preferredWidth: 108
                text: (controls.s.timestamp || 0).toFixed(1); enabled: controls.s.controlsEnabled || false
                Accessible.name: i18n.messages["cover.time_seconds"]
                validator: DoubleValidator { bottom: 0; top: controls.s.duration || 0; decimals: 1; locale: "C" }
                onEditingFinished: if (acceptableInput) controls.session.setTimestamp(Number(text))
            }
        }
    }
}
