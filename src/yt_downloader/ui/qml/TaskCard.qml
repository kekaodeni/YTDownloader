import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

UiListRow {
    id: root
    required property var item
    objectName: "task-" + item.id
    readonly property bool roomy: width >= 570
    readonly property bool warning: item.warningMessages.length > 0
    readonly property bool transferring: item.live || (item.cancel && !item.stopping && item.status !== "PENDING")
    implicitHeight: Math.max(roomy ? 95 : 82, content.implicitHeight + 26)
    height: implicitHeight
    readonly property bool choosing: download.fields.taskSelecting && !item.cancel
    readonly property bool chosen: choosing && download.fields.selectedTaskIds.includes(item.id)
    readonly property color statusColor: warning ? uiColors.warning : item.retry ? uiColors.danger
        : item.open ? uiColors.success : transferring ? uiColors.accent : uiColors.muted
    color: Qt.tint(uiColors.surface, Qt.alpha(uiColors.accent, chosen ? .09 : hover.hovered ? .032 : 0))
    highlighted: chosen
    HoverHandler { id: hover }
    required property TaskMenu actions
    readonly property alias menuButton: options
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: function(point, button) {
            root.actions.present(root, point.position)
        }
    }
    Keys.onMenuPressed: actions.present(root, null)
    component TaskAction: UiButton {
        required property string glyph
        appearance: "quiet"
        implicitHeight: 32; implicitWidth: 36
        leftPadding: 6; rightPadding: 6
        display: AbstractButton.IconOnly
        icon.source: iconsBase + glyph + "_regular.svg"
        icon.width: 18; icon.height: 18
        palette.buttonText: !enabled ? uiColors.disabled : hovered || visualFocus
                            ? uiColors.accent : uiColors.secondary
        hint: text
        ToolTip.visible: hovered && !root.actions.visible
    }
    component Metric: UiText {
        role: root.roomy ? "Body" : "Secondary"
        font.features: ({"tnum": 1})
        color: uiColors.muted
    }
    RowLayout {
        id: content
        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: root.roomy ? 21 : 14; anchors.rightMargin: 14
        spacing: root.roomy ? 18 : 8
        Thumbnail {
            id: thumb; objectName: "taskCover-" + root.item.id
            surround: root.color
            Layout.preferredWidth: root.width >= 750 ? 104 : 88
            Layout.preferredHeight: Layout.preferredWidth * 9 / 16
            imageFillMode: Image.PreserveAspectFit
            source: root.item.thumbnail; placeholder: i18n.messages["thumbnail.video"]
            visible: root.roomy
            TapHandler {
                enabled: root.item.open && !root.choosing
                onTapped: download.taskAction(root.item.id, "open")
                cursorShape: Qt.PointingHandCursor
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: root.transferring ? 5 : 8
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                UiElidedText {
                    objectName: "taskTitle-" + root.item.id
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    text: root.item.title; role: "CardTitle"; maximumLineCount: 1
                }
                UiText {
                    objectName: "taskPercent-" + root.item.id
                    text: root.item.percentText
                    visible: !root.item.open && text !== "—%"
                    font.features: ({"tnum": 1})
                    color: root.statusColor
                }
            }
            Item {
                id: detail
                Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.preferredWidth: 0
                readonly property bool fits: !root.warning && width >= status.implicitWidth + quality.implicitWidth
                        + metrics.naturalWidth + 72
                implicitHeight: Math.max(labels.implicitHeight, metrics.visible ? metrics.y + metrics.implicitHeight : 0)
                RowLayout {
                    id: labels
                    width: detail.fits ? implicitWidth : detail.width
                    spacing: 8
                    UiGlyph { visible: root.item.open && !root.warning; name: "check"; size: 15; tint: root.statusColor }
                    UiText {
                        id: status
                        objectName: "taskStatus-" + root.item.id
                        Layout.minimumWidth: 0; Layout.fillWidth: root.warning
                        text: root.warning
                            ? (i18n.messages[root.item.statusKey] || root.item.statusText) + " · " + root.item.warningMessages.map(function(message) { return i18n.sourceText(message) }).join(" · ")
                            : (i18n.messages[root.item.statusKey] || root.item.statusText)
                        role: root.roomy ? "Body" : "Secondary"; color: root.statusColor; wrapMode: Text.Wrap
                    }
                    UiText { text: "·"; visible: quality.visible; color: uiColors.muted }
                    UiElidedText {
                        id: quality
                        Layout.minimumWidth: 0
                        text: root.item.clipRange ? root.item.quality + " · " + i18n.messages["task.clip_range"].replace("{range}", root.item.clipRange) : root.item.quality
                        role: root.roomy ? "Body" : "Secondary"; color: uiColors.muted; maximumLineCount: 1
                        visible: text.length > 0
                    }
                    Item { visible: !detail.fits && !root.warning; Layout.fillWidth: true; Layout.preferredWidth: 0 }
                }
                Flow {
                    id: metrics
                    x: detail.fits ? labels.width + 16 : 0
                    y: detail.fits ? 0 : labels.implicitHeight + 4
                    width: Math.max(0, detail.width - x)
                    readonly property real naturalWidth: bytes.implicitWidth + (root.item.live ? speed.implicitWidth + eta.implicitWidth + 40 : 0)
                    visible: root.item.live || bytes.text.length > 0
                    spacing: 20
                    Metric {
                        id: speed; objectName: "taskSpeed-" + root.item.id
                        visible: root.item.live
                        text: root.item.calculating ? i18n.messages["common.calculating"] : root.item.speed
                    }
                    Metric {
                        id: bytes
                        objectName: "taskBytes-" + root.item.id
                        text: {
                            const row = root.item
                            if (row.open) return row.sizeTotal || "—"
                            if (!row.sizeTemplate) return row.size
                            const total = row.sizeEstimated
                                ? i18n.messages["task.estimate"].replace("{size}", row.sizeTotal) : row.sizeTotal
                            if (row.sizeDownloaded === "—") return total === "—" ? "" : total
                            if (total === "—") return row.sizeDownloaded
                            return i18n.messages[row.sizeTemplate].replace("{downloaded}", row.sizeDownloaded).replace("{total}", total)
                        }
                    }
                    Metric {
                        id: eta
                        objectName: "taskEta-" + root.item.id
                        visible: root.item.live
                        // Reserve the metric slot while the sample rate settles.
                        opacity: root.item.etaTime && root.item.etaTime !== "—" ? 1 : 0
                        Accessible.ignored: !opacity
                        Behavior on opacity { NumberAnimation { duration: motion.fast } }
                        text: root.item.etaTemplate ? i18n.messages[root.item.etaTemplate].replace("{time}", root.item.etaTime || "—") : root.item.eta
                    }
                }
            }
            UiProgress {
                Layout.fillWidth: true; Layout.topMargin: 3
                objectName: "taskProgress-" + root.item.id
                visible: root.transferring
                value: root.item.progressValue / 100
                indeterminate: root.item.indeterminate && visible
                immediate: root.item.stopping || root.item.open
                fillColor: root.item.open || root.item.retry ? root.statusColor
                         : root.item.stopping ? Qt.alpha(uiColors.muted, .6) : uiColors.accent
                endColor: fillColor
                color: uiColors.stroke
            }
        }
        RowLayout {
            spacing: root.roomy ? 10 : 4
            // One real button per row. The remaining commands (including
            // cancel while downloading) live in the shared context menu.
            TaskAction {
                readonly property string actionName: root.item.pauseVisible
                    ? (root.item.resumeEnabled ? "resume" : "pause")
                    : root.item.cancel ? "cancel" : root.item.retry ? "retry" : root.item.folder ? "folder" : ""
                readonly property string controlId: actionName === "resume" || actionName === "pause" ? "Pause"
                    : actionName === "cancel" ? "Cancel" : actionName === "retry" ? "Retry" : "Folder"
                glyph: actionName === "cancel" ? "dismiss" : actionName || "folder"
                objectName: "task" + controlId + "-" + root.item.id
                text: actionName === "cancel" ? (root.item.status === "CANCELLING"
                    ? i18n.messages["task.status.cancelling"] : i18n.messages["task.action.cancel"])
                    : actionName === "folder" ? i18n.messages["action.open_folder"]
                    : actionName === "retry" ? i18n.messages["action.retry"]
                    : actionName === "resume" ? i18n.messages["task.action.resume"] : i18n.messages["task.action.pause"]
                visible: actionName.length > 0
                enabled: !root.choosing && (actionName === "cancel" ? root.item.cancelEnabled
                    : actionName === "pause" ? root.item.pauseEnabled : true)
                opacity: root.choosing ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: motion.fast } }
                onClicked: download.taskAction(root.item.id, actionName)
            }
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
                    icon.source: iconsBase + "more_regular.svg"; hint: i18n.messages["common.more"]
                    ToolTip.visible: hovered && !root.actions.visible
                    Accessible.name: hint
                    onClicked: root.actions.present(root, null)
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
