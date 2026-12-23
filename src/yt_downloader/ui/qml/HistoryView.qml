import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
Item {
    id: root
    objectName: "historyPage"
    property real manageProgress: history.state.managing ? 1 : 0
    Behavior on manageProgress {
        NumberAnimation { duration: motion.fast; easing.type: motion.easing }
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: root.width < 620 ? 20 : 32; spacing: 18
        RowLayout {
            id: header; objectName: "historyHeader"
            Layout.fillWidth: true; Layout.preferredHeight: 40; Layout.rightMargin: 20; spacing: 12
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
            UiField {
                id: search
                objectName: "historySearch"
                visible: history.state.totalCount > 0
                Layout.preferredWidth: Math.min(314, header.width * .53)
                Layout.minimumWidth: 0
                implicitHeight: 38
                placeholderText: i18n.messages["history.search"]
                Accessible.name: placeholderText
                Accessible.description: i18n.messages["history.search_help"]
                leftPadding: 36
                rightPadding: clearQuery.visible ? 36 : keyHint.visible ? 66 : 12
                text: history.state.query
                onTextEdited: history.setQuery(text)
                onAccepted: if (history.model.count) {
                    history.select(history.model.get(0).id)
                    list.forceActiveFocus()
                }
                Keys.onEscapePressed: {
                    if (text.length) history.setQuery("")
                    else list.forceActiveFocus()
                }
                UiGlyph {
                    name: "parse"; size: 16; x: 11; anchors.verticalCenter: parent.verticalCenter
                    tint: search.activeFocus ? theme.state.accent : theme.state.muted
                }
                UiText {
                    id: keyHint
                    text: "Ctrl+F"; role: "Caption"; color: theme.state.muted
                    anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                    visible: !search.activeFocus && !search.text.length && search.width > 250
                    Accessible.ignored: true
                }
                UiButton {
                    id: clearQuery; objectName: "historyClearSearch"
                    visible: search.text.length > 0
                    appearance: "quiet"; hint: i18n.messages["history.clear_search"]
                    icon.source: assetsBase + "icons/dismiss_regular.svg"
                    width: 30; height: 30; padding: 0; leftPadding: 0; rightPadding: 0
                    icon.width: 15; icon.height: 15
                    anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
                    onClicked: { history.setQuery(""); search.forceActiveFocus() }
                }
                Shortcut {
                    sequences: [StandardKey.Find]
                    enabled: shell.state.page === 1 && search.visible && dialogs.model.count === 0 && !contextMenu.visible
                    onActivated: { search.forceActiveFocus(); search.selectAll() }
                }
            }
        }
        // A hidden Flow can size itself from its children. A spacer calculated
        // from that width feeds fractional pixels back into the next layout.
        // Keep toolbar width owned by the page, even when no records exist.
        Item {
            id: historyActions
            objectName: "historyActions"
            Layout.fillWidth: true; Layout.rightMargin: 20
            implicitHeight: Math.max(itemCommands.height, manageButton.y + manageButton.height)
            readonly property bool compact: width < Math.max(480,
                openButton.fullWidth + folderButton.fullWidth + more.fullWidth
                + manageButton.width + 3 * itemCommands.spacing)
            visible: !history.state.managing && history.model.count > 0
            opacity: 1 - root.manageProgress
            component HistoryTool: UiButton {
                id: tool
                TextMetrics { id: label; font: tool.font; text: tool.text }
                readonly property real fullWidth: Math.ceil(label.advanceWidth + leftPadding + rightPadding + icon.width + spacing)
                display: historyActions.compact ? AbstractButton.IconOnly : AbstractButton.TextBesideIcon
                hint: display === AbstractButton.IconOnly ? text : ""
            }
            Row {
                id: itemCommands
                spacing: 8
                HistoryTool {
                    id: openButton; objectName: "historyItemOpen"; action: openAction
                    icon.source: assetsBase + "icons/open_regular.svg"; icon.width: 17; icon.height: 17
                }
                HistoryTool {
                    id: folderButton; objectName: "historyItemFolder"; action: folderAction
                    icon.source: assetsBase + "icons/folder_regular.svg"; icon.width: 17; icon.height: 17
                }
                HistoryTool {
                    id: more; objectName: "historyMore"; text: i18n.messages["common.more"]
                    icon.source: assetsBase + "icons/more_regular.svg"
                    enabled: history.state.selectedId.length > 0
                    onClicked: contextMenu.openAtButton(more, false, 4)
                }
            }
            UiButton {
                id: manageButton; objectName: "historyManageButton"
                anchors.right: parent.right
                y: itemCommands.width + itemCommands.spacing + width > parent.width
                   ? itemCommands.height + itemCommands.spacing : 0
                text: i18n.messages["history.manage"]; appearance: "primary"
                icon.source: assetsBase + "icons/preferences_regular.svg"; icon.width: 17; icon.height: 17
                onClicked: history.manage(true)
            }
        }
        Item {
            id: managementToolbar
            objectName: "historyManagementToolbar"
            Layout.fillWidth: true; Layout.rightMargin: 20
            implicitHeight: Math.max(selectionGroup.height, actionGroup.y + actionGroup.height)
            visible: history.state.managing
            opacity: root.manageProgress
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
                    // The content item already reserves space for the indicator.
                    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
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
            Flow {
                id: actionGroup
                objectName: "historyActionGroup"
                anchors.right: parent.right
                y: selectionGroup.width + spacing + width > parent.width ? selectionGroup.height + spacing : 0
                width: Math.min(managementToolbar.width, Math.ceil(remove.width + done.width + spacing + (clear.visible ? clear.width + spacing : 0)))
                spacing: compact ? 6 : 10
                // Keep the labels of the two destructive actions distinct.
                // Only omit duplicate glyphs when the translation needs room.
                readonly property bool compact: managementToolbar.width < 450
                TextMetrics { id: deleteLabel; font: remove.font; text: remove.text }
                TextMetrics { id: clearLabel; font: clear.font; text: clear.text }
                readonly property bool iconsFit: deleteLabel.advanceWidth + clearLabel.advanceWidth
                    + done.width + 2 * (remove.icon.width + remove.spacing + remove.leftPadding + remove.rightPadding + spacing + 2)
                    <= managementToolbar.width
                component HistoryDelete: UiDeleteButton {
                    leftPadding: actionGroup.compact ? 7 : 14
                    rightPadding: leftPadding
                    display: actionGroup.iconsFit ? AbstractButton.TextBesideIcon : AbstractButton.TextOnly
                }
                HistoryDelete { id: remove; objectName: "historyDeleteSelected"; text: i18n.messages["history.delete_selected"]; enabled: history.state.checkedCount > 0; onClicked: history.deleteChecked() }
                HistoryDelete { id: clear; objectName: "historyClear"; visible: !history.state.filtered; enabled: history.state.selectableCount > 0; text: i18n.messages["history.clear"]; onClicked: history.clearTerminal() }
                UiButton {
                    id: done; objectName: "historyManageToggle"
                    text: i18n.messages["common.done"]; appearance: "primary"
                    leftPadding: actionGroup.compact ? 7 : 14; rightPadding: leftPadding
                    onClicked: history.manage(false)
                }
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
            property string currentQuery: history.state.query
            onCurrentQueryChanged: {
                wheel.stop()
                positionViewAtBeginning()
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
            delegate: UiCard {
                id: historyRow
                required property var item
                objectName: "history-" + item.id
                // A pending row keeps its delegate and id when the download finishes.
                // Request the final file on that transition, even on a hidden page.
                readonly property string completedId: item.statusCode === "COMPLETED" ? item.id : ""
                onCompletedIdChanged: if (completedId) history.requestThumbnail(completedId)
                ListView.onReused: if (completedId) history.requestThumbnail(completedId)
                width: list.width - 20; height: row.implicitHeight + 28
                property bool rowSelected: history.state.managing ? item.checked : item.id === history.state.selectedId
                property int rowCursorShape: hover.cursorShape
                // Interpolate opaque theme colors; transparent black darkens
                // the midpoint of an otherwise subtle hover transition.
                color: rowSelected ? theme.state.selection : hover.hovered ? theme.state.subtle : theme.state.surface
                Behavior on color { ColorAnimation { duration: motion.micro } }
                // Selection persists while menus/dialogs own keyboard focus.
                border.width: 1
                border.color: rowSelected ? Qt.tint(theme.state.stroke, Qt.alpha(theme.state.accent, .55)) : theme.state.stroke
                Behavior on border.color { ColorAnimation { duration: motion.micro } }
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
                    // Share a single trailing slot with the row actions, just
                    // like TaskCard. Switching modes never rewraps a title.
                    Item {
                        implicitWidth: 34; implicitHeight: 34
                        CheckBox {
                            id: selectCheck
                            objectName: "historySelect-" + item.id
                            anchors.fill: parent
                            visible: history.state.managing || opacity > 0
                            enabled: history.state.managing && item.deletable
                            opacity: root.manageProgress
                            checked: item.checked
                            padding: 0; leftPadding: 8
                            Accessible.name: i18n.messages["action.select_item"].replace("{title}", item.title)
                            onClicked: history.toggle(item.id)
                            indicator: UiCheckIndicator {
                                control: selectCheck
                                objectName: "historyCheckboxIndicator-" + item.id
                                implicitWidth: 18; implicitHeight: 18
                            }
                            contentItem: Item { }
                        }
                        UiButton {
                            objectName: "historyRowMore-" + item.id
                            anchors.fill: parent
                            enabled: !history.state.managing
                            visible: enabled || opacity > 0
                            opacity: 1 - root.manageProgress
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
            }
            UiEmptyState {
                objectName: "historyEmpty"
                shown: !history.model.count
                glyph: history.state.filtered ? "parse" : "history"
                title: i18n.messages[history.state.filtered ? "history.no_matches" : "history.empty.title"]
                detail: i18n.messages[history.state.filtered ? "history.search_help" : "history.empty.body"]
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
        // A refresh can remove the target or change a group selection while
        // the menu is open. Never execute a command on the replacement row.
        readonly property string targetId: history.state.selectedId
        readonly property int selectedCount: history.state.checkedCount
        onTargetIdChanged: if (visible) close()
        onSelectedCountChanged: if (visible) close()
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
