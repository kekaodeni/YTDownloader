import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: root
    objectName: "downloadPage"
    readonly property int taskCount: download.taskCount
    component HeadingAction: UiButton {
        id: action
        required property real actionSpace
        appearance: "quiet"
        leftPadding: 9; rightPadding: 9; spacing: 7
        icon.width: 17; icon.height: 17
        palette.buttonText: theme.state.accent
        TextMetrics { id: labelMetrics; text: action.text; font: action.font }
        display: labelMetrics.advanceWidth + icon.width + spacing + leftPadding + rightPadding + 2 > actionSpace
                 ? AbstractButton.IconOnly : AbstractButton.TextBesideIcon
        hint: display === AbstractButton.IconOnly ? text : ""
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: root.width < 620 ? 20 : 32
        spacing: 14
        Item {
            id: commandBar
            Layout.rightMargin: 20; Layout.fillWidth: true
            implicitHeight: Math.max(40, pageTitle.implicitHeight)
            readonly property bool selecting: download.state.taskSelecting
            // The two sets of actions occupy the same space. Fade through
            // the canvas so that their labels never draw over one another.
            property real modeProgress: selecting ? 1 : 0
            Behavior on modeProgress { NumberAnimation { duration: motion.standard; easing.type: Easing.InOutSine } }
            readonly property real normalAlpha: Math.max(0, 1 - modeProgress * 2)
            readonly property real selectionAlpha: Math.max(0, modeProgress * 2 - 1)
            UiText {
                id: pageTitle; objectName: "downloadTitle"
                anchors.verticalCenter: parent.verticalCenter
                text: i18n.messages["nav.download"]; role: "PageTitle"
            }
            Shortcut {
                sequence: "Escape"
                enabled: commandBar.selecting && shell.state.page === 0 && dialogs.model.count === 0
                onActivated: download.selectTasks(false)
            }
            HeadingAction {
                objectName: "taskSelectDone"
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                actionSpace: commandBar.width - pageTitle.width - 12
                icon.source: assetsBase + "icons/check_regular.svg"
                text: i18n.messages["common.done"]
                enabled: commandBar.selecting
                opacity: commandBar.selectionAlpha; visible: opacity > 0
                onClicked: download.selectTasks(false)
            }
        }
        Item {
            Layout.fillWidth: true; Layout.rightMargin: 20
            implicitHeight: mediaBar.implicitHeight
            MediaInputBar {
                id: mediaBar
                resultWidth: reopen.visible ? reopen.width + 5 : 0
                width: parent.width; controller: download
                enabled: !commandBar.selecting
                opacity: commandBar.normalAlpha; visible: opacity > 0
                layer.enabled: opacity > 0 && opacity < 1
            }
            HeadingAction {
                id: reopen; objectName: "reopenResult"
                parent: mediaBar.resultHost
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                actionSpace: mediaBar.resultHost.parent.width - 240
                icon.source: assetsBase + "icons/result_regular.svg"
                text: i18n.messages["download.reopen"]
                enabled: !commandBar.selecting && download.state.ready && !download.state.panelOpen
                visible: enabled || opacity > 0
                opacity: download.state.ready && !download.state.panelOpen ? 1 : 0
                onClicked: download.setPanelOpen(true)
            }
            Rectangle {
                objectName: "taskSelectionBar"
                anchors.fill: parent
                enabled: commandBar.selecting
                opacity: commandBar.selectionAlpha; visible: opacity > 0
                color: theme.state.surface; radius: 10; border.color: theme.state.stroke
                RowLayout {
                    anchors.fill: parent; anchors.margins: parent.width < 520 ? 10 : 16; spacing: 12
                    CheckBox {
                        id: allTasks
                        objectName: "taskSelectAll"
                        tristate: true
                        checkState: !download.state.selectedTaskIds.length ? Qt.Unchecked
                            : download.state.selectedTaskIds.length === download.state.removableTaskCount ? Qt.Checked : Qt.PartiallyChecked
                        nextCheckState: function() { return checkState }
                        onClicked: download.toggleAllTasks()
                        implicitHeight: 38; padding: 0
                        indicator: UiCheckIndicator { control: allTasks }
                        text: i18n.messages["history.select_all"]
                        contentItem: UiText { leftPadding: 28; text: allTasks.text; verticalAlignment: Text.AlignVCenter }
                    }
                    Rectangle { implicitWidth: 1; implicitHeight: 28; color: theme.state.stroke }
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 4
                        UiText {
                            Layout.fillWidth: true; role: "CardTitle"; wrapMode: Text.Wrap
                            text: i18n.messages["collection.selected_count"].replace("{selected}", download.state.selectedTaskIds.length).replace("{total}", download.state.removableTaskCount)
                        }
                        UiText {
                            Layout.fillWidth: true; role: "Caption"; color: theme.state.secondary
                            text: i18n.messages["task.selection_hint"]; wrapMode: Text.Wrap
                        }
                    }
                    UiDeleteButton {
                        objectName: "taskRemoveSelected"
                        text: commandBar.width < 510 ? "" : i18n.messages["task.remove_selected"]
                        hint: i18n.messages["task.remove_selected"]
                        enabled: download.state.selectedTaskIds.length > 0
                        onClicked: download.removeSelectedTasks()
                    }
                }
            }
        }
        ListView {
            id: tasks
            objectName: "taskList"
            Layout.fillWidth: true; Layout.fillHeight: true
            model: download.tasks
            spacing: 10; clip: true; reuseItems: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) { wheel.stop(); viewport.takeControl() } }
            WheelSmoother { id: wheel; view: tasks; onStarted: viewport.takeControl() }
            UiListViewport { id: viewport; view: tasks; header: tasks.headerItem }
            onDraggingChanged: if (dragging) viewport.takeControl()
            Keys.priority: Keys.AfterItem
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_PageDown || event.key === Qt.Key_PageUp ||
                    event.key === Qt.Key_Home || event.key === Qt.Key_End) {
                    const distance = event.key === Qt.Key_Home || event.key === Qt.Key_End
                        ? tasks.contentHeight : Math.max(1, tasks.height - 80)
                    wheel.move(event.key === Qt.Key_Home || event.key === Qt.Key_PageUp ? -distance : distance, true)
                    event.accepted = true
                }
            }
            Connections {
                target: download
                function onTaskRowsChanging() { wheel.stop(); viewport.prepareRows() }
            }
            Connections {
                target: shell
                function onScrollToTopRequested() { wheel.stop(); viewport.positionAt(tasks.headerItem) }
            }
            // Reserve only the disappearing height so the list cannot clamp
            // the offset halfway through an empty-queue collapse.
            footer: Item { width: tasks.width; height: viewport.boundaryReserve + viewport.collapseExtent }
            header: Item {
                width: tasks.width - 20
                height: panel.height + heading.height + 8 + 10 * panel.reveal
                DownloadPanel {
                    id: panel
                    width: parent.width
                    view: tasks; anchorController: viewport; wheelController: wheel
                    onVisibleChanged: if (!visible && reopen.enabled && shell.state.page === 0) reopen.forceActiveFocus()
                    Shortcut {
                        sequence: "Escape"
                        enabled: !download.state.taskSelecting && panel.opened && shell.state.page === 0 && dialogs.model.count === 0
                        onActivated: download.setPanelOpen(false)
                    }
                }
                RowLayout {
                    id: heading
                    width: parent.width; height: Math.max(38, implicitHeight)
                    y: panel.height + 10 * panel.reveal
                    spacing: 10
                    UiText {
                        id: taskTitle
                        Layout.minimumWidth: 0; Layout.maximumWidth: Math.max(0, heading.width - taskBadge.width - 72)
                        text: i18n.messages["download.tasks"]; role: "SectionTitle"; elide: Text.ElideRight
                    }
                    Rectangle {
                        id: taskBadge; objectName: "taskCountBadge"
                        visible: root.taskCount > 0
                        implicitWidth: Math.max(26, countLabel.implicitWidth + 14); implicitHeight: 24
                        radius: 12; color: theme.state.selection
                        UiText {
                            id: countLabel; anchors.centerIn: parent
                            text: root.taskCount; role: "Numeric"; color: theme.state.accent
                            Accessible.name: i18n.messages["download.task_count"].replace("{count}", root.taskCount)
                        }
                    }
                    Item { Layout.fillWidth: true }
                    HeadingAction {
                        objectName: "taskMultiSelect"
                        actionSpace: heading.width - taskTitle.width - taskBadge.width - 3 * heading.spacing
                        enabled: !commandBar.selecting && !download.state.busy && download.state.removableTaskCount > 0
                        opacity: !download.state.busy && download.state.removableTaskCount > 0 ? commandBar.normalAlpha : 0
                        visible: opacity > 0
                        text: i18n.messages["task.multi"]
                        icon.source: assetsBase + "icons/checklist_regular.svg"
                        hint: display === AbstractButton.IconOnly ? text : i18n.messages["task.selection_hint"]
                        onClicked: download.selectTasks(true)
                    }
                }
            }
            delegate: Item {
                id: taskDelegate
                required property var item
                property real entranceOffset: 0
                transform: Translate { y: taskDelegate.entranceOffset }
                width: tasks.width - 20
                height: cardLoader.item ? cardLoader.item.implicitHeight : 0
                Loader {
                    id: cardLoader
                    width: parent.width
                    sourceComponent: taskDelegate.item.kind === "summary" ? summaryComponent : taskComponent
                }
                // Let ListView position variable-height rows immediately, even
                // when a status change resizes a card during its entrance.
                ListView.onAdd: entrance.restart()
                ListView.onReused: { entrance.stop(); opacity = 1; entranceOffset = 0 }
                ParallelAnimation {
                    id: entrance
                    NumberAnimation { target: taskDelegate; property: "opacity"; from: 0; to: 1; duration: motion.standard; easing.type: motion.easing }
                    NumberAnimation { target: taskDelegate; property: "entranceOffset"; from: motion.categoryOffset; to: 0; duration: motion.movement; easing.type: motion.easing }
                }
                Component { id: taskComponent; TaskCard { item: taskDelegate.item; width: taskDelegate.width } }
                Component { id: summaryComponent; BatchSummary { item: taskDelegate.item; width: taskDelegate.width } }
            }
            Column {
                anchors.centerIn: parent; width: Math.min(340, parent.width - 32); spacing: 14
                opacity: !download.state.panelOpen && tasks.count === 0 && parent.height > implicitHeight + 80 ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: motion.fast } }
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter; width: 56; height: 56; radius: 16; color: theme.state.selection
                    ToolButton { anchors.centerIn: parent; icon.source: assetsBase + "icons/arrow_download_regular.svg"; icon.width: 26; icon.height: 26; icon.color: theme.state.accent; background: null; enabled: false; Accessible.ignored: true }
                }
                UiText { width: parent.width; text: i18n.messages["download.empty.title"]; role: "SectionTitle"; horizontalAlignment: Text.AlignHCenter }
                UiText { width: parent.width; text: i18n.messages["download.empty.body"]; role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
}
