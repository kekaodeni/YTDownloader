import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: root
    objectName: "downloadPage"
    readonly property int taskCount: download.taskCount
    TaskMenu { id: taskMenu }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: uiSizes.gutter(root.width)
        anchors.topMargin: uiSizes.top(root.width)
        anchors.rightMargin: Math.max(4, uiSizes.gutter(root.width) - uiSizes.scrollGutter)
        anchors.bottomMargin: root.width < 620 ? 12 : 22
        spacing: root.width < 620 ? 13 : 20
        MediaInputBar {
            id: mediaBar
            downloadPage: true
            // Empty feedback in the stacked layout must not expand into the queue.
            Layout.fillHeight: false
            Layout.rightMargin: uiSizes.scrollGutter
            controller: download
        }
        ListView {
            id: tasks
            objectName: "taskList"
            Layout.fillWidth: true; Layout.fillHeight: true
            model: download.tasks
            spacing: 1; clip: true; reuseItems: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: UiScrollBar {
                // Incubating the last rows can move the thumb a pixel or two
                // before release. Keep an actual edge hit until it moves away.
                readonly property real endGap: (1 - visualPosition - visualSize) * availableHeight
                property bool reachedEnd: false
                onEndGapChanged: {
                    if (!pressed) return
                    if (endGap <= 0.01) reachedEnd = true
                    else if (endGap > 3) reachedEnd = false
                }
                onPressedChanged: {
                    if (pressed) {
                        reachedEnd = endGap <= 0.01
                        wheel.stop()
                        viewport.takeControl()
                    } else if (reachedEnd && availableHeight > 0 && size < 1) {
                        viewport.seekBoundary(true)
                    }
                }
            }
            WheelSmoother { id: wheel; view: tasks; onStarted: viewport.takeControl() }
            UiListViewport { id: viewport; view: tasks; header: tasks.headerItem }
            onDraggingChanged: if (dragging) viewport.takeControl()
            Keys.priority: Keys.AfterItem
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Home || event.key === Qt.Key_End) {
                    wheel.stop()
                    viewport.seekBoundary(event.key === Qt.Key_End)
                    event.accepted = true
                } else if (event.key === Qt.Key_PageDown || event.key === Qt.Key_PageUp) {
                    const distance = Math.max(1, tasks.height - 80)
                    wheel.move(event.key === Qt.Key_PageUp ? -distance : distance, true)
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
            // A short list can run out of scroll range before a disclosure
            // finishes closing. Reserve it until the anchor has reached its end.
            footer: Item { width: tasks.width; height: viewport.boundaryReserve + viewport.collapseExtent }
            header: Item {
                width: tasks.width - uiSizes.scrollGutter
                height: panel.height + heading.height + 8 + 21 * panel.reveal
                DownloadPanel {
                    id: panel
                    width: parent.width
                    view: tasks; anchorController: viewport; wheelController: wheel
                    onVisibleChanged: if (!visible && !download.fields.taskSelecting && shell.state.page === 0) mediaBar.focusResult()
                    Shortcut {
                        sequence: "Escape"
                        enabled: !download.fields.taskSelecting && panel.opened && shell.state.page === 0 && dialogs.model.count === 0
                        onActivated: panel.editing ? panel.finishEdit() : download.setPanelOpen(false)
                    }
                }
            }
            // Reserve space in the scrolling header and pin the actual controls
            // at the top edge when the user scrolls past the download panel.
            TaskQueueBar {
                id: heading
                parent: tasks
                taskCount: root.taskCount
                width: tasks.width - uiSizes.scrollGutter; z: 3
                y: tasks.headerItem ? Math.max(0, tasks.headerItem.y + tasks.headerItem.height
                                               - height - 8 - tasks.contentY) : 0
            }
            delegate: Item {
                id: taskDelegate
                required property var item
                required property int index
                property real entranceOffset: 0
                transform: Translate { y: taskDelegate.entranceOffset }
                width: tasks.width - uiSizes.scrollGutter
                // Preserve list geometry while Qt incubates the visible cards.
                height: cardLoader.item ? cardLoader.item.implicitHeight : (width >= 570 ? 95 : 82)
                Loader {
                    id: cardLoader
                    asynchronous: tasks.count > 12 && taskDelegate.item.kind !== "summary"
                    width: parent.width
                    sourceComponent: taskDelegate.item.kind === "summary" ? summaryComponent : taskComponent
                }
                // Let ListView position variable-height rows immediately, even
                // when a status change resizes a card during its entrance.
                ListView.onAdd: entrance.restart()
                ListView.onRemove: if (taskMenu.owner === cardLoader.item) taskMenu.close()
                ListView.onPooled: if (taskMenu.owner === cardLoader.item) taskMenu.close()
                ListView.onReused: { entrance.stop(); opacity = 1; entranceOffset = 0 }
                ParallelAnimation {
                    id: entrance
                    NumberAnimation { target: taskDelegate; property: "opacity"; from: 0; to: 1; duration: motion.standard; easing.type: motion.easing }
                    NumberAnimation { target: taskDelegate; property: "entranceOffset"; from: motion.categoryOffset; to: 0; duration: motion.movement; easing.type: motion.easing }
                }
                Component {
                    id: taskComponent
                    TaskCard {
                        actions: taskMenu; item: taskDelegate.item; width: taskDelegate.width
                        groupStart: taskDelegate.index <= 0 || download.tasks.get(taskDelegate.index - 1).kind === "summary"
                        groupEnd: taskDelegate.index + 1 >= tasks.count || download.tasks.get(taskDelegate.index + 1).kind === "summary"
                    }
                }
                Component { id: summaryComponent; BatchSummary { actions: taskMenu; item: taskDelegate.item; width: taskDelegate.width } }
            }
            UiEmptyState {
                objectName: "downloadEmpty"
                // A whole batch can be added and cleared before the next layout.
                // Read the model directly, as ListView coalesces count changes.
                shown: !download.fields.panelOpen && download.tasks.count === 0
                glyph: "arrow_download"
                title: mediaBar.showResult ? i18n.messages["download.empty.ready"] : i18n.messages["download.empty.title"]
                detail: mediaBar.showResult ? i18n.messages["download.empty.resume"].replace("{action}", i18n.messages["download.reopen"])
                                            : i18n.messages["download.empty.body"]
            }
        }
    }
}
