import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

SettingCard {
    id: card
    objectName: "engineCard"
    readonly property var s: engines.state
    readonly property var m: i18n.messages
    function label(key) { return key === "builtin" ? m["engine.builtin"] : key }
    function status() {
        if (s.busy) {
            if (s.phase === "downloading") return m["update.downloading_status"] + "  " + s.percent + "%"
            if (s.phase === "checking") return m["update.checking"]
            return m["engine." + s.phase] || ""
        }
        if (s.error) return m["engine." + s.error] || m["update.failed_status"]
        if (s.pending) return m["engine.pending"] + "  ·  " + label(s.pending)
        if (s.available) return m["update.available"] + "  ·  " + s.available
        if (s.phase === "latest") return m["update.up_to_date"]
        return ""
    }
    SettingHeader {
        title: card.m["engine.title"]; iconName: "arrow_download"
        subtitle: card.m["engine.version"] + "  " + card.s.active + "   ·   "
                  + (card.s.origin === "builtin" ? card.m["engine.builtin"] : card.s.origin === "stable" ? "Stable" : "Nightly")
        UiButton {
            objectName: "engineManage"; text: card.m["engine.manage"]
            onClicked: { manager.active = true; manager.item.present(); engines.history() }
        }
        UiButton {
            objectName: "engineCheck"; text: card.m["update.action_check"]
            appearance: card.s.pending || card.s.available ? "normal" : "primary"
            enabled: !card.s.busy
            onClicked: engines.checkNow()
        }
        UiButton { visible: card.s.busy; text: card.m["common.cancel"]; onClicked: engines.cancel() }
        UiButton {
            visible: !card.s.busy && !!(card.s.pending || card.s.available)
            objectName: "engineApply"; appearance: "primary"
            enabled: !card.s.pending || !card.s.blocked
            text: card.s.pending ? card.m["engine.restart"] : card.m["update.download_install"]
            onClicked: card.s.pending ? engines.requestRestart() : engines.choose(card.s.available, false)
        }
    }
    UiProgress { Layout.fillWidth: true; visible: card.s.busy && card.s.phase === "downloading"; value: card.s.percent / 100; immediate: true }
    UiFlowLine { Layout.fillWidth: true; visible: busy; busy: card.s.busy && card.s.phase !== "downloading" }
    UiText {
        Layout.fillWidth: true; visible: text.length > 0; text: card.status()
        color: card.s.error ? theme.state.danger : theme.state.accent; wrapMode: Text.Wrap
    }
    Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; implicitHeight: 1; color: theme.state.stroke }
    SettingRow {
        Layout.fillWidth: true; label: card.m["engine.channel"]; separator: true; controlWidth: 280
        UiCombo {
            objectName: "engineChannel"; Layout.fillWidth: true; accessibleName: card.m["engine.channel"]
            enabled: !card.s.busy && !card.s.pending
            model: [card.m["engine.nightly"], card.m["engine.stable"]]
            currentIndex: settings.state.engine_channel === "stable" ? 1 : 0
            onActivated: engines.changeChannel(currentIndex === 1 ? "stable" : "nightly")
        }
    }
    SettingRow {
        Layout.fillWidth: true; label: card.m["settings.auto_updates"]; controlWidth: 40; separator: true
        description: settings.state.engine_version_locked ? card.m["engine.locked"] : card.m["engine.daily"]
        UiSwitch { objectName: "engineAuto"; Accessible.name: card.m["settings.auto_updates"]; checked: settings.state.engine_auto_check; enabled: !settings.state.engine_version_locked; onToggled: settings.setSetting("engine_auto_check", checked) }
    }
    SettingHeader {
        titleRole: "Secondary"
        title: card.s.pending && card.s.blocked ? card.m["engine.blocked"] :
               card.s.last ? card.m["update.last_check"].replace("{time}", card.s.last) : card.m["update.not_checked"]
        UiButton {
            text: card.m["engine.notes"]; appearance: "quiet"
            icon.source: assetsBase + "icons/link_regular.svg"; spacing: 10
            onClicked: Qt.openUrlExternally(settings.state.engine_channel === "stable" ? "https://github.com/yt-dlp/yt-dlp/releases" : "https://github.com/yt-dlp/yt-dlp-nightly-builds/releases")
        }
    }
    Loader { id: manager; active: false; sourceComponent: EngineManagerDialog {} }
    Connections { target: engines; function onConfirm() { confirmation.open() } }
    Dialog {
        id: confirmation
        onClosed: engines.decline()
        objectName: "engineConfirm"; modal: true; focus: true; parent: Overlay.overlay
        anchors.centerIn: parent; padding: 24; width: Math.min(460, parent ? parent.width - 40 : 460)
        height: contentItem.implicitHeight + 48
        background: Rectangle { color: theme.state.elevated; radius: 12; border.color: theme.state.stroke }
        Overlay.modal: UiDimmer {}
        opacity: 0; scale: motion.popupScale; enter: UiPopupEnter { duration: motion.dialog }
        exit: UiPopupExit {}
        contentItem: ColumnLayout {
            spacing: 14
            UiText { Layout.fillWidth: true; role: "SectionTitle"; text: card.m["engine.switch"]; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; text: card.s.active + "   →   " + card.label(card.s.target); wrapMode: Text.WrapAnywhere }
            UiText { Layout.fillWidth: true; visible: card.s.downgrade; text: card.m["engine.downgrade"]; color: theme.state.danger; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; text: card.m["engine.pending"]; color: theme.state.secondary; wrapMode: Text.Wrap }
            Flow {
                Layout.fillWidth: true; spacing: 8
                UiButton { objectName: "engineConfirmInstall"; appearance: "primary"; text: card.s.cached ? card.m["engine.switch"] : card.m["update.download_install"]; onClicked: { engines.apply(); confirmation.close() } }
                UiButton { text: card.m["common.cancel"]; onClicked: confirmation.close() }
            }
        }
    }
}
