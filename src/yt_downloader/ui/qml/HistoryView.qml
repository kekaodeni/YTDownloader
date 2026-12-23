import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
Item {
    id: root
    objectName: "historyPage"
    ColumnLayout {
        anchors.fill: parent; anchors.margins: root.width < 620 ? 20 : 32; spacing: 18
        RowLayout {
            objectName: "historyHeader"; Layout.fillWidth: true; Layout.rightMargin: 20; spacing: 12
            UiText {
                text: i18n.messages["history.title"]; role: "PageTitle"
                Layout.minimumWidth: 0; elide: Text.ElideRight
            }
            Rectangle {
                implicitWidth: total.implicitWidth + 18; implicitHeight: 24
                radius: 12; color: theme.state.selection
                UiText { id: total; anchors.centerIn: parent; role: "Secondary"; color: theme.state.accent; text: history.model.count }
            }
            Item { Layout.fillWidth: true }
        }
        Flow {
            id: historyActions
            Layout.fillWidth: true; Layout.rightMargin: 20; spacing: 8
            visible: !history.state.managing && history.model.count > 0
            UiButton {
                id: openButton; objectName: "historyItemOpen"; action: openAction
                icon.source: assetsBase + "icons/open_regular.svg"; icon.width: 17; icon.height: 17
            }
            UiButton {
                id: folderButton; objectName: "historyItemFolder"; action: folderAction
                icon.source: assetsBase + "icons/folder_regular.svg"; icon.width: 17; icon.height: 17
            }
            UiButton {
                id: more; objectName: "historyMore"; text: i18n.messages["common.more"]
                icon.source: assetsBase + "icons/more_regular.svg"
                enabled: history.state.selectedId.length > 0
                onClicked: contextMenu.openAtButton(more, false, 4)
            }
            Item {
                width: Math.max(0, historyActions.width - openButton.width - folderButton.width - more.width - manageButton.width - 4 * historyActions.spacing)
                height: 1
            }
            UiButton {
                id: manageButton; objectName: "historyManageButton"
                text: i18n.messages["history.manage"]; appearance: "primary"
                icon.source: assetsBase + "icons/preferences_regular.svg"; icon.width: 17; icon.height: 17
                onClicked: history.manage(true)
            }
        }
        Flow {
            id: managementToolbar
            objectName: "historyManagementToolbar"; Layout.rightMargin: 20
            Layout.fillWidth: true
            spacing: 10
            visible: history.state.managing
            RowLayout {
                id: selectionGroup
                objectName: "historySelectionGroup"
                width: implicitWidth; height: 38; spacing: 14
                CheckBox {
                    id: selectAllCheck
                    objectName: "historySelectAll"
                    text: i18n.messages["history.select_all"]
                    tristate: true
                    checkState: history.state.selectAllState
                    nextCheckState: function() { return history.state.selectAllState }
                    enabled: history.state.selectableCount > 0
                    function activateSelectAll() { history.selectAll(history.state.selectAllState !== Qt.Checked) }
                    onClicked: activateSelectAll()
                    Keys.onReturnPressed: function(event) { event.accepted = true; activateSelectAll() }
                    Keys.onEnterPressed: function(event) { event.accepted = true; activateSelectAll() }
                    hoverEnabled: true
                    leftPadding: 8; rightPadding: 8; topPadding: 0; bottomPadding: 0; spacing: 8
                    implicitWidth: indicator.width + spacing + contentItem.implicitWidth + leftPadding + rightPadding
                    implicitHeight: 38
                    Layout.alignment: Qt.AlignVCenter
                    font.family: theme.fontFamily("Button", "全选")
                    font.pointSize: theme.fontSize("Button")
                    font.weight: theme.fontWeight("Button")
                    Accessible.role: Accessible.CheckBox
                    Accessible.name: i18n.messages["history.select_all"]
                    Accessible.description: checkState === Qt.Checked ? i18n.messages["history.selection.all"] : checkState === Qt.PartiallyChecked ? i18n.messages["history.selection.partial"] : i18n.messages["history.selection.unselected"]
                    indicator: Rectangle {
                        objectName: "historySelectAllIndicator"
                        x: selectAllCheck.leftPadding
                        y: (selectAllCheck.height - height) / 2
                        width: 18; height: 18; radius: 5
                        color: !selectAllCheck.enabled ? theme.state.subtle
                            : selectAllCheck.checkState !== Qt.Unchecked ? theme.state.accent
                            : selectAllCheck.hovered ? theme.state.subtle : theme.state.surface
                        Behavior on color { ColorAnimation { duration: motion.micro } }
                        border.width: selectAllCheck.visualFocus ? 2 : 1
                        border.color: selectAllCheck.visualFocus ? theme.state.accent
                            : selectAllCheck.checkState !== Qt.Unchecked ? theme.state.accent : theme.state.stroke
                        Text {
                            objectName: "historySelectAllCheckMark"
                            anchors.centerIn: parent
                            text: "✓"
                            visible: selectAllCheck.checkState === Qt.Checked
                            color: theme.state.onAccent
                            font.pixelSize: 12
                            font.weight: Font.Bold
                        }
                        Text {
                            objectName: "historySelectAllPartialMark"
                            anchors.centerIn: parent
                            text: "−"
                            visible: selectAllCheck.checkState === Qt.PartiallyChecked
                            color: theme.state.onAccent
                            font.pixelSize: 12
                            font.weight: Font.Bold
                        }
                    }
                    contentItem: UiText {
                        leftPadding: selectAllCheck.indicator.width + selectAllCheck.spacing
                        text: selectAllCheck.text
                        color: selectAllCheck.enabled ? theme.state.text : theme.state.disabled
                        verticalAlignment: Text.AlignVCenter
                        font: selectAllCheck.font
                    }
                }
                UiText {
                    id: selectedCount
                    objectName: "historySelectedCount"
                    text: history.state.managementText
                    role: "Caption"
                    color: theme.state.secondary
                    Accessible.name: text
                    Layout.alignment: Qt.AlignVCenter
                }
            }
            Item {
                width: Math.max(0, managementToolbar.width - selectionGroup.implicitWidth - actionGroup.implicitWidth - managementToolbar.spacing * 2)
                height: 1
            }
            RowLayout {
                id: actionGroup
                objectName: "historyActionGroup"
                width: implicitWidth; height: 38; spacing: 10
                UiDeleteButton { objectName: "historyDeleteSelected"; text: i18n.messages["history.delete_selected"]; enabled: history.state.checkedCount > 0; onClicked: history.deleteChecked() }
                UiDeleteButton { objectName: "historyClear"; enabled: history.state.selectableCount > 0; text: i18n.messages["history.clear"]; onClicked: history.clearTerminal() }
                UiButton { objectName: "historyManageToggle"; text: i18n.messages["common.done"]; appearance: "primary"; onClicked: history.manage(false) }
            }
        }
        ListView {
            id: list
            objectName: "historyList"
            Layout.fillWidth: true; Layout.fillHeight: true
            model: history.model; reuseItems: true; clip: true; spacing: 10
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationEnabled: true
            function syncSelectedIndex() {
                const selectedIndex = history.state.selectedIndex
                if (currentIndex !== selectedIndex) currentIndex = selectedIndex
            }
            Component.onCompleted: syncSelectedIndex()
            Connections {
                target: history
                function onChanged() { list.syncSelectedIndex() }
            }
            onCurrentIndexChanged: if (currentIndex >= 0 && history.model.get(currentIndex).id !== history.state.selectedId) history.select(history.model.get(currentIndex).id)
            ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) wheel.stop() }
            WheelSmoother { id: wheel; view: list }
            Keys.onPressed: function(event) {
                wheel.stop()
                if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier))) {
                    if (history.state.selectedId && list.currentItem) contextMenu.popup(list.currentItem, 24, list.currentItem.height - 4)
                    event.accepted = true
                } else if (history.state.managing && (event.key === Qt.Key_Space || event.key === Qt.Key_Return || event.key === Qt.Key_Enter)) {
                    history.toggle(history.state.selectedId); event.accepted = true
                } else if (history.state.managing && event.key === Qt.Key_A && (event.modifiers & Qt.ControlModifier)) {
                    history.selectAll(true); event.accepted = true
                } else if (history.state.managing && event.key === Qt.Key_Delete) {
                    history.deleteChecked(); event.accepted = true
                }
            }
            delegate: Rectangle {
                id: historyRow
                required property var item
                objectName: "history-" + item.id
                Component.onCompleted: history.requestThumbnail(item.id)
                onItemChanged: history.requestThumbnail(item.id)
                ListView.onReused: history.requestThumbnail(item.id)
                width: list.width - 20; height: row.implicitHeight + 28; radius: 10
                property bool rowSelected: history.state.managing ? item.checked : item.id === history.state.selectedId
                property int rowCursorShape: hover.cursorShape
                // Interpolate opaque theme colors; transparent black darkens
                // the midpoint of an otherwise subtle hover transition.
                color: rowSelected ? theme.state.selection : hover.hovered ? theme.state.subtle : theme.state.surface
                Behavior on color { ColorAnimation { duration: motion.micro } }
                // Selection persists while menus/dialogs own keyboard focus.
                border.width: 1
                border.color: rowSelected ? Qt.tint(theme.state.stroke, Qt.alpha(theme.state.accent, .55)) : theme.state.stroke
                Accessible.role: Accessible.ListItem
                Accessible.name: item.title + "，" + i18n.messages[item.statusKey]
                HoverHandler {
                    id: hover
                    cursorShape: history.state.managing && item.deletable ? Qt.PointingHandCursor : Qt.ArrowCursor
                }
                TapHandler {
                    acceptedButtons: Qt.RightButton
                    onTapped: function(point, button) {
                        history.prepareContext(item.id); list.forceActiveFocus()
                        contextMenu.popup(historyRow, point.position.x, point.position.y)
                    }
                }
                MouseArea {
                    objectName: "historyRowHitTarget-" + item.id
                    anchors.fill: parent
                    z: -1
                    acceptedButtons: Qt.LeftButton
                    onClicked: {
                        list.forceActiveFocus()
                        if (history.state.managing) history.toggle(item.id)
                        else history.select(item.id)
                    }
                }
                RowLayout { id: row; anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; anchors.margins: 14; spacing: root.width < 620 ? 10 : 16
                    CheckBox {
                        id: selectCheck
                        objectName: "historySelect-" + item.id
                        visible: history.state.managing
                        enabled: item.deletable
                        checked: item.checked
                        implicitWidth: 24; implicitHeight: 24
                        Layout.preferredWidth: 24; Layout.preferredHeight: 24
                        Layout.alignment: Qt.AlignVCenter
                        padding: 0
                        Accessible.name: i18n.messages["action.select_item"].replace("{title}", item.title)
                        onClicked: history.toggle(item.id)
                        indicator: Rectangle {
                            objectName: "historyCheckboxIndicator-" + item.id
                            x: (selectCheck.width - width) / 2
                            y: (selectCheck.height - height) / 2
                            width: 18; height: 18; radius: 5
                            color: !selectCheck.enabled ? theme.state.subtle : selectCheck.checked ? theme.state.accent : selectCheck.hovered ? theme.state.subtle : theme.state.surface
                            Behavior on color { ColorAnimation { duration: motion.micro } }
                            border.width: selectCheck.visualFocus ? 2 : 1
                            border.color: selectCheck.visualFocus ? theme.state.accent : selectCheck.checked ? theme.state.accent : theme.state.stroke
                            Text {
                                anchors.centerIn: parent
                                text: "✓"
                                opacity: selectCheck.checked ? 1 : 0
                                Behavior on opacity { NumberAnimation { duration: motion.fast } }
                                color: theme.state.onAccent
                                font.pixelSize: 12
                                font.weight: Font.Bold
                            }
                        }
                        contentItem: Item { }
                    }
                    Item {
                        Layout.preferredWidth: root.width < 620 ? 72 : 112
                        Layout.preferredHeight: root.width < 620 ? 64 : 76
                        Thumbnail {
                            id: historyCover
                            surround: historyRow.color
                            decodeExtent: Math.max(parent.width, parent.height)
                            objectName: "historyCover-" + item.id
                            anchors.centerIn: parent
                            width: Math.min(parent.width, parent.height * sourceAspectRatio)
                            height: width / sourceAspectRatio
                            imageFillMode: Image.PreserveAspectFit
                            source: item.thumbnail; placeholder: i18n.messages["thumbnail.video"]
                        }
                    }
                    ColumnLayout { Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 6
                        UiText { role: "CardTitle"; objectName: "historyTitle-" + item.id; Layout.fillWidth: true; text: item.title; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                        UiText { objectName: "historySubtitle-" + item.id; Layout.fillWidth: true; text: item.subtitle + (item.date && /^\d{4}-\d{2}-\d{2}/.test(item.date) ? "    ·    " + item.date.slice(0, 10) : ""); role: "Caption"; color: theme.state.secondary; elide: Text.ElideRight }
                        UiText { objectName: "historyStatusMobile-" + item.id; visible: root.width < 620; text: i18n.messages[item.statusKey]; role: "Caption"; color: theme.state.secondary }
                    }
                    Rectangle {
                        visible: root.width >= 620
                        readonly property color tone: item.statusCode === "COMPLETED" ? theme.state.success
                            : item.statusCode === "FAILED" ? theme.state.danger
                            : item.deletable ? theme.state.secondary : theme.state.accent
                        implicitHeight: 26; implicitWidth: statusLabel.implicitWidth + 22
                        radius: 13; color: Qt.tint(theme.state.surface, Qt.alpha(tone, .085))
                        UiText {
                            id: statusLabel; objectName: "historyStatus-" + item.id; anchors.centerIn: parent
                            text: i18n.messages[item.statusKey]; role: "Caption"; color: parent.tone
                        }
                    }
                    UiButton {
                        objectName: "historyRowMore-" + item.id
                        visible: !history.state.managing
                        implicitWidth: 34; implicitHeight: 34
                        leftPadding: 5; rightPadding: 5; appearance: "quiet"
                        icon.source: assetsBase + "icons/more_regular.svg"
                        Accessible.name: i18n.messages["common.more"] + " " + item.title
                        onClicked: {
                            history.prepareContext(item.id)
                            contextMenu.openAtButton(this, true, 4)
                        }
                    }
                }
            }
            Column { anchors.centerIn: parent; width: parent.width; spacing: 12; visible: history.model.count === 0
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 56; height: 56; radius: 16; color: theme.state.selection
                    UiGlyph { anchors.centerIn: parent; name: "history"; size: 26; tint: theme.state.accent }
                }
                UiText { width: parent.width; text: i18n.messages["history.empty.title"]; role: "SectionTitle"; horizontalAlignment: Text.AlignHCenter }
                UiText { width: parent.width; text: i18n.messages["history.empty.body"]; role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter }
            }
        }
    }
    Action { id: openAction; text: i18n.messages["action.open_file"]; enabled: history.state.fileExists; onTriggered: history.action("open") }
    Action { id: folderAction; text: i18n.messages["action.open_folder"]; enabled: history.state.fileExists; onTriggered: history.action("folder") }
    component HistoryCommand: UiMenuItem {
        id: command
        implicitHeight: 38
        implicitWidth: commandLabel.implicitWidth + 70
        contentItem: RowLayout {
            spacing: 12
            ToolButton {
                enabled: false; Accessible.ignored: true; padding: 0; background: null
                implicitWidth: 22; implicitHeight: 22
                icon.source: command.icon.source; icon.color: command.icon.color
                icon.width: 18; icon.height: 18
            }
            UiText {
                id: commandLabel
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: command.text; color: command.foreground; elide: Text.ElideRight
            }
        }
    }
    UiMenu {
        id: contextMenu; objectName: "historyMenu"
        lightweight: true
        implicitWidth: {
            let w = 224
            for (let i = 0; i < count; i++) {
                const entry = itemAt(i)
                if (entry) w = Math.max(w, entry.implicitWidth + 16)
            }
            return Math.min(w, root.width - 24)
        }
        onClosed: list.forceActiveFocus()
        HistoryCommand { action: openAction; icon.source: assetsBase + "icons/open_regular.svg" }
        HistoryCommand { action: folderAction; icon.source: assetsBase + "icons/folder_regular.svg" }
        HistoryCommand { text: i18n.messages["action.copy_link"]; icon.source: assetsBase + "icons/link_regular.svg"; onTriggered: history.action("copy") }
        HistoryCommand { text: i18n.messages["action.redownload"]; icon.source: assetsBase + "icons/retry_regular.svg"; onTriggered: history.action("retry") }
        HistoryCommand { text: i18n.messages["action.set_video_cover"]; icon.source: assetsBase + "icons/image_regular.svg"; enabled: history.state.fileExists; onTriggered: history.action("cover") }
        UiMenuSeparator { }
        HistoryCommand { objectName: "historyContextDelete"; text: history.state.managing && history.state.checkedCount > 1 ? i18n.messages["history.delete_selected"] : i18n.messages["action.delete_record"]; destructive: true; enabled: history.state.canDelete; onTriggered: { contextMenu.close(); history.action("delete") } }
    }
}
