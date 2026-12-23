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
    property bool mica: false
    // A software surface composites against black when no alpha plane exists.
    readonly property bool translucentSidebar: mica && !theme.state.dark && nav.GraphicsInfo.api !== GraphicsInfo.Software
    color: translucentSidebar ? "transparent" : theme.state.canvas
    palette.window: theme.state.canvas
    palette.base: theme.state.surface
    palette.text: theme.state.text
    palette.windowText: theme.state.text
    palette.buttonText: theme.state.text
    palette.button: theme.state.surface
    palette.highlight: theme.state.selection
    palette.highlightedText: theme.state.text
    onClosing: function(event) { if (!shell.state.allowClose) { event.accepted = false; shell.requestClose() } }
    readonly property bool compact: width < 900
    FileDialog { id: cookiePicker; objectName: "cookiePicker"; title: i18n.messages["cookie.picker_title"]; fileMode: FileDialog.OpenFile; nameFilters: [i18n.messages["cookie.file_filter"], i18n.messages["common.all_files_filter"]]; onAccepted: cookies.fileSelected(selectedFile.toString()) }
    RowLayout {
        visible: !shell.state.recoveryVisible
        anchors.fill: parent; spacing: 0
        Rectangle {
            id: nav
            objectName: "navigationSidebar"
            Layout.preferredWidth: window.compact ? 72 : 206
            Layout.fillHeight: true
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.alpha(theme.state.sidebar, window.translucentSidebar ? .78 : 1) }
                GradientStop { position: 1; color: Qt.alpha(theme.state.navEnd, window.translucentSidebar ? .86 : 1) }
            }
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: theme.state.stroke }
            Row {
                id: branding
                anchors.left: parent.left; anchors.leftMargin: 20
                y: 20; spacing: 10
                Image { width: 32; height: 32; source: assetsBase + "app-icon.png"; sourceSize.width: 72; sourceSize.height: 72 }
                UiText { anchors.verticalCenter: parent.verticalCenter; text: "YT Downloader"; font.weight: Font.DemiBold; font.pointSize: 11.25; visible: !window.compact }
            }
            UiNavigation {
                id: navigation
                objectName: "mainNavigation"
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: branding.bottom
                anchors.leftMargin: 10; anchors.rightMargin: 10; anchors.topMargin: 18
                compact: window.compact
                currentIndex: shell.state.page
                model: [{key:"nav.download", icon:"arrow_download", filled:true}, {key:"nav.history", icon:"history", filled:true}, {key:"nav.toolbox", icon:"folder", filled:true}]
                onActivated: function(index) { shell._select_page(index) }
            }
            UiNavMarker {
                objectName: "settingsSelection"
                anchors.fill: settingsButton
                selected: settingsButton.selected
            }
            UiNavItem {
                id: settingsButton
                Rectangle {
                    visible: engines.state.badge
                    anchors.right: parent.right; anchors.rightMargin: 6; y: 6
                    width: 8; height: 8; radius: 4; color: theme.state.accent
                }
                objectName: "nav-3"; iconName: "settings"; filledIcon: true
                anchors.left: navigation.left; anchors.right: navigation.right
                anchors.bottom: parent.bottom; anchors.bottomMargin: 12
                text: i18n.messages["nav.settings"]; compact: window.compact
                selected: shell.state.page === 3
                onClicked: shell._select_page(3)
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0
            Rectangle {
                Layout.fillWidth: true; implicitHeight: notice.implicitHeight + 16
                visible: shell.state.updateVisible; color: theme.state.selection
                RowLayout { id: notice; anchors.fill: parent; anchors.margins: 8
                    UiText { Layout.fillWidth: true; text: shell.state.updateText; role: "Caption"; wrapMode: Text.Wrap }
                    UiButton { text: i18n.messages["common.view_update"]; appearance: "quiet"; onClicked: shell.show_update_requested() }
                    UiButton { text: i18n.messages["common.close"]; appearance: "quiet"; onClicked: shell.hideUpdate() }
                }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                Rectangle { anchors.fill: parent; color: theme.state.canvas }
                PageHost { anchors.fill: parent; objectName: "pageHost-" + pageIndex; property int pageIndex: 0; current: shell.state.page === 0; DownloadView { anchors.fill: parent } }
                PageHost { anchors.fill: parent; objectName: "pageHost-" + pageIndex; property int pageIndex: 1; current: shell.state.page === 1; HistoryView { anchors.fill: parent } }
                PageHost { anchors.fill: parent; objectName: "pageHost-" + pageIndex; property int pageIndex: 2; current: shell.state.page === 2; ToolboxView { id: toolboxView; anchors.fill: parent } }
                PageHost { anchors.fill: parent; objectName: "pageHost-" + pageIndex; property int pageIndex: 3; current: shell.state.page === 3; SettingsView { id: settingsView; anchors.fill: parent } }
            }
        }
    }
    Rectangle { anchors.fill: parent; visible: shell.state.recoveryVisible; color: theme.state.canvas }
    ColumnLayout {
        visible: shell.state.recoveryVisible
        anchors.centerIn: parent; width: Math.min(parent.width - 64, 540); spacing: 24
        UiText { Layout.fillWidth: true; text: shell.state.recoveryText; role: "SectionTitle"; wrapMode: Text.Wrap }
        UiText { Layout.fillWidth: true; text: shell.state.recoveryBusy ? i18n.messages["recovery.update_in_progress"] : i18n.messages["recovery.files_retained"]; role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap }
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
        color: theme.state.elevated; radius: 10; border.color: theme.state.controlStroke
        Rectangle { anchors.verticalCenter: parent.verticalCenter; x: 0; height: parent.height - 32; width: 3; radius: 1.5; color: theme.state.accent }
        ColumnLayout {
            id: notificationContent; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 16; spacing: 6
            UiText { Layout.fillWidth: true; text: shell.state.notificationTitle; font.weight: Font.DemiBold; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; text: shell.state.notificationBody; role: "Caption"; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight; color: theme.state.secondary }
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
