import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: root
    required property var item
    objectName: "task-" + item.id
    implicitHeight: content.implicitHeight + 28
    height: implicitHeight
    readonly property bool choosing: download.state.taskSelecting && !item.cancel
    readonly property bool chosen: choosing && download.state.selectedTaskIds.includes(item.id)
    color: chosen ? Qt.tint(theme.state.surface, Qt.alpha(theme.state.accent, .045)) : theme.state.surface; radius: 10
    Behavior on color { ColorAnimation { duration: motion.fast } }
    HoverHandler { id: hover }
    border.color: chosen ? Qt.alpha(theme.state.accent, .42) : hover.hovered ? Qt.alpha(theme.state.accent, .33) : theme.state.stroke
    Behavior on border.color { ColorAnimation { duration: motion.fast } }
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: function(point, button) {
            actions.popup(root, point.position.x, point.position.y)
        }
    }
    component Command: UiMenuItem {
        required property string command
        required property string labelKey
        required property string glyph
        objectName: "taskMenu-" + command + "-" + root.item.id
        text: i18n.messages[labelKey]
        icon.source: assetsBase + "icons/" + glyph + "_regular.svg"
        implicitHeight: visible ? 36 : 0
        onTriggered: download.taskAction(root.item.id, command)
    }
    UiMenu {
        id: actions
        lightweight: true
        // Never move a different command under the pointer as a transfer finishes.
        readonly property string taskStatus: root.item.status
        onTaskStatusChanged: if (visible) close()
        spacing: 0
        implicitWidth: {
            let w = 184
            for (let i = 0; i < count; i++) {
                const entry = itemAt(i)
                if (entry) w = Math.max(w, entry.implicitWidth + 16)
            }
            return Math.min(w, root.width - 24)
        }
        onClosed: if (options.visible) options.forceActiveFocus()
        Command {
            command: "pause"; labelKey: "task.action.pause"; glyph: "pause"
            visible: root.item.pauseEnabled
        }
        Command {
            command: "resume"; labelKey: "task.action.resume"; glyph: "resume"
            visible: root.item.resumeEnabled
        }
        Command {
            command: "cancel"; labelKey: "update.cancel_download"; glyph: "dismiss"
            visible: root.item.cancel && root.item.cancelEnabled
        }
        Command {
            command: "retry"; labelKey: "action.retry"; glyph: "retry"
            visible: root.item.retry && !root.choosing
        }
        Command {
            command: "open"; labelKey: "action.open_file"; glyph: "open"
            visible: root.item.open
        }
        Command {
            command: "folder"; labelKey: "action.open_folder"; glyph: "folder"
            visible: root.item.folder
        }
        Command {
            command: "redownload"; labelKey: "action.redownload"; glyph: "retry"
            visible: !root.item.cancel && !root.item.retry && !root.choosing
            enabled: !download.state.busy
        }
        Command { command: "copy"; labelKey: "action.copy_link"; glyph: "copy" }
        MenuSeparator {
            padding: 5
            contentItem: Rectangle { implicitHeight: 1; color: theme.state.stroke }
        }
        Command {
            objectName: "taskRemove-" + root.item.id
            command: "remove"; glyph: "delete"; destructive: true
            labelKey: root.item.cancel ? "app.delete_task_accept" : "task.remove_card"
            enabled: !root.item.cancel || root.item.cancelEnabled
        }
    }
    component TaskAction: UiButton {
        id: action
        implicitHeight: Math.max(34, implicitContentHeight + 10)
        implicitWidth: Math.max(68, implicitContentWidth + leftPadding + rightPadding)
        Layout.preferredWidth: buttons.cellWidth
        Layout.minimumWidth: buttons.cellWidth
        Layout.fillHeight: true
        contentItem: UiText {
            text: action.text; role: "Button"; color: action.palette.buttonText
            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
        }
    }
    component Metric: UiText {
        role: "Numeric"
        font.features: ({"tnum": 1})
        color: theme.state.secondary
    }
    RowLayout {
        id: content
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 14
        spacing: 16
        Thumbnail { surround: root.color; Layout.preferredWidth: root.width > 760 ? 144 : 112; Layout.preferredHeight: Layout.preferredWidth * 9 / 16; Layout.alignment: Qt.AlignVCenter; source: root.item.thumbnail; placeholder: i18n.messages["thumbnail.video"]; visible: root.width >= 570 }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 6
            RowLayout {
                Layout.fillWidth: true
                UiText { Layout.fillWidth: true; Layout.minimumWidth: 0; text: root.item.title; role: "CardTitle"; elide: Text.ElideRight }
                Item {
                    implicitWidth: 36; implicitHeight: 32
                    CheckBox {
                        id: pick
                        objectName: "taskSelect-" + root.item.id
                        enabled: root.choosing; checked: root.chosen
                        opacity: enabled ? 1 : 0; visible: enabled || opacity > 0
                        Behavior on opacity { NumberAnimation { duration: motion.fast } }
                        anchors.fill: parent; padding: 0; leftPadding: 8
                        indicator: UiCheckIndicator { control: pick }
                        contentItem: Item {}
                        Accessible.name: i18n.messages["action.select_item"].replace("{title}", root.item.title)
                        onClicked: download.toggleTask(root.item.id)
                    }
                    UiButton {
                        id: options; anchors.fill: parent; enabled: !root.choosing
                        opacity: enabled ? 1 : 0; visible: enabled || opacity > 0
                        Behavior on opacity { NumberAnimation { duration: motion.fast } }
                        objectName: "taskOptions-" + root.item.id
                        implicitWidth: 36; implicitHeight: 32; appearance: "quiet"
                        leftPadding: 6; rightPadding: 6
                        icon.source: assetsBase + "icons/more_regular.svg"; hint: i18n.messages["common.more"]
                        ToolTip.visible: hovered && !actions.visible
                        Accessible.name: hint
                        onClicked: actions.openAtButton(options, true, 0)
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                UiText {
                    Layout.maximumWidth: Math.max(126, root.width * .38)
                    text: root.item.clipRange ? root.item.quality + " · " + i18n.messages["task.clip_range"].replace("{range}", root.item.clipRange) : root.item.quality
                    role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap
                    visible: text.length > 0
                }
                Rectangle { width: 3; height: 3; radius: 2; color: theme.state.muted; visible: root.item.quality.length > 0 }
                UiText {
                    objectName: "taskStatus-" + root.item.id
                    Layout.fillWidth: true
                    text: root.item.warningMessages && root.item.warningMessages.length
                          ? (i18n.messages[root.item.statusKey] || root.item.statusText) + " · " + root.item.warningMessages.map(function(message) { return i18n.sourceText(message) }).join(" · ")
                          : (i18n.messages[root.item.statusKey] || root.item.statusText)
                    role: "Secondary"; color: root.item.open && !root.item.warningMessages.length ? theme.state.success : theme.state.secondary; wrapMode: Text.Wrap
                }
                UiText { text: root.item.percentText; role: "Numeric" }
            }
            UiProgress { Layout.fillWidth: true; objectName: "taskProgress-" + root.item.id; value: root.item.progressValue / 100; indeterminate: root.item.indeterminate; immediate: root.item.stopping || root.item.open }
            Item {
                id: bottom
                Layout.fillWidth: true
                readonly property bool stacked: buttons.implicitWidth > 0 && width < metrics.lineWidth + buttons.implicitWidth + 20
                implicitHeight: stacked ? metrics.height + 10 + buttons.height : Math.max(metrics.height, buttons.height)
                Flow {
                    id: metrics
                    readonly property real lineWidth: bytes.implicitWidth + (root.item.live
                        ? speed.implicitWidth + eta.implicitWidth + 2 * spacing : 0)
                    width: parent.width
                    y: bottom.stacked ? 0 : Math.round((bottom.height - height) / 2)
                    spacing: 20
                    Metric {
                        id: speed
                        objectName: "taskSpeed-" + root.item.id
                        visible: root.item.live
                        text: root.item.calculating ? i18n.messages["common.calculating"] : root.item.speed
                        color: theme.state.accent
                    }
                    Metric {
                        id: bytes
                        objectName: "taskBytes-" + root.item.id
                        text: root.item.sizeTemplate ? i18n.messages[root.item.sizeTemplate].replace("{downloaded}", root.item.sizeDownloaded || "—").replace("{total}", root.item.sizeEstimated ? i18n.messages["task.estimate"].replace("{size}", root.item.sizeTotal || "—") : (root.item.sizeTotal || "—")) : root.item.size
                    }
                    Metric {
                        id: eta
                        objectName: "taskEta-" + root.item.id
                        visible: root.item.live
                        text: root.item.etaTemplate ? i18n.messages[root.item.etaTemplate].replace("{time}", root.item.etaTime || "—") : root.item.eta
                    }
                }
                // Move the entire pair below the metrics when space is tight.
                RowLayout {
                    id: buttons
                    enabled: !root.choosing
                    opacity: root.choosing ? 0 : 1
                    Behavior on opacity { NumberAnimation { duration: motion.fast } }
                    anchors.right: parent.right
                    y: bottom.stacked ? metrics.height + 10 : Math.round((bottom.height - height) / 2)
                    readonly property real cellWidth: Math.max(0, Math.min(
                        Math.floor((bottom.width - spacing) / 2),
                        visibleChildren.reduce((maxWidth, action) => Math.max(maxWidth, Math.ceil(action.implicitWidth)), 68)))
                    spacing: 8
                    TaskAction {
                        objectName: "taskPause-" + root.item.id
                        text: root.item.resumeEnabled ? i18n.messages["task.action.resume"] : i18n.messages["task.action.pause"]
                        visible: root.item.pauseVisible
                        enabled: root.item.pauseEnabled || root.item.resumeEnabled
                        onClicked: download.taskAction(root.item.id, root.item.resumeEnabled ? "resume" : "pause")
                    }
                    TaskAction {
                        objectName: "taskCancel-" + root.item.id
                        text: root.item.status === "CANCELLING" ? i18n.messages["task.status.cancelling"] : i18n.messages["task.action.cancel"]
                        visible: root.item.cancel; enabled: root.item.cancelEnabled
                        onClicked: download.taskAction(root.item.id, "cancel")
                    }
                    TaskAction {
                        objectName: "taskRetry-" + root.item.id
                        text: i18n.messages["action.retry"]; visible: root.item.retry
                        onClicked: download.taskAction(root.item.id, "retry")
                    }
                    TaskAction {
                        objectName: "taskOpen-" + root.item.id
                        text: i18n.messages["action.open_file"]; visible: root.item.open
                        onClicked: download.taskAction(root.item.id, "open")
                    }
                    TaskAction {
                        objectName: "taskFolder-" + root.item.id
                        text: i18n.messages["action.open_folder"]; visible: root.item.folder
                        onClicked: download.taskAction(root.item.id, "folder")
                    }
                }
            }
        }
    }
    MouseArea {
        anchors.fill: parent
        visible: root.choosing
        cursorShape: Qt.PointingHandCursor
        onClicked: download.toggleTask(root.item.id)
    }
}
