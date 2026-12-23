import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: root
    objectName: "settingsPage"
    property int category: settings.state.category
    readonly property var categories: [
        {key: "settings.appearance", icon: "image"},
        {key: "settings.download_defaults", icon: "preferences"},
        {key: "settings.account_cookie", icon: "account"},
        {key: "settings.network", icon: "link"},
        {key: "settings.about_updates", icon: "retry"},
        {key: "settings.tools", icon: "terminal"}
    ]
    readonly property var activeScroll: [scroll3, scroll0, scroll1, scroll2, scroll4, scroll5][category]
    // Keep the category rule aligned with the centred settings cards on wide screens.
    readonly property real columnWidth: Math.min(980, scroll0.width - scroll0.contentInsetRight)
    readonly property real columnInset: (scroll0.width - scroll0.contentInsetRight - columnWidth) / 2
    function selectCategory(index) { settings.selectCategory(index) }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: root.width < 620 ? 20 : 32
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 40
            Layout.leftMargin: root.columnInset
            Layout.rightMargin: root.columnInset + scroll0.contentInsetRight
            spacing: 12
            UiText { text: i18n.messages["nav.settings"]; role: "PageTitle" }
            UiText {
                objectName: "saveFeedback"
                Layout.fillWidth: true
                text: i18n.sourceText(settings.state.saveText)
                horizontalAlignment: Text.AlignRight
                role: "Caption"
                color: settings.state.saveFailed ? theme.state.danger : theme.state.secondary
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
                opacity: settings.state.saveVisible ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: motion.fast } }
            }
            UiButton {
                visible: settings.state.saveVisible && settings.state.saveFailed
                text: i18n.messages["action.retry"]
                onClicked: settings.save()
            }
        }
        SectionTabs {
            objectName: "settingsNavigation"; itemPrefix: "settingsNav-"
            Layout.fillWidth: true
            Layout.leftMargin: root.columnInset
            Layout.rightMargin: root.columnInset + scroll0.contentInsetRight
            model: root.categories; currentIndex: root.category
            KeyNavigation.tab: root.activeScroll
            Keys.onReturnPressed: root.activeScroll.forceActiveFocus()
            onActivated: function(index) { root.selectCategory(index) }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: root.width < 620 ? 14 : 24
            Item { Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                UiCategoryHost {
                    objectName: "settingsHost-1"
                    anchors.fill: parent; index: 1; selectedIndex: root.category; current: root.category === 1
                    UiScroll {
                        id: scroll0
                        objectName: root.category === 1 ? "settingsScroll" : "settingsScroll-1"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: body0.implicitHeight
                        ColumnLayout {
                            id: body0
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            UiText { Layout.fillWidth: true; text: i18n.messages[root.categories[1].key]; role: "SectionTitle"; wrapMode: Text.Wrap }
                            ColumnLayout {
                                id: downloads
                                objectName: "settingsCategory-1"
                                Layout.fillWidth: true; spacing: 16
                                SettingCard {
                                    Layout.fillWidth: true; verticalPadding: 10; spacing: 0
                                    SettingRow {
                                        objectName: "defaultProfileRow"
                                        Layout.fillWidth: true; Layout.minimumHeight: 60
                                        label: i18n.messages["settings.default_profile"]
                                        description: i18n.messages["settings.profile_explainer"]
                                        symbol: "preferences"; separator: true
                                        UiCombo {
                                            objectName: "defaultDownloadProfile"; Layout.fillWidth: true
                                            accessibleName: i18n.messages["settings.default_profile"]
                                            model: settings.state.profileOptions.map(profile => profile.name)
                                            currentIndex: Math.max(0, settings.state.profileOptions.findIndex(profile => profile.id === settings.state.defaultProfileId))
                                            onActivated: settings.setDefaultProfile(settings.state.profileOptions[currentIndex].id)
                                        }
                                    }
                                    SettingRow {
                                        Layout.fillWidth: true; symbol: "folder"
                                        label: i18n.messages["settings.default_folder"]
                                        controlWidth: Math.max(320, width * .62)
                                        UiPathField {
                                            objectName: "defaultDirectory"; Layout.fillWidth: true; Layout.minimumWidth: 0
                                            text: settings.state.download_directory
                                            Accessible.name: i18n.messages["settings.default_folder"]
                                            onTextChanged: if (text !== settings.state.download_directory) settings.setSetting("download_directory", text)
                                        }
                                        UiButton {
                                            implicitHeight: 40; text: i18n.messages["common.browse"]
                                            onClicked: settings.browse_requested("download_directory")
                                        }
                                    }
                                }
                                ProfileList { cookie: false }
                                SettingCard {
                                    Layout.fillWidth: true; verticalPadding: 12
                                    SettingHeader { iconName: "arrow_download"; title: i18n.messages["settings.tasks"] }
                                    GridLayout {
                                        Layout.fillWidth: true; Layout.topMargin: 4; Layout.bottomMargin: 6
                                        columns: width >= 610 ? 2 : 1
                                        columnSpacing: 24; rowSpacing: 12
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 8
                                            UiText { Layout.fillWidth: true; text: i18n.messages["settings.concurrent_tasks"]; wrapMode: Text.Wrap }
                                            UiCombo {
                                                Layout.fillWidth: true; accessibleName: i18n.messages["settings.concurrent_tasks"]
                                                model: ["1", i18n.messages["settings.concurrent_default"], "3", "4"]
                                                currentIndex: settings.state.max_concurrent_downloads - 1
                                                onActivated: settings.setSetting("max_concurrent_downloads", currentIndex + 1)
                                            }
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 8
                                            UiText { Layout.fillWidth: true; text: i18n.messages["settings.fragment_count"]; wrapMode: Text.Wrap }
                                            UiCombo {
                                                Layout.fillWidth: true; accessibleName: i18n.messages["settings.fragment_count"]
                                                model: [i18n.messages["settings.fragments_auto"], "1", "2", "4", "8"]
                                                readonly property var values: [0,1,2,4,8]
                                                currentIndex: Math.max(0, values.indexOf(settings.state.concurrent_fragments))
                                                onActivated: settings.setSetting("concurrent_fragments", values[currentIndex])
                                            }
                                        }
                                    }
                                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: theme.state.stroke }
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 0
                                        SettingRow {
                                            Layout.fillWidth: true; controlWidth: 40; separator: true
                                            label: i18n.messages["archive.prevent"]; description: i18n.messages["archive.description"]
                                            UiSwitch {
                                                objectName: "preventDuplicateDownloads"
                                                Accessible.name: i18n.messages["archive.prevent"]
                                                checked: settings.state.prevent_duplicate_downloads
                                                onToggled: settings.setSetting("prevent_duplicate_downloads", checked)
                                            }
                                        }
                                        SettingRow {
                                            Layout.fillWidth: true; controlWidth: 40; separator: true
                                            label: i18n.messages["notification.settings"]; description: i18n.messages["notification.enable"]
                                            UiSwitch {
                                                objectName: "systemNotifications"; Accessible.name: i18n.messages["notification.enable"]
                                                checked: settings.state.system_notifications
                                                onToggled: settings.setSetting("system_notifications", checked)
                                            }
                                        }
                                    }
                                    SettingHeader {
                                        Layout.topMargin: 4
                                        title: i18n.messages["archive.title"]; titleRole: "Body"
                                        subtitle: settings.state.archiveAvailable ? i18n.messages["archive.count"].replace("{count}", settings.state.archiveCount) : i18n.messages["archive.unavailable"]
                                        UiDeleteButton {
                                            id: clearArchive; objectName: "clearDownloadArchive"; width: Math.min(implicitWidth, parent.width)
                                            text: i18n.messages["archive.clear"]; implicitHeight: Math.max(38, implicitContentHeight + 16)
                                            contentItem: RowLayout {
                                                spacing: 8
                                                UiGlyph { name: "delete"; size: 17; tint: clearArchive.palette.buttonText }
                                                UiText {
                                                    Layout.fillWidth: true; Layout.minimumWidth: 0; text: clearArchive.text
                                                    wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; color: clearArchive.palette.buttonText
                                                }
                                            }
                                            enabled: settings.state.archiveAvailable && settings.state.archiveCount > 0
                                            onClicked: settings.clear_archive_requested()
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                UiCategoryHost {
                    objectName: "settingsHost-2"
                    anchors.fill: parent; index: 2; selectedIndex: root.category; current: root.category === 2
                    UiScroll {
                        id: scroll1
                        objectName: root.category === 2 ? "settingsScroll" : "settingsScroll-2"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: paddedHeight(body1.implicitHeight)
                        Keys.onEscapePressed: function(event) {
                            event.accepted = privacyHelp.checked
                            if (event.accepted) {
                                privacyHelp.checked = false
                                wheelController.stop()
                                contentY = originY
                                privacyHelp.forceActiveFocus(Qt.ShortcutFocusReason)
                            }
                        }
                        ColumnLayout {
                            id: body1
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            ColumnLayout {
                                objectName: "settingsCategory-2"
                                Layout.fillWidth: true; spacing: 16
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: 4
                                    SettingHeader {
                                        title: i18n.messages[root.categories[2].key]; titleRole: "SectionTitle"; labelSpace: 174
                                        UiHelpButton {
                                            id: privacyHelp
                                            objectName: "cookiePrivacyHelp"
                                            icon.source: assetsBase + "icons/shield_regular.svg"
                                            text: i18n.messages["settings.privacy_help"]
                                            Accessible.description: i18n.messages["settings.cookie_privacy"]
                                            checkable: true
                                            rightPadding: 34
                                            Image {
                                                anchors.right: parent.right; anchors.rightMargin: 10
                                                anchors.verticalCenter: parent.verticalCenter
                                                source: assetsBase + (theme.state.dark ? "icons/chevron_down_dark.svg" : "icons/chevron_down_light.svg")
                                                sourceSize: Qt.size(18, 18)
                                                rotation: privacyDetails.reveal * 180
                                            }
                                        }
                                    }
                                    UiText {
                                        Layout.fillWidth: true; text: i18n.messages["settings.cookie_explainer"]
                                        role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: 0
                                    CookiePrivacyDetails { id: privacyDetails; expanded: privacyHelp.checked }
                                    ProfileList { cookie: true }
                                }
                                UiText {
                                    objectName: "cookieFeedback"; Layout.fillWidth: true; visible: text.length > 0
                                    text: i18n.sourceText(cookies.state.message); role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                                }
                                UiButton {
                                    text: i18n.messages["settings.return_reparse"]; visible: cookies.state.authRequired
                                    onClicked: { shell._select_page(0); download.requestParse() }
                                }
                            }
                        }
                    }
                }
                UiCategoryHost {
                    objectName: "settingsHost-3"
                    anchors.fill: parent; index: 3; selectedIndex: root.category; current: root.category === 3
                    UiScroll {
                        id: scroll2
                        objectName: root.category === 3 ? "settingsScroll" : "settingsScroll-3"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: paddedHeight(body2.implicitHeight)
                        ColumnLayout {
                            id: body2
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            UiText { Layout.fillWidth: true; text: i18n.messages[root.categories[3].key]; role: "SectionTitle"; wrapMode: Text.Wrap }
                            ColumnLayout { objectName: "settingsCategory-3"; Layout.fillWidth: true; spacing: 16
                                SettingCard { Layout.fillWidth: true; title: i18n.messages["settings.network_connection"]
                                    SettingRow { Layout.fillWidth: true; label: i18n.messages["settings.proxy_mode"]
                                        UiCombo { objectName: "proxyMode"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.proxy_mode"]; model: [i18n.messages["settings.proxy_system"], i18n.messages["settings.proxy_direct"], i18n.messages["settings.proxy_custom"]]; property var values: ["system", "direct", "custom"]; currentIndex: Math.max(0, values.indexOf(settings.state.proxy_mode)); onActivated: settings.setSetting("proxy_mode", values[currentIndex]) }
                                    }
                                    ColumnLayout { Layout.fillWidth: true; visible: settings.state.proxy_mode === "custom"; spacing: 8
                                        UiText { Layout.fillWidth: true; text: i18n.messages["settings.proxy_address"]; wrapMode: Text.Wrap }
                                        UiField { objectName: "proxyInput"; Layout.fillWidth: true; text: settings.state.custom_proxy_url; placeholderText: i18n.messages["settings.proxy_placeholder"]; Accessible.name: i18n.messages["settings.proxy_address"]; onTextChanged: if (text !== settings.state.custom_proxy_url) settings.setSetting("custom_proxy_url", text) }
                                        UiText { Layout.fillWidth: true; text: i18n.messages["settings.proxy_description"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                                    }
                                    UiButton { objectName: "testNetwork"; text: settings.state.networkBusy ? i18n.messages["settings.testing"] : i18n.messages["settings.test_connection"]; enabled: !settings.state.networkBusy; onClicked: settings.testNetwork() }
                                    UiText { objectName: "networkFeedback"; Layout.fillWidth: true; visible: text.length > 0; text: i18n.sourceText(settings.state.networkText); color: settings.state.networkSuccess ? theme.state.success : theme.state.secondary; role: "Caption"; wrapMode: Text.Wrap }
                                }
                            }
                        }
                    }
                }
                UiCategoryHost {
                    objectName: "settingsHost-0"
                    anchors.fill: parent; index: 0; selectedIndex: root.category; current: root.category === 0
                    UiScroll {
                        id: scroll3
                        objectName: root.category === 0 ? "settingsScroll" : "settingsScroll-0"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: paddedHeight(body3.implicitHeight)
                        ColumnLayout {
                            id: body3
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            UiText { Layout.fillWidth: true; text: i18n.messages[root.categories[0].key]; role: "SectionTitle"; wrapMode: Text.Wrap }
                            ColumnLayout { objectName: "settingsCategory-0"; Layout.fillWidth: true; spacing: 16
                                SettingCard { Layout.fillWidth: true
                                    SettingRow { objectName: "languageField"; Layout.fillWidth: true; label: i18n.messages["settings.language"]; separator: true
                                        UiLanguageCombo { objectName: "languageCombo"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.language"] }
                                    }
                                    SettingRow { Layout.fillWidth: true; label: i18n.messages["settings.theme"]; separator: true
                                        controlWidth: width > 640 ? 384 : 240
                                        ThemePreview { visible: parent.width >= 380; Layout.rightMargin: 8 }
                                        UiCombo { objectName: "themeCombo"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.theme"]; model: [i18n.messages["settings.theme_system"], i18n.messages["settings.theme_light"], i18n.messages["settings.theme_dark"]]; property var values: ["system", "light", "dark"]; currentIndex: Math.max(0, values.indexOf(settings.state.theme)); onActivated: settings.setSetting("theme", values[currentIndex]) }
                                    }
                                    SettingRow { Layout.fillWidth: true; label: i18n.messages["settings.reduce_motion"]; controlWidth: 40
                                        UiSwitch { objectName: "reduceMotion"; text: ""; Accessible.name: i18n.messages["settings.reduce_motion"]; checked: settings.state.reduce_motion; onToggled: settings.setSetting("reduce_motion", checked) }
                                    }
                                }
                            }
                        }
                    }
                }
                UiCategoryHost {
                    objectName: "settingsHost-4"
                    anchors.fill: parent; index: 4; selectedIndex: root.category; current: root.category === 4
                    UiScroll {
                        id: scroll4
                        objectName: root.category === 4 ? "settingsScroll" : "settingsScroll-4"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: paddedHeight(body4.implicitHeight)
                        ColumnLayout {
                            id: body4
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            UiText { Layout.fillWidth: true; text: i18n.messages[root.categories[4].key]; role: "SectionTitle"; wrapMode: Text.Wrap }
                            ColumnLayout { objectName: "settingsCategory-4"; Layout.fillWidth: true; spacing: 16
                                AboutView { Layout.fillWidth: true }
                            }
                        }
                    }
                }
                UiCategoryHost {
                    objectName: "settingsHost-5"
                    anchors.fill: parent; index: 5; selectedIndex: root.category; current: root.category === 5
                    UiScroll {
                        id: scroll5
                        objectName: root.category === 5 ? "settingsScroll" : "settingsScroll-5"
                        anchors.fill: parent; activeFocusOnTab: true
                        contentHeight: paddedHeight(body5.implicitHeight)
                        ColumnLayout {
                            id: body5
                            width: root.columnWidth
                            x: root.columnInset; spacing: 16
                            UiText { Layout.fillWidth: true; text: i18n.messages[root.categories[5].key]; role: "SectionTitle"; wrapMode: Text.Wrap }
                            ColumnLayout { objectName: "settingsCategory-5"; Layout.fillWidth: true; spacing: 16
                                EngineCard { Layout.fillWidth: true }
                                SettingCard {
                                    Layout.fillWidth: true
                                    SettingHeader {
                                        iconName: "image"; title: "FFmpeg"
                                        subtitle: i18n.messages["engine.version"] + "  " + (settings.state.ffmpegVersion || i18n.messages["settings.ffmpeg_unavailable"])
                                        UiButton {
                                            objectName: "changeFfmpeg"
                                            text: i18n.messages["settings.ffmpeg_use_custom"]
                                            onClicked: settings.browse_requested("ffmpeg_directory")
                                        }
                                    }
                                    Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; implicitHeight: 1; color: theme.state.stroke }
                                    SettingHeader {
                                        Layout.topMargin: 6
                                        title: settings.state.ffmpeg_directory ? i18n.messages["settings.ffmpeg_custom"] : i18n.messages["settings.ffmpeg_builtin"]
                                        titleRole: "Body"
                                        UiButton {
                                            objectName: "restoreFfmpeg"; visible: settings.state.ffmpeg_directory.length > 0
                                            text: i18n.messages["settings.ffmpeg_restore_builtin"]
                                            onClicked: settings.setSetting("ffmpeg_directory", "")
                                        }
                                    }
                                    UiPathDisplay {
                                        fieldName: "ffmpegPath"; copyName: "copyFfmpegPath"
                                        visible: path.length > 0
                                        path: settings.state.ffmpegPath || ""
                                        label: "FFmpeg"
                                    }
                                }
                                CoverSupportCard { Layout.fillWidth: true }
                                SettingCard {
                                    Layout.fillWidth: true
                                    SettingHeader {
                                        iconName: "terminal"; title: i18n.messages["settings.diagnostics"]
                                        UiButton { objectName: "openLogs"; text: i18n.messages["settings.logs"]; onClicked: settings.open_logs_requested() }
                                        UiButton { objectName: "copySystemInfo"; text: i18n.messages["settings.copy_system"]; onClicked: settings.copy_system_info_requested() }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    Loader {
        // Construct the editor once, only when first requested.
        active: false
        sourceComponent: DownloadProfileEditor {}
        Connections {
            target: settings
            function onChanged() {
                if (settings.state.profileEditorOpen) editorLoader.active = true
            }
        }
        id: editorLoader
    }
}
