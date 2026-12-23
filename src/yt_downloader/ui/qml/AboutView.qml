import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: about
    readonly property bool failed: shell.state.updateIssue.length > 0
    objectName: "aboutPage"
    spacing: 16
    SettingCard {
        Layout.fillWidth: true
        SettingHeader {
            Layout.topMargin: 4; Layout.bottomMargin: 8
            appLogo: true
            title: "YT Downloader"
            titleRole: "SectionTitle"
            subtitle: i18n.messages["about.version"].replace("{version}", shell.state.version)
            statusText: about.failed ? "" : shell.state.updateStatus
            UiButton {
                objectName: "aboutUpdateAction"
                text: shell.state.updateChecking ? i18n.messages["update.checking"]
                    : about.failed ? i18n.messages["action.retry"] : shell.state.updateAction
                icon.source: about.failed ? assetsBase + "icons/retry_regular.svg" : ""
                icon.width: 16; icon.height: 16
                implicitWidth: Math.max(100, implicitContentWidth + leftPadding + rightPadding)
                enabled: !shell.state.updateChecking
                appearance: "primary"
                onClicked: shell.updateAction()
            }
        }
        UpdateCheckNotice { Layout.fillWidth: true }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 3
            color: "transparent"
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 1; color: theme.state.stroke }
            UiFlowLine { anchors.fill: parent; busy: shell.state.updateChecking }
        }
        SettingRow {
            Layout.fillWidth: true; label: i18n.messages["settings.auto_updates"]; controlWidth: 40
            UiSwitch {
                objectName: "autoCheckUpdates"
                Accessible.name: i18n.messages["settings.auto_updates"]
                checked: settings.state.auto_check_updates
                onToggled: settings.setSetting("auto_check_updates", checked)
            }
        }
    }
    SettingCard {
        Layout.fillWidth: true
        SettingHeader {
            title: i18n.messages["about.description"]; titleRole: "Body"
            UiButton {
                objectName: "aboutProject"
                text: i18n.messages["about.project"]; spacing: 10
                icon.source: assetsBase + "icons/link_regular.svg"
                onClicked: shell.openProject()
            }
        }
        UiText {
            Layout.fillWidth: true; visible: text.length > 0
            text: shell.state.projectError; role: "Caption"; color: theme.state.danger; wrapMode: Text.WrapAnywhere
        }
        UiButton {
            visible: shell.state.projectError.length > 0
            text: i18n.messages["about.copy_address"]; onClicked: shell.copyProject()
        }
        Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; Layout.bottomMargin: 6; implicitHeight: 1; color: theme.state.stroke }
        UiText {
            Layout.fillWidth: true; text: i18n.messages["about.disclaimer"]
            role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
        }
    }
}
