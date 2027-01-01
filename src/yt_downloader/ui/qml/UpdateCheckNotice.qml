import QtQuick
import QtQuick.Layouts

Rectangle {
    id: notice
    objectName: "updateCheckNotice"
    readonly property string issue: shell.state.updateIssue
    readonly property bool invalid: issue === "update.issue_invalid"
    readonly property color tone: invalid ? uiColors.danger : uiColors.dark ? "#F3BB69" : "#995400"
    property bool expanded: false
    property real reveal: issue ? 1 : 0
    onIssueChanged: {
        expanded = false
        copied.stop()
    }
    visible: reveal > 0
    enabled: !!issue
    clip: true
    opacity: reveal
    radius: 9
    color: Qt.tint(uiColors.elevated, Qt.alpha(tone, uiColors.dark ? 0.10 : 0.065))
    implicitHeight: (content.implicitHeight + 24) * reveal
    Behavior on reveal { NumberAnimation { duration: motion.standard; easing.type: motion.easing } }

    ColumnLayout {
        id: content
        x: 14; y: 12; width: parent.width - 28
        spacing: 8
        GridLayout {
            Layout.fillWidth: true
            columns: width >= toggle.implicitWidth + 320 ? 2 : 1
            rowSpacing: 4; columnSpacing: 14
            RowLayout {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                spacing: 10
                UiGlyph {
                    Layout.alignment: Qt.AlignTop
                    Layout.topMargin: 1
                    name: notice.invalid ? "shield" : "info"; tint: notice.tone; size: 19
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    spacing: 3
                    UiText {
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        text: i18n.messages["update.issue_title"]
                        role: "CardTitle"; wrapMode: Text.Wrap
                    }
                    UiText {
                        objectName: "updateIssueMessage"
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        text: notice.issue ? i18n.messages[notice.issue] : ""
                        color: uiColors.secondary; role: "Secondary"; wrapMode: Text.Wrap
                    }
                }
            }
            UiButton {
                id: toggle
                objectName: "updateIssueDetails"
                Layout.leftMargin: parent.columns === 1 ? 21 : 0
                implicitHeight: 32; leftPadding: 8; rightPadding: 8
                appearance: "quiet"
                text: notice.expanded ? i18n.messages["error.hide_details"] : i18n.messages["error.details"]
                palette.buttonText: uiColors.secondary
                contentItem: RowLayout {
                    spacing: 6
                    UiText { text: toggle.text; role: "Secondary"; color: toggle.palette.buttonText }
                    Image {
                        source: iconsBase + (uiColors.dark ? "chevron_down_dark.svg" : "chevron_down_light.svg")
                        sourceSize: Qt.size(14, 14)
                        rotation: notice.expanded ? 180 : 0
                        Behavior on rotation { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
                    }
                }
                onClicked: notice.expanded = !notice.expanded
            }
        }
        Rectangle {
            Layout.fillWidth: true
            property real progress: notice.expanded ? 1 : 0
            Behavior on progress { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
            visible: progress > 0
            enabled: notice.expanded
            opacity: progress
            clip: true
            radius: 6
            color: Qt.alpha(uiColors.elevated, 0.8)
            implicitHeight: (Math.max(32, diagnostic.implicitHeight) + 12) * progress
            RowLayout {
                x: 12; y: 6; width: parent.width - 18
                spacing: 10
                UiText {
                    id: diagnostic
                    objectName: "updateIssueDiagnostic"
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    role: "Caption"; color: uiColors.secondary
                    text: shell.state.updateDetails; wrapMode: Text.Wrap
                }
                UiButton {
                    objectName: "updateIssueCopy"
                    appearance: "quiet"; hint: i18n.messages["error.copy_report"]
                    implicitWidth: 32; implicitHeight: 32; leftPadding: 0; rightPadding: 0
                    icon.width: 16; icon.height: 16
                    icon.source: iconsBase + (copied.running ? "check_regular.svg" : "copy_regular.svg")
                    icon.color: copied.running ? uiColors.success : uiColors.secondary
                    onClicked: { shell.copyUpdateReport(); copied.restart() }
                    Timer { id: copied; interval: 1500 }
                }
            }
        }
    }
}
