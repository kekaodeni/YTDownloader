import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Dialog {
    id: panel
    objectName: "engineHistory"
    property var s: engines.state
    property var m: i18n.messages
    property var restoreFocus
    function present() { restoreFocus = parent.Window.window.activeFocusItem; open() }
    function refresh() {
        engines.filter(["", "nightly", "stable"][filterBox.currentIndex] || "", search.text)
        historyScroll.contentY = 0
    }
    onClosed: if (restoreFocus && restoreFocus.visible) restoreFocus.forceActiveFocus()
    parent: Overlay.overlay; modal: true; focus: true; closePolicy: Popup.CloseOnEscape
    width: Math.min(720, parent ? parent.width - 32 : 720)
    height: Math.min(690, parent ? parent.height - 36 : 690)
    anchors.centerIn: parent; padding: 22
    background: Rectangle { radius: 12; color: theme.state.elevated; border.color: theme.state.stroke }
    Overlay.modal: UiDimmer {}
    opacity: 0; scale: motion.popupScale
    enter: UiPopupEnter { duration: motion.dialog }
    exit: UiPopupExit {}
    contentItem: ColumnLayout {
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            UiText { Layout.fillWidth: true; text: "yt-dlp  ·  " + panel.m["engine.manage"]; role: "SectionTitle"; wrapMode: Text.Wrap }
            UiButton { appearance: "quiet"; text: "×"; hint: panel.m["common.close"]; onClicked: panel.close() }
        }
        UiText { Layout.fillWidth: true; color: theme.state.secondary; text: panel.m["engine.version"] + "   " + panel.s.active; wrapMode: Text.WrapAnywhere }
        RowLayout {
            Layout.fillWidth: true; spacing: 12
            UiCombo { id: filterBox; objectName: "engineFilter"; Layout.preferredWidth: 174; model: [panel.m["engine.all"], "Nightly", "Stable"]; currentIndex: 0; onActivated: panel.refresh() }
            UiField { id: search; objectName: "engineSearch"; Layout.fillWidth: true; Layout.minimumWidth: 90; placeholderText: panel.m["engine.search"]; onTextEdited: panel.refresh() }
        }
        UiScroll {
            id: historyScroll; objectName: "engineScroll"
            Layout.fillWidth: true; Layout.fillHeight: true; contentHeight: body.implicitHeight
            ColumnLayout {
                id: body; width: historyScroll.width - historyScroll.contentInsetRight; spacing: 0
                Repeater {
                    model: panel.s.rows
                    delegate: Rectangle {
                        id: row
                        required property var modelData
                        Layout.fillWidth: true; implicitHeight: rowContent.implicitHeight + 20; radius: 6
                        color: theme.state.elevated
                        opacity: 1
                        Rectangle {
                            anchors.fill: parent; radius: 6; color: theme.state.accent
                            opacity: row.modelData.status === "current" ? .08 : hover.hovered ? .045 : 0
                            Behavior on opacity { NumberAnimation { duration: motion.micro } }
                        }
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: theme.state.stroke; opacity: .55 }
                        HoverHandler { id: hover }
                        RowLayout {
                            id: rowContent; anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; anchors.margins: 12
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 2
                                UiText { Layout.fillWidth: true; text: row.modelData.version; wrapMode: Text.WrapAnywhere; font.weight: Font.DemiBold }
                                UiText { Layout.fillWidth: true; role: "Caption"; wrapMode: Text.Wrap
                                    text: (row.modelData.channel === "builtin" ? panel.m["engine.builtin"] : row.modelData.channel === "stable" ? "Stable" : "Nightly") +
                                          (row.modelData.reason || row.modelData.status ? "   ·   " + panel.m["engine." + (row.modelData.reason || row.modelData.status)] : "")
                                    color: row.modelData.reason ? theme.state.danger : row.modelData.status === "current" ? theme.state.accent : theme.state.secondary }
                            }
                            UiButton {
                                objectName: "engineChoose-" + row.modelData.key
                                visible: !row.modelData.reason && !["current","pending"].includes(row.modelData.status)
                                enabled: !panel.s.busy && !panel.s.pending
                                text: row.modelData.status === "cached" ? panel.m["engine.switch"] : panel.m["engine.install"]
                                onClicked: engines.choose(row.modelData.key, true)
                            }
                        }
                    }
                }
                UiText { Layout.fillWidth: true; visible: !panel.s.rows.length && !panel.s.busy; text: panel.m["engine.empty"]; wrapMode: Text.Wrap }
                UiButton { Layout.alignment: Qt.AlignHCenter; visible: panel.s.more; appearance: "quiet"; text: panel.m["engine.more"]; onClicked: engines.more() }
            }
        }
        UiFlowLine { Layout.fillWidth: true; visible: busy; busy: panel.s.busy && panel.s.phase !== "downloading" }
        UiProgress { Layout.fillWidth: true; visible: panel.s.busy && panel.s.phase === "downloading"; value: panel.s.percent / 100; immediate: true }
        RowLayout {
            visible: panel.s.busy || !!panel.s.error || !!panel.s.pending; Layout.fillWidth: true
            UiText {
                Layout.fillWidth: true; wrapMode: Text.Wrap; role: "Caption"; color: panel.s.error ? theme.state.danger : theme.state.accent
                text: panel.s.error ? panel.m["engine." + panel.s.error] : panel.s.busy ?
                    (panel.s.phase === "downloading" ? panel.m["update.downloading_status"] + " " + panel.s.percent + "%" :
                    panel.s.phase === "checking" ? panel.m["update.checking"] : panel.m["engine." + panel.s.phase] || "") :
                    panel.s.pending ? panel.m["engine.pending"] + "  ·  " + (panel.s.pending === "builtin" ? panel.m["engine.builtin"] : panel.s.pending) + (panel.s.blocked ? "   " + panel.m["engine.blocked"] : "") : ""
            }
            UiButton { visible: panel.s.busy; text: panel.m["common.cancel"]; onClicked: engines.cancel() }
        }
        RowLayout {
            Layout.fillWidth: true
            UiText { Layout.fillWidth: true; text: panel.m["engine.locked"]; wrapMode: Text.Wrap }
            UiSwitch { objectName: "engineLock"; checked: settings.state.engine_version_locked; onToggled: settings.setSetting("engine_version_locked", checked) }
        }
        Flow {
            Layout.fillWidth: true; spacing: 8
            UiButton { visible: !!panel.s.pending; enabled: !panel.s.blocked; appearance: "primary"; text: panel.m["engine.restart"]; onClicked: engines.requestRestart() }
            UiButton { visible: !!panel.s.pending; text: panel.m["common.later"]; onClicked: panel.close() }
            UiButton { visible: !panel.s.pending; objectName: "engineBuiltin"; text: panel.m["engine.restore"]; enabled: !panel.s.busy && !panel.s.pending && panel.s.origin !== "builtin"; onClicked: engines.choose("builtin", true) }
            UiButton { visible: !panel.s.pending; objectName: "engineRollback"; text: panel.m["engine.rollback"]; enabled: !panel.s.busy && !panel.s.pending && !!panel.s.previous; onClicked: engines.choose(panel.s.previous, true) }
        }
    }
}
