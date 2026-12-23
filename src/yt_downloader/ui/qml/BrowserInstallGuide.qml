import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: guide
    required property var session
    property bool detailsOpen: false
    signal changingDetails()
    readonly property string browser: session.state.browser
    readonly property var info: browserCompanion.state.rows[["chrome", "edge", "firefox"].indexOf(browser)]
    Layout.fillWidth: true
    spacing: 0

    component Step: RowLayout {
        id: step
        required property int number
        required property string heading
        required property string instructions
        property string instructionName: ""
        default property alias extras: contents.data
        Layout.fillWidth: true
        spacing: 14
        // The line connects adjacent steps without adding a border per section.
        Item {
            Layout.preferredWidth: 30; Layout.fillHeight: true
            Rectangle {
                visible: step.number !== 3
                x: 14; y: 34; height: Math.max(0, parent.height - 38); width: 1
                color: theme.state.stroke
            }
            Rectangle {
                width: 30; height: 30; radius: 15; color: theme.state.selection
                UiText { anchors.centerIn: parent; text: step.number; role: "CardTitle"; color: theme.state.accent }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.bottomMargin: 18
            spacing: 4
            UiText {
                Layout.fillWidth: true; Layout.minimumHeight: 30
                role: "CardTitle"; text: step.heading.replace(/^[1-3] · /, "")
                wrapMode: Text.Wrap
            }
            UiText {
                objectName: step.instructionName
                Layout.fillWidth: true; text: step.instructions; wrapMode: Text.Wrap
                color: theme.state.secondary; lineHeight: 1.22
            }
            ColumnLayout {
                id: contents
                Layout.fillWidth: true; Layout.minimumWidth: 0
                visible: children.length > 0
                spacing: 6
            }
        }
    }
    Step {
        objectName: "guideStepConnection"
        number: 1; heading: i18n.messages["browser.step_connection"]
        instructions: i18n.messages["browser.guide_connect"]
    }
    Step {
        objectName: "guideStepInstall"
        number: 2; heading: i18n.messages["browser.step_install"]
        instructionName: "guide-browser-instructions"
        instructions: i18n.messages["browser.install_" + guide.browser]
        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: 6
            spacing: 8
            UiGlyph { name: "folder"; size: 16 }
            UiText {
                Layout.fillWidth: true; role: "Secondary"
                text: i18n.messages["browser.portable_path"]; wrapMode: Text.Wrap
            }
        }
        UiPathDisplay {
            path: guide.info.folderPath; label: i18n.messages["browser.portable_path"]
            fieldName: "guideExtensionPath"; copyName: "guideCopyPath"; showIcon: false
        }
    }
    Step {
        objectName: "guideStepSend"
        number: 3; heading: i18n.messages["browser.step_send"]
        instructions: i18n.messages["browser.send_help"]
    }
    UiDisclosure {
        objectName: "guideMore"; Layout.fillWidth: true
        iconName: "info"; label: i18n.messages["browser.guide_more"]
        expanded: guide.detailsOpen
        onClicked: { guide.changingDetails(); guide.detailsOpen = !guide.detailsOpen }
    }
    SettingCard {
        objectName: "guideDetails"
        Layout.fillWidth: true; Layout.topMargin: 8; expanded: guide.detailsOpen
        UiText { Layout.fillWidth: true; text: i18n.messages["browser.guide_native"]; wrapMode: Text.Wrap; color: theme.state.secondary }
        UiText { Layout.fillWidth: true; text: i18n.messages["browser.guide_troubleshoot"]; wrapMode: Text.Wrap }
        UiText { objectName: "guideLastLine"; Layout.fillWidth: true; text: i18n.messages["browser.guide_movement"]; wrapMode: Text.Wrap }
    }
}
