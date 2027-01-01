import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQml.Models

ApplicationWindow {
    id: window
    objectName: "mainWindow"
    width: 1200; height: 800; minimumWidth: 500; minimumHeight: 560
    visible: false
    title: "YT Downloader"
    font.family: theme.fontFamily("Body", i18n.messages["nav.download"])
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    UiMetrics { id: uiSizes }
    UiColors { id: uiColors }
    // Apply the native control palette in one step. Assigning window roles
    // one by one sends separate palette changes through the entire scene.
    Palette { id: firstPalette }
    Palette { id: secondPalette }
    property bool firstActive: false
    function refreshPalette() {
        const next = firstActive ? secondPalette : firstPalette
        next.window = uiColors.canvas
        next.base = uiColors.surface
        next.text = uiColors.text
        next.windowText = uiColors.text
        next.buttonText = uiColors.text
        next.button = uiColors.surface
        next.highlight = uiColors.selection
        next.highlightedText = uiColors.text
        window.palette = next
        firstActive = !firstActive
    }
    Component.onCompleted: refreshPalette()
    Connections {
        target: theme
        function onTheme_changed(mode) { window.refreshPalette() }
    }
    property bool mica: false
    // A software surface composites against black when no alpha plane exists.
    readonly property bool translucentSidebar: mica && !uiColors.highContrast && !uiColors.dark && nav.GraphicsInfo.api !== GraphicsInfo.Software
    color: translucentSidebar ? "transparent" : uiColors.canvas
    onClosing: function(event) { themeTransition.commit(); if (!shell.state.allowClose) { event.accepted = false; shell.requestClose() } }
    readonly property bool compact: width < 900
    FileDialog { id: cookiePicker; objectName: "cookiePicker"; title: i18n.messages["cookie.picker_title"]; fileMode: FileDialog.OpenFile; nameFilters: [i18n.messages["cookie.file_filter"], i18n.messages["common.all_files_filter"]]; onAccepted: cookies.fileSelected(selectedFile.toString()) }
    RowLayout {
        id: workspace
        visible: !shell.state.recoveryVisible
        anchors.fill: parent; spacing: 0
        Rectangle {
            id: nav
            objectName: "navigationSidebar"
            Layout.preferredWidth: window.compact ? uiSizes.railWidth : uiSizes.navWidth
            Layout.fillHeight: true
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.alpha(uiColors.sidebar, window.translucentSidebar ? .89 : 1) }
                GradientStop { position: 1; color: Qt.alpha(uiColors.navEnd, window.translucentSidebar ? .94 : 1) }
            }
            Image {
                visible: !window.compact && nav.height > 520 && !uiColors.highContrast
                width: nav.width; height: width
                sourceSize.width: 480; sourceSize.height: 480
                y: nav.height - height - 96
                source: visible ? iconsBase + "tide.svg" : ""
                opacity: .17
                Accessible.ignored: true
            }
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; visible: uiColors.highContrast; color: uiColors.stroke }
            Row {
                id: branding
                anchors.left: parent.left; anchors.leftMargin: 20
                y: window.compact ? 20 : 29; spacing: 10
                Image { width: 32; height: 32; source: assetsBase + "app-icon.png"; sourceSize.width: 72; sourceSize.height: 72 }
                UiText { anchors.verticalCenter: parent.verticalCenter; text: "YT Downloader"; font.weight: Font.DemiBold; font.family: "Segoe UI"; font.pointSize: 12.75; font.letterSpacing: -.2; visible: !window.compact }
            }
            UiNavigation {
                id: navigation
                objectName: "mainNavigation"
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: branding.bottom
                anchors.leftMargin: window.compact ? 10 : 13; anchors.rightMargin: anchors.leftMargin; anchors.topMargin: window.compact ? 18 : 30
                compact: window.compact
                currentIndex: shell.state.page
                model: [{key:"nav.download", icon:"arrow_download", filled:true}, {key:"nav.history", icon:"history", filled:true}, {key:"nav.toolbox", icon:"folder", filled:true}]
                onActivated: function(index) { shell._select_page(index) }
            }
            Rectangle {
                x: window.compact ? 12 : 19; y: settingsButton.y - 15
                width: parent.width - 2 * x; height: 1
                color: uiColors.highContrast ? uiColors.stroke : Qt.alpha(uiColors.secondary, .09)
            }
            UiNavMarker {
                objectName: "settingsSelection"
                // A single navigation surface, with two independent hit areas.
                anchors.left: navigation.left; anchors.right: navigation.right
                anchors.top: settingsButton.top; anchors.bottom: settingsButton.bottom
                selected: settingsButton.selected
            }
            UiNavItem {
                id: settingsButton
                Rectangle {
                    visible: engines.state.badge
                    x: settingsButton.leftPadding + 20; y: 6
                    width: 8; height: 8; radius: 4; color: uiColors.accent
                }
                objectName: "nav-3"; iconName: "settings"; filledIcon: true
                anchors.left: navigation.left
                anchors.right: window.compact ? navigation.right : themeButton.left
                anchors.bottom: parent.bottom; anchors.bottomMargin: window.compact ? 14 : 26
                text: i18n.messages["nav.settings"]; compact: window.compact
                selected: shell.state.page === 3
                onClicked: shell._select_page(3)
            }
            Rectangle {
                objectName: "themeDivider"
                visible: !window.compact
                anchors.left: themeButton.left; anchors.verticalCenter: settingsButton.verticalCenter
                width: 1; height: 18
                color: uiColors.highContrast ? uiColors.stroke : Qt.alpha(uiColors.secondary, .18)
            }
            UiButton {
                id: themeButton
                objectName: "themeShortcut"
                anchors.right: navigation.right
                width: window.compact ? navigation.width : 46
                height: settingsButton.height
                y: window.compact ? settingsButton.y - height - 30 : settingsButton.y
                padding: 0; leftPadding: 0; rightPadding: 0
                hint: i18n.messages["settings.theme"] + " · " + i18n.messages[uiColors.dark ? "settings.theme_light" : "settings.theme_dark"]
                contentItem: UiGlyph {
                    id: themeGlyph
                    name: uiColors.dark ? "sun" : "moon"
                    tint: themeButton.hovered || themeButton.visualFocus ? uiColors.accent : uiColors.secondary
                    // Finish untransformed to keep the fine rays crisp at fractional DPI.
                    onNameChanged: if (window.visible && !motion.reduced) turn.restart()
                    NumberAnimation {
                        id: turn; target: themeGlyph; property: "rotation"
                        from: uiColors.dark ? -45 : 45; to: 0
                        duration: motion.movement; easing.type: motion.easing
                    }
                }
                leftInset: 6; rightInset: 6; topInset: 5; bottomInset: 5
                background: Rectangle {
                    radius: uiSizes.controlRadius
                    color: Qt.alpha(uiColors.accent, themeButton.down ? .15 : themeButton.hovered ? .08 : 0)
                    border.width: themeButton.visualFocus || uiColors.highContrast ? 2 : 0
                    border.color: uiColors.accent
                    Behavior on color { ColorAnimation { duration: motion.micro } }
                }
                onClicked: {
                    const current = themeTransition.pendingMode || (uiColors.dark ? "dark" : "light")
                    themeTransition.change(current === "dark" ? "light" : "dark")
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0
            Rectangle {
                Layout.fillWidth: true; implicitHeight: notice.implicitHeight + 16
                visible: shell.state.updateVisible; color: uiColors.selection
                RowLayout { id: notice; anchors.fill: parent; anchors.margins: 8
                    UiText { Layout.fillWidth: true; text: shell.state.updateText; role: "Caption"; wrapMode: Text.Wrap }
                    UiButton { text: i18n.messages["common.view_update"]; appearance: "quiet"; onClicked: shell.show_update_requested() }
                    UiButton { text: i18n.messages["common.close"]; appearance: "quiet"; onClicked: shell.hideUpdate() }
                }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                Rectangle { anchors.fill: parent; color: uiColors.canvas }
                PageHost { objectName: "pageHost-" + pageIndex; property int pageIndex: 0; current: shell.state.page === 0; DownloadView { anchors.fill: parent } }
                PageHost { objectName: "pageHost-" + pageIndex; property int pageIndex: 1; current: shell.state.page === 1; HistoryView { anchors.fill: parent } }
                PageHost { objectName: "pageHost-" + pageIndex; property int pageIndex: 2; current: shell.state.page === 2; ToolboxView { id: toolboxView; anchors.fill: parent } }
                PageHost { objectName: "pageHost-" + pageIndex; property int pageIndex: 3; current: shell.state.page === 3; SettingsView { id: settingsView; anchors.fill: parent } }
            }
        }
    }
    UiThemeTransition {
        id: themeTransition
        scene: workspace
        anchors.fill: parent
    }
    Rectangle { anchors.fill: parent; visible: shell.state.recoveryVisible; color: uiColors.canvas }
    ColumnLayout {
        visible: shell.state.recoveryVisible
        anchors.centerIn: parent; width: Math.min(parent.width - 64, 540); spacing: 24
        UiText { Layout.fillWidth: true; text: shell.state.recoveryText; role: "SectionTitle"; wrapMode: Text.Wrap }
        UiText { Layout.fillWidth: true; text: shell.state.recoveryBusy ? i18n.messages["recovery.update_in_progress"] : i18n.messages["recovery.files_retained"]; role: "Secondary"; color: uiColors.secondary; wrapMode: Text.Wrap }
        UiProgress { Layout.fillWidth: true; indeterminate: true; visible: shell.state.recoveryBusy }
        UiButton { text: i18n.messages["common.view_details"]; visible: !shell.state.recoveryBusy; onClicked: shell.recovery_details_requested() }
    }
    Instantiator {
        model: dialogs.model
        delegate: DialogView {
            required property var item
            session: item.session
            parent: window.Overlay.overlay
        }
    }
    Rectangle {
        objectName: "notificationToast"
        transform: Translate {
            y: shell.state.notificationVisible ? 0 : motion.pageOffset
            Behavior on y { NumberAnimation { duration: motion.movement; easing.type: motion.easing } }
        }
        opacity: shell.state.notificationVisible ? 1 : 0
        visible: opacity > 0.001
        Behavior on opacity { NumberAnimation { duration: motion.standard; easing.type: motion.easing } }
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 24
        width: Math.min(parent.width - 48, 380); height: notificationContent.implicitHeight + 32
        color: uiColors.elevated; radius: 10; border.color: uiColors.controlStroke
        Rectangle { anchors.verticalCenter: parent.verticalCenter; x: 0; height: parent.height - 32; width: 3; radius: 1.5; color: uiColors.accent }
        ColumnLayout {
            id: notificationContent; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 16; spacing: 6
            UiText { Layout.fillWidth: true; text: shell.state.notificationTitle; font.weight: Font.DemiBold; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; text: shell.state.notificationBody; role: "Caption"; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; color: uiColors.secondary }
        }
    }
    EngineNotice { }
    FolderDialog {
        id: folder
        property string requestKey: ""
        title: i18n.messages["dialog.choose_directory"]
        onAccepted: dialogs.directorySelected(requestKey, selectedFolder.toString())
        onRejected: dialogs.directorySelected(requestKey, "")
    }
    Connections { target: dialogs; function onDirectory_requested(key, current) { folder.requestKey = key; folder.currentFolder = current; folder.open() } }
}
