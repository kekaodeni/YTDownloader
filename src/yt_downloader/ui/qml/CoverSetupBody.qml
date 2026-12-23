import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: panel
    readonly property var s: coverSupport.state
    readonly property var m: i18n.messages
    readonly property bool restoring: s.action === "restore"
    readonly property bool installing: s.action === "install"
    readonly property bool prompt: !s.busy && !s.outcome
    readonly property bool success: ["verified", "restored"].indexOf(s.outcome) >= 0
    spacing: 16
    UiText {
        Layout.fillWidth: true; wrapMode: Text.Wrap; lineHeight: 1.2
        text: panel.m[panel.restoring ? "support.undoDetail" : "support.summary"]
        color: theme.state.secondary
    }
    Rectangle {
        id: band
        Layout.fillWidth: true
        implicitHeight: detail.implicitHeight + 28
        radius: 10
        readonly property color tone: panel.prompt || panel.s.busy ? theme.state.accent
            : panel.success ? theme.state.success : theme.state.secondary
        color: Qt.alpha(tone, .075)
        UiGlyph { x: 14; y: 15; size: 18; tint: band.tone; name: panel.success ? "check" : panel.prompt ? "shield" : "info" }
        ColumnLayout {
            id: detail
            x: 44; y: 14; width: parent.width - 58; spacing: 6
            UiText {
                Layout.fillWidth: true; wrapMode: Text.Wrap; font.weight: Font.DemiBold
                text: "Icaros " + (panel.s.version || panel.s.packageVersion) + "   ·   MKV"
            }
            UiText {
                objectName: "supportDetail"; Layout.fillWidth: true; wrapMode: Text.Wrap
                role: "Secondary"; color: theme.state.secondary; lineHeight: 1.2
                text: panel.s.busy ? panel.m["support." + panel.s.step] + (panel.s.step === "download" ? "  " + panel.s.percent + "%" : "")
                    : panel.s.outcome === "blocked" ? panel.m["cover.blocked_title"]
                    : panel.s.outcome ? panel.m["support." + panel.s.outcome]
                    : panel.m[panel.restoring ? "support.kept" : panel.installing ? "support.consent" : "support.scope"]
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 4; radius: 2; color: theme.state.stroke
                visible: panel.s.busy && panel.s.step === "download"
                Rectangle {
                    height: parent.height; radius: 2; color: theme.state.accent
                    width: parent.width * panel.s.percent / 100
                    Behavior on width { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
                }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true; spacing: 8
        visible: panel.prompt && panel.installing
        UiText {
            Layout.fillWidth: true; wrapMode: Text.Wrap; role: "Caption"; color: theme.state.secondary
            text: panel.m["support.scope"]
        }
        UiButton {
            objectName: "supportLicense"; appearance: "quiet"
            text: panel.m["support.license"]; onClicked: coverSupport.license()
        }
    }
}
