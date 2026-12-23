import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// A result presentation, never a batch downloader or parent task.
UiCard {
    id: root
    required property var item
    implicitHeight: content.implicitHeight + 32
    required property TaskMenu actions
    readonly property alias menuButton: toggle
    readonly property bool choosing: download.state.taskSelecting
    readonly property bool chosen: choosing && download.state.selectedTaskIds.includes(item.id)
    color: chosen ? Qt.tint(theme.state.surface, Qt.alpha(theme.state.accent, .045)) : theme.state.surface
    Behavior on color { ColorAnimation { duration: motion.fast } }
    border.color: chosen ? Qt.alpha(theme.state.accent, .42)
                  : hover.hovered ? Qt.alpha(theme.state.accent, .33) : theme.state.stroke
    Behavior on border.color { ColorAnimation { duration: motion.fast } }
    HoverHandler { id: hover }
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: function(point, button) { root.actions.present(root, point.position) }
    }
    Keys.onMenuPressed: actions.present(root, null)
    objectName: item.id
    ColumnLayout {
        id: content
        anchors.left: parent.left; anchors.right: parent.right
        anchors.top: parent.top; anchors.margins: 16
        spacing: 10
        GridLayout {
            Layout.fillWidth: true
            columns: root.width >= 650 ? 2 : 1
            columnSpacing: 16; rowSpacing: 10
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4
                UiText { Layout.fillWidth: true; text: i18n.messages["notification.batch_complete"]; role: "CardTitle"; wrapMode: Text.Wrap }
                UiText {
                    objectName: "batchCounts-" + root.item.id
                    Layout.fillWidth: true
                    text: i18n.messages["batch.completed"].replace("{count}", root.item.completed)
                          + (root.item.failed ? " · " + i18n.messages["batch.failed"].replace("{count}", root.item.failed) : "")
                          + (root.item.cancelled ? " · " + i18n.messages["batch.cancelled"].replace("{count}", root.item.cancelled) : "")
                    role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                }
            }
            Flow {
                opacity: root.choosing ? 0 : 1
                enabled: !root.choosing
                Behavior on opacity { NumberAnimation { duration: motion.fast } }
                Layout.fillWidth: parent.columns === 1
                Layout.preferredWidth: parent.columns === 1 ? 0 : toggle.implicitWidth + folder.implicitWidth + remove.implicitWidth + 2 * spacing
                Layout.alignment: Qt.AlignRight
                spacing: 8
                UiButton {
                    id: toggle
                    objectName: "batchDetails-" + root.item.id
                    text: i18n.messages[root.item.expanded ? "batch.hide_details" : "batch.details"]
                    contentItem: RowLayout {
                        spacing: 8
                        UiText { text: toggle.text; role: "Button"; color: toggle.palette.buttonText }
                        Image {
                            source: assetsBase + (theme.state.dark ? "icons/chevron_down_dark.svg" : "icons/chevron_down_light.svg")
                            sourceSize.width: 18; sourceSize.height: 18
                            rotation: root.item.expanded ? 180 : 0
                            Behavior on rotation { NumberAnimation { duration: motion.movement; easing.type: motion.easing } }
                        }
                    }
                    onClicked: download.summaryAction(root.item.id, "details")
                }
                UiButton { id: folder; text: i18n.messages["action.open_folder"]; onClicked: download.summaryAction(root.item.id, "folder") }
                UiDeleteButton {
                    id: remove
                    objectName: "batchRemove-" + root.item.id
                    leftPadding: 8; rightPadding: 8
                    hint: i18n.messages["task.remove_card"]
                    onClicked: download.summaryAction(root.item.id, "remove")
                }
            }
        }
        Item {
            id: details
            Layout.fillWidth: true
            Layout.preferredHeight: root.item.expanded ? rows.implicitHeight : 0
            clip: true
            enabled: root.item.expanded && !root.choosing
            opacity: root.item.expanded ? 1 : 0
            Behavior on Layout.preferredHeight { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
            Behavior on opacity { NumberAnimation { duration: motion.standard; easing.type: motion.easing } }
            ColumnLayout {
                id: rows
                width: parent.width
                spacing: 8
                Repeater {
                    model: root.item.expanded || details.opacity > 0 ? root.item.details : []
                    RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 10
                        Thumbnail { Layout.preferredWidth: 52; Layout.preferredHeight: 30; source: modelData.thumbnail; placeholder: i18n.messages["thumbnail.video"] }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 2
                            UiText { Layout.fillWidth: true; text: modelData.title; role: "Secondary"; elide: Text.ElideRight }
                            UiText { Layout.fillWidth: true; text: modelData.quality + " · " + modelData.size; role: "Caption"; color: theme.state.muted; elide: Text.ElideRight }
                        }
                        UiText { text: i18n.messages[modelData.statusKey]; role: "Caption"; color: theme.state.secondary }
                        UiButton {
                            visible: modelData.canOpen
                            appearance: "quiet"; hint: i18n.messages["action.open_file"]
                            icon.source: assetsBase + "icons/open_regular.svg"
                            leftPadding: 8; rightPadding: 8
                            onClicked: download.taskAction(modelData.id, "open")
                        }
                    }
                }
            }
        }
    }
    CheckBox {
        id: pick
        objectName: "batchSelect-" + root.item.id
        enabled: root.choosing; checked: root.chosen
        x: root.width - width - 16; y: 16
        width: 36; height: 32; padding: 0; leftPadding: 8
        opacity: enabled ? 1 : 0; visible: enabled || opacity > 0
        Behavior on opacity { NumberAnimation { duration: motion.fast } }
        indicator: UiCheckIndicator { control: pick }
        contentItem: Item {}
        Accessible.name: i18n.messages["action.select_item"].replace("{title}", i18n.messages["notification.batch_complete"])
        onClicked: download.toggleTask(root.item.id)
    }
    MouseArea {
        anchors.fill: parent
        visible: root.choosing
        cursorShape: Qt.PointingHandCursor
        onClicked: download.toggleTask(root.item.id)
    }
}
