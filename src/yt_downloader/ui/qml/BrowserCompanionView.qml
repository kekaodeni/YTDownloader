import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    color: theme.state.canvas
    objectName: "browserCompanionPanel"
    readonly property string selectedBrowser: browserCompanion.state.activeBrowser
    onSelectedBrowserChanged: scroll.contentY = scroll.originY
    readonly property var browsers: ["chrome", "edge", "firefox"]
    component Divider: Rectangle {
        Layout.fillWidth: true; Layout.topMargin: 8; Layout.bottomMargin: 8
        implicitHeight: 1; color: theme.state.stroke
    }
    component StepHeader: SettingHeader {
        required property string heading
        property bool complete: false
        labelSpace: 208
        title: heading.replace(/^[1-3] · /, "")
        statusText: complete ? i18n.messages["browser.step_done"] : ""
    }
    UiScroll {
        id: scroll
        objectName: "browserCompanionScroll"
        anchors.fill: parent
        contentHeight: paddedHeight(body.implicitHeight)
        ColumnLayout {
            id: body
            width: Math.min(980, scroll.width - scroll.contentInsetRight)
            x: Math.max(0, (scroll.width - scroll.contentInsetRight - width) / 2)
            spacing: 14
            GridLayout {
                Layout.fillWidth: true; columns: body.width >= 600 ? 2 : 1
                columnSpacing: 20; rowSpacing: 10
                BrowserTabs {
                    Layout.preferredWidth: Math.min(body.width, implicitWidth)
                    buttonPrefix: "browser-select-"
                    currentBrowser: root.selectedBrowser
                    onChosen: browser => browserCompanion.selectBrowser(browser)
                }
                Repeater {
                    model: root.browsers
                    delegate: UiText {
                        required property int index
                        readonly property var info: browserCompanion.state.rows[index]
                        objectName: "browser-status-" + info.browser
                        Layout.minimumWidth: 0
                        Layout.maximumWidth: body.width >= 600 ? body.width - 410 : body.width
                        Layout.alignment: (body.width >= 600 ? Qt.AlignRight : Qt.AlignLeft) | Qt.AlignVCenter
                        visible: root.selectedBrowser === info.browser && info.statusKey !== "browser.reload_required"
                        text: i18n.messages[info.statusKey]; role: "Secondary"; wrapMode: Text.Wrap
                        color: info.connected ? theme.state.success : theme.state.secondary
                        leftPadding: 15
                        Rectangle {
                            anchors.verticalCenter: parent.verticalCenter
                            width: 7; height: 7; radius: 4
                            color: info.connected ? theme.state.success : info.noticeError ? theme.state.danger
                                 : info.hostReady ? theme.state.accent : theme.state.muted
                        }
                    }
                }
            }
            Repeater {
                model: root.browsers
                delegate: ColumnLayout {
                    id: card
                    required property int index
                    readonly property var info: browserCompanion.state.rows[index]
                    readonly property real indent: body.width >= 540 ? 42 : 0
                    // One command column sized to the widest translated label.
                    readonly property real commandWidth: Math.ceil(Math.max(72,
                        configure.implicitContentWidth, testConnection.implicitContentWidth)) + 28
                    Layout.fillWidth: true
                    visible: root.selectedBrowser === info.browser
                    spacing: 12
                    SettingCard {
                        Layout.fillWidth: true
                        StepHeader {
                            step: 1; heading: i18n.messages["browser.step_connection"]
                            subtitle: i18n.messages["browser.description"]
                            complete: card.info.hostReady
                            UiButton {
                                id: configure
                                objectName: "browser-install-" + card.info.browser
                                implicitWidth: card.commandWidth
                                text: i18n.messages[card.info.configured ? "browser.install" : "browser.start"]
                                appearance: card.info.configured ? "normal" : "primary"
                                enabled: !card.info.busy
                                onClicked: browserCompanion.perform(card.info.browser, "install")
                            }
                        }
                        BrowserOperationNotice { Layout.fillWidth: true; Layout.leftMargin: card.indent; info: card.info; areas: ["install", "copy_build"] }
                        UiText {
                            Layout.fillWidth: true; Layout.leftMargin: card.indent
                            visible: !card.info.bridgeExists
                            text: i18n.messages[browserCompanion.state.sourceEnvironment ? "browser.source_help" : "browser.frozen_help"]
                            wrapMode: Text.Wrap; color: theme.state.secondary; role: "Caption"
                        }
                        UiButton {
                            objectName: "browser-copy-build-" + card.info.browser
                            Layout.leftMargin: card.indent
                            visible: browserCompanion.state.sourceEnvironment && !card.info.bridgeExists
                            text: i18n.messages["browser.copy_build"]
                            enabled: !card.info.busy
                            onClicked: browserCompanion.perform(card.info.browser, "copy_build")
                        }
                        Divider {}
                        StepHeader {
                            step: 2; heading: i18n.messages["browser.step_install"]
                            subtitle: i18n.messages[card.info.browser === "firefox" ? "browser.quick_firefox" :
                                                   card.info.browser === "edge" ? "browser.quick_edge" : "browser.quick_chrome"]
                            complete: card.info.connected
                        }
                        GridLayout {
                            id: resources
                            Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.leftMargin: card.indent; Layout.topMargin: 6
                            readonly property bool compact: width < 510
                            columns: compact ? 1 : 2
                            columnSpacing: 16; rowSpacing: compact ? 6 : 10
                            UiText {
                                Layout.maximumWidth: resources.width * (resources.compact ? 1 : .28)
                                text: i18n.messages["browser.install_page"]; wrapMode: Text.Wrap
                            }
                            UiPathDisplay {
                                objectName: "browser-address-strip-" + card.info.browser
                                fieldName: "browser-address-" + card.info.browser
                                glyph: "link"; path: card.info.installAddress
                                label: i18n.messages["browser.install_page"]
                                copyHint: i18n.messages["browser.copy_address"]
                                copyName: "browser-copy-address-" + card.info.browser
                            }
                            UiText {
                                Layout.maximumWidth: resources.width * (resources.compact ? 1 : .28)
                                Layout.topMargin: resources.compact ? 8 : 0
                                text: i18n.messages["browser.portable_path"]; wrapMode: Text.Wrap
                            }
                            UiPathDisplay {
                                objectName: "browser-folder-strip-" + card.info.browser
                                path: card.info.folderPath; label: i18n.messages["browser.portable_path"]
                                copyName: "browser-copy-folder-" + card.info.browser
                                openName: "browser-folder-" + card.info.browser
                                openLabel: i18n.messages["browser.folder"]
                                canOpen: !card.info.busy
                                onOpenRequested: browserCompanion.perform(card.info.browser, "folder")
                            }
                        }
                        Rectangle {
                            Layout.fillWidth: true; Layout.leftMargin: card.indent; Layout.topMargin: 4
                            visible: card.info.extensionReload
                            implicitHeight: reload.implicitHeight + 20
                            color: Qt.alpha(theme.state.accent, .07); radius: 6
                            SettingHeader {
                                id: reload
                                anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                anchors.leftMargin: 12; anchors.rightMargin: 12
                                title: i18n.messages["browser.reload_required"]; titleRole: "Secondary"
                                UiButton {
                                    objectName: "browser-confirm-reload-" + card.info.browser
                                    visible: card.info.configured; text: i18n.messages["browser.reload_confirm"]
                                    enabled: !card.info.busy
                                    onClicked: browserCompanion.perform(card.info.browser, "confirm_reload")
                                }
                            }
                        }
                        BrowserOperationNotice { Layout.fillWidth: true; Layout.leftMargin: card.indent; info: card.info; areas: ["folder", "copy_address", "confirm_reload"] }
                        Divider {}
                        StepHeader {
                            step: 3; heading: i18n.messages["browser.step_send"]
                            subtitle: i18n.messages["browser.quick_verify"]
                            complete: card.info.connected
                            UiButton {
                                id: testConnection
                                objectName: "browser-test-" + card.info.browser
                                implicitWidth: card.commandWidth
                                text: i18n.messages["browser.test"]
                                enabled: !card.info.busy
                                onClicked: browserCompanion.perform(card.info.browser, "test")
                            }
                        }
                        BrowserOperationNotice { Layout.fillWidth: true; Layout.leftMargin: card.indent; info: card.info; areas: ["test"] }
                    }
                    UiDisclosure {
                        objectName: "browser-advanced-" + card.info.browser
                        Layout.fillWidth: true
                        label: i18n.messages["browser.advanced"]
                        expanded: card.info.advanced
                        onClicked: browserCompanion.toggleAdvanced(card.info.browser)
                    }
                    SettingCard {
                        Layout.fillWidth: true
                        expanded: card.info.advanced
                        UiText { Layout.fillWidth: true; text: i18n.messages["browser.identity"]; role: "Caption"; wrapMode: Text.Wrap }
                        UiField { Layout.fillWidth: true; objectName: "browser-id-" + card.info.browser; text: card.info.extensionId; enabled: !card.info.busy; Accessible.name: i18n.messages["browser.identity"]; onTextEdited: browserCompanion.setIdentity(card.info.browser, text) }
                        Flow {
                            Layout.fillWidth: true; spacing: 10
                            UiButton { objectName: "browser-repair-" + card.info.browser; text: i18n.messages["browser.repair"]; enabled: !card.info.busy; onClicked: browserCompanion.perform(card.info.browser, "repair") }
                            UiDeleteButton { objectName: "browser-remove-" + card.info.browser; text: i18n.messages["browser.remove"]; enabled: !card.info.busy; onClicked: browserCompanion.perform(card.info.browser, "remove") }
                        }
                        BrowserOperationNotice { Layout.fillWidth: true; info: card.info; areas: ["repair", "remove"] }
                        UiText { Layout.fillWidth: true; visible: card.info.extensionReload && card.info.previousFolderPath.length > 0; text: i18n.messages["browser.legacy_path"]; role: "Secondary"; wrapMode: Text.Wrap }
                        UiPathDisplay { visible: card.info.extensionReload && card.info.previousFolderPath.length > 0; path: card.info.previousFolderPath; label: i18n.messages["browser.legacy_path"] }
                        UiText { Layout.fillWidth: true; visible: card.info.bridgePath.length > 0; text: i18n.messages["browser.bridge_path"]; role: "Secondary"; wrapMode: Text.Wrap }
                        UiPathDisplay { visible: card.info.bridgePath.length > 0; path: card.info.bridgePath; label: i18n.messages["browser.bridge_path"] }
                        UiText { Layout.fillWidth: true; visible: card.info.manifestPath.length > 0; text: i18n.messages["browser.manifest_path"]; role: "Secondary"; wrapMode: Text.Wrap }
                        UiPathDisplay { visible: card.info.manifestPath.length > 0; path: card.info.manifestPath; label: i18n.messages["browser.manifest_path"] }
                        UiText { Layout.fillWidth: true; visible: card.info.folderPath.length > 0; text: i18n.messages["browser.folder_path"]; role: "Secondary"; wrapMode: Text.Wrap }
                        UiPathDisplay { visible: card.info.folderPath.length > 0; path: card.info.folderPath; label: i18n.messages["browser.folder_path"] }
                    }
                }
            }
        }
    }
}
