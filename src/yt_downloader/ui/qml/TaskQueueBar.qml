import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: bar
    objectName: "taskQueueBar"
    required property int taskCount
    height: 40
    color: uiColors.canvas
    readonly property bool selecting: download.fields.taskSelecting
    readonly property int picked: download.fields.selectedTaskIds.length
    readonly property int eligible: download.fields.removableTaskCount
    readonly property bool compact: width < 530
    readonly property bool canSelect: eligible > 1 && !download.fields.busy

    // Do not let clicks in the pinned bar reach a card scrolling underneath.
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
    Shortcut {
        sequence: "Escape"
        enabled: bar.selecting && shell.state.page === 0 && dialogs.model.count === 0
        onActivated: bar.exitSelection()
    }
    function exitSelection() {
        download.selectTasks(false)
        if (choose.visible) choose.forceActiveFocus()
    }
    RowLayout {
        anchors.fill: parent; spacing: 10
        visible: !bar.selecting
        UiText {
            Layout.minimumWidth: 0; Layout.maximumWidth: Math.max(0, bar.width - badge.width - 72)
            text: i18n.messages["download.tasks"]; role: "SectionTitle"; elide: Text.ElideRight
            font.pointSize: bar.compact ? 12.75 : 15
        }
        Rectangle {
            id: badge; objectName: "taskCountBadge"
            visible: bar.taskCount > 0
            implicitWidth: Math.max(26, countLabel.implicitWidth + 14); implicitHeight: 24
            radius: 12; color: uiColors.highContrast ? uiColors.selection : Qt.tint(uiColors.canvas, Qt.alpha(uiColors.secondary, .08))
            UiText {
                id: countLabel; anchors.centerIn: parent
                text: bar.taskCount; role: "Body"; color: uiColors.secondary
                Accessible.name: i18n.messages["download.task_count"].replace("{count}", bar.taskCount)
            }
        }
        Item { Layout.fillWidth: true }
        RowLayout {
            visible: !bar.compact && total.text.length > 0
            spacing: 8; Layout.rightMargin: bar.canSelect ? 8 : 12
            UiGlyph { name: "stats"; size: 18; tint: uiColors.muted }
            UiText {
                id: total; objectName: "queueSpeed"
                text: download.totalSpeed; role: "Secondary"; color: uiColors.muted
                font.features: ({"tnum": 1})
            }
        }
        UiButton {
            id: choose; objectName: "taskMultiSelect"
            visible: bar.canSelect
            Layout.rightMargin: bar.width >= 360 ? 6 : 0
            appearance: "quiet"; leftPadding: 9; rightPadding: 9
            icon.source: iconsBase + "checklist_regular.svg"
            palette.buttonText: uiColors.secondary
            hint: i18n.messages["task.multi"]
            Accessible.description: i18n.messages["task.selection_hint"]
            onClicked: {
                download.selectTasks(true)
                allTasks.forceActiveFocus()
            }
        }
    }
    RowLayout {
        objectName: "taskSelectionBar"
        anchors.fill: parent
        visible: bar.selecting
        spacing: bar.compact ? 8 : 14
        CheckBox {
            id: allTasks; objectName: "taskSelectAll"
            tristate: true
            checkState: !bar.picked ? Qt.Unchecked : bar.picked === bar.eligible ? Qt.Checked : Qt.PartiallyChecked
            nextCheckState: function() { return checkState }
            onClicked: download.toggleAllTasks()
            implicitHeight: 38; padding: 0
            indicator: UiCheckIndicator { control: allTasks }
            text: i18n.messages["history.select_all"]
            Accessible.description: i18n.messages["task.selection_hint"]
            contentItem: UiText { leftPadding: 28; text: allTasks.text }
        }
        Rectangle { implicitWidth: 1; implicitHeight: 18; color: uiColors.stroke }
        UiText {
            objectName: "taskSelectedCount"
            Layout.fillWidth: true; Layout.minimumWidth: 0
            readonly property string message: i18n.messages["collection.selected_count"]
                .replace("{selected}", bar.picked).replace("{total}", bar.eligible)
            text: bar.compact ? bar.picked + " / " + bar.eligible : message
            Accessible.name: message
            color: bar.picked ? uiColors.accent : uiColors.secondary
            role: "Secondary"; elide: Text.ElideRight
        }
        UiButton {
            objectName: "taskRemoveSelected"
            visible: bar.picked > 0; enabled: visible
            appearance: "quiet"; leftPadding: 10; rightPadding: 10
            palette.buttonText: uiColors.danger
            icon.source: iconsBase + "delete_regular.svg"
            icon.width: 17; icon.height: 17
            text: i18n.messages["task.remove_selected"]
            display: bar.compact ? AbstractButton.IconOnly : AbstractButton.TextBesideIcon
            hint: (bar.compact ? text + " · " : "") + i18n.messages["task.selection_hint"]
            Accessible.description: i18n.messages["task.selection_hint"]
            onClicked: download.removeSelectedTasks()
        }
        UiButton {
            objectName: "taskSelectDone"
            appearance: "quiet"; leftPadding: 9; rightPadding: 9
            icon.source: iconsBase + "dismiss_regular.svg"
            icon.width: 17; icon.height: 17
            hint: i18n.messages["common.cancel"] + " (Esc)"
            onClicked: bar.exitSelection()
        }
    }
}
