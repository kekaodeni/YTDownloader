import QtQuick
import QtQuick.Layouts

SettingCard {
    id: card
    objectName: "coverSupportCard"
    readonly property var s: coverSupport.state
    readonly property var m: i18n.messages
    readonly property bool selected: shell.state.page === 3 && settings.state.category === 5
    readonly property bool ready: s.status === "active"
    readonly property bool canSet: ["active", "missing", "inactive"].indexOf(s.status) >= 0
    onSelectedChanged: if (selected) coverSupport.refresh()
    Component.onCompleted: if (selected) coverSupport.refresh()

    SettingHeader {
        title: card.m["cover.explorer_support"]
        iconName: "folder"
        subtitle: "Icaros" + (card.s.version ? " " + card.s.version : "") + "   ·   MKV"
        statusText: card.s.status === "blocked" ? card.m["cover.blocked_title"]
                  : card.m["support." + card.s.status] || ""
        UiButton {
            objectName: "coverSupportCheck"
            text: card.s.busy && !card.s.action ? card.m["common.cancel"] : card.m["support.check"]
            enabled: !card.s.busy || (card.s.cancellable && !card.s.action)
            onClicked: card.s.busy ? coverSupport.cancel() : coverSupport.check()
        }
        UiButton {
            objectName: "coverSupportSetup"
            visible: card.canSet
            text: card.m[card.s.status === "missing" ? "support.install" : "support.repair"]
            appearance: card.ready ? "normal" : "primary"
            enabled: !card.s.busy
            onClicked: coverSupport.open("setup")
        }
    }
    Rectangle { Layout.fillWidth: true; implicitHeight: 1; Layout.topMargin: 5; color: theme.state.stroke }
    RowLayout {
        Layout.fillWidth: true; spacing: 12
        UiText {
            objectName: "coverSupportFeedback"
            Layout.fillWidth: true; Layout.minimumWidth: 0
            role: "Secondary"; wrapMode: Text.Wrap
            readonly property string result: card.s.busy ? card.s.step : card.s.outcome
            text: card.s.status === "blocked" ? card.m["cover.blocked_detail"]
                : card.m["support." + (result || "summary")] || ""
            color: result === "verified" ? theme.state.success : theme.state.secondary
        }
        UiButton {
            objectName: "coverSupportRestore"
            visible: card.s.canRestore; enabled: !card.s.busy
            appearance: "quiet"; text: card.m["support.restore"]
            onClicked: coverSupport.open("restore")
        }
    }
}
