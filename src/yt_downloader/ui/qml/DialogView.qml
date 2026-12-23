import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Dialog {
    id: popup
    required property var session
    property var s: session.state
    property var restoreFocus
    property bool detailsOpen: false
    readonly property bool isError: s.kind === "error" || s.kind === "empty_media"
    readonly property bool cookieError: s.kind === "error" && !!s.cookieError
    readonly property bool pairedActions: cookieError && (s.errorActions || []).length === 2
    readonly property color warningTone: theme.state.dark ? "#F3BB69" : "#995400"
    readonly property bool isExit: s.kind === "confirm" && !!s.exitPrompt
    readonly property bool isCover: s.kind === "cover"
    readonly property bool isSupport: s.kind === "coverSupport"
    readonly property bool compact: isRemoval || isError || isExit || isCover || isSupport
    readonly property var support: coverSupport.state
    readonly property bool isRemoval: s.kind === "confirm" && !!s.removal && !s.hasFolder
    readonly property bool isBrowserGuide: s.kind === "browser_guide"
    objectName: "dialog-" + s.kind
    modal: s.modal
    focus: true
    closePolicy: isBrowserGuide && s.closeEnabled ? Popup.CloseOnEscape : Popup.NoAutoClose
    Shortcut { sequence: "Escape"; enabled: !popup.isBrowserGuide && popup.opened && popup.activeFocus && popup.s.closeEnabled; onActivated: popup.session.reject() }
    width: Math.min(isBrowserGuide ? 680 : isExit ? 448 : isRemoval ? 424 : isError || isSupport ? 496 : 620, parent ? parent.width - 32 : 620)
    height: Math.min(isBrowserGuide ? 624 : implicitHeight, parent ? parent.height - 40 : 700)
    x: parent ? (parent.width - width) / 2 : 0
    y: parent ? (parent.height - height) / 2 : 0
    padding: 24
    topPadding: isBrowserGuide || compact ? 0 : 24
    bottomPadding: isBrowserGuide ? 0 : compact ? 8 : 24
    title: s.title
    background: Rectangle { radius: 12; color: theme.state.elevated; border.color: theme.state.stroke }
    header: Item {
        implicitHeight: popup.isBrowserGuide ? guideHeader.implicitHeight + 36
                      : popup.isExit || popup.cookieError ? heading.implicitHeight + 28
                      : popup.isError || popup.isCover || popup.isSupport ? Math.max(72, heading.implicitHeight + 40) : 66
        Rectangle {
            visible: popup.isError || popup.isExit || popup.isCover || popup.isSupport
            x: 24; y: popup.isExit || popup.cookieError ? 24 : 20
            width: popup.isExit || popup.cookieError ? 42 : 36; height: width; radius: 10
            color: Qt.alpha(popup.cookieError ? popup.warningTone : theme.state.accent, .1)
            UiGlyph {
                anchors.centerIn: parent
                name: popup.cookieError ? "account" : popup.isSupport ? "folder" : popup.isCover ? "image" : popup.isExit ? (popup.s.pausedOnly ? "pause" : "history") : "info"
                size: popup.isExit || popup.cookieError ? 22 : 20
                tint: popup.cookieError ? popup.warningTone : theme.state.accent
            }
        }
        UiButton {
            id: errorClose; objectName: "cookieErrorClose"
            visible: popup.pairedActions
            anchors.right: parent.right; anchors.rightMargin: 14; y: 14
            implicitHeight: 34; implicitWidth: 34; leftPadding: 0; rightPadding: 0
            appearance: "quiet"; hint: i18n.messages["common.close"]
            icon.source: assetsBase + "icons/dismiss_regular.svg"
            icon.width: 22; icon.height: 22; icon.color: theme.state.secondary
            enabled: popup.s.closeEnabled; onClicked: popup.session.reject()
        }
        UiText {
            id: heading; objectName: "dialogTitle"; visible: !popup.isBrowserGuide
            anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 24
            anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: popup.isExit || popup.cookieError ? 80 : popup.isError || popup.isCover || popup.isSupport ? 72 : 24
            anchors.rightMargin: popup.pairedActions ? 56 : 24
            anchors.verticalCenterOffset: popup.isExit || popup.cookieError ? 8 : popup.compact ? 3 : 0
            wrapMode: popup.isError || popup.isExit || popup.isCover || popup.isSupport ? Text.Wrap : Text.NoWrap
            text: popup.isSupport ? i18n.messages["cover.explorer_support"] : popup.s.title
            role: "SectionTitle"; elide: Text.ElideRight
        }
        ColumnLayout {
            id: guideHeader
            objectName: "guideHeader"
            visible: popup.isBrowserGuide
            x: 24; y: 18; width: parent.width - 48; spacing: 10
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                UiGlyph { name: "book"; size: 22; tint: theme.state.accent }
                UiText { objectName: "guideTitle"; Layout.fillWidth: true; text: popup.s.title; role: "SectionTitle"; wrapMode: Text.Wrap }
                UiButton { id: guideClose; objectName: "guideHeaderClose"; appearance: "quiet"; icon.source: assetsBase + "icons/dismiss_regular.svg"; icon.width: 16; icon.height: 16; hint: i18n.messages["common.close"]; enabled: popup.s.closeEnabled; onClicked: popup.session.reject() }
            }
            BrowserTabs {
                objectName: "guideBrowserTabs"
                Layout.fillWidth: true
                buttonPrefix: "guide-browser-"
                currentBrowser: popup.isBrowserGuide ? popup.s.browser : ""
                onChosen: browser => popup.session.selectBrowser(browser)
            }
        }
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: theme.state.stroke; visible: popup.isBrowserGuide }
    }
    Overlay.modal: UiDimmer { }
    function focusClose() {
        if (isBrowserGuide) guideClose.forceActiveFocus()
        else if (pairedActions) errorClose.forceActiveFocus()
        else cancelAction.forceActiveFocus()
    }
    onOpened: focusClose()
    onClosed: {
        if (isBrowserGuide && s.open) session.reject()
        if (restoreFocus) restoreFocus.forceActiveFocus()
    }
    Component.onCompleted: if (s.open) open()
    Connections {
        target: popup.session
        ignoreUnknownSignals: true
        function onChanged() {
            if (popup.session.state.open && !popup.visible) {
                popup.restoreFocus = popup.parent && popup.parent.Window.window ? popup.parent.Window.window.activeFocusItem : null
                popup.open()
            } else if (!popup.session.state.open && popup.visible) popup.close()
        }
        function onFocusRequested() { popup.open(); popup.focusClose() }
    }
    opacity: 0; scale: motion.popupScale
    enter: UiPopupEnter { duration: popup.isBrowserGuide ? motion.fast : motion.dialog }
    exit: UiPopupExit { }
    contentItem: UiScrollView {
        id: viewport
        objectName: "dialogScrollView"
        rightPadding: popup.isBrowserGuide ? 16 : popup.compact ? 4 : 20
        implicitHeight: body.implicitHeight
        clip: true
        contentWidth: availableWidth
        contentHeight: body.implicitHeight
        Timer { id: guideResize; interval: motion.geometry + 60 }
        Connections {
            target: viewport.contentItem
            function onContentHeightChanged() {
                if (guideResize.running)
                    target.contentY = target.originY + Math.max(0, target.contentHeight - target.height)
            }
            function onMovementStarted() { guideResize.stop() }
        }
        Connections { target: viewport.wheel; function onStarted() { guideResize.stop() } }
        // ScrollView creates this Flickable internally. The guide has strict
        // edges; keep every other dialog's native scrolling configuration.
        Binding {
            target: viewport.contentItem
            property: "boundsBehavior"
            value: Flickable.StopAtBounds
            when: popup.s.kind === "browser_guide"
        }
        ColumnLayout {
            id: body; width: viewport.availableWidth; spacing: 16
            Keys.onEscapePressed: if (popup.s.closeEnabled) popup.session.reject()
            UiText {
                id: dialogMessage
                objectName: "dialogMessage"; visible: !popup.isBrowserGuide && !popup.isSupport
                Layout.fillWidth: true; Layout.minimumWidth: 0
                Layout.leftMargin: popup.isExit || popup.cookieError ? 56 : 0
                Layout.rightMargin: popup.cookieError ? 8 : 0
                lineHeight: popup.compact ? 1.25 : 1
                text: popup.s.message; wrapMode: Text.Wrap; color: theme.state.secondary
            }
            Loader {
                Layout.fillWidth: true; visible: active; active: popup.isSupport
                sourceComponent: Component { CoverSetupBody {} }
            }
            Loader { objectName: "browserGuideLoader"; Layout.fillWidth: true; Layout.topMargin: 20; Layout.bottomMargin: 16; visible: active; active: popup.isBrowserGuide; sourceComponent: Component { BrowserInstallGuide {
                session: popup.session
                onChangingDetails: {
                    const v = viewport.contentItem
                    if (v.originY + v.contentHeight - v.height - v.contentY <= 6) guideResize.restart()
                }
                onBrowserChanged: {
                    guideResize.stop()
                    viewport.wheel.stop()
                    viewport.contentItem.contentY = viewport.contentItem.originY
                }
            } } }
            Rectangle {
                id: diagnostics
                Layout.fillWidth: true; Layout.minimumWidth: 0
                visible: popup.s.kind === "error" && !!popup.s.details
                property real reveal: popup.detailsOpen ? 1 : 0
                Behavior on reveal { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
                readonly property real detailHeight: Math.min(160, Math.max(46, errorText.implicitHeight + 24))
                implicitHeight: detailRow.height + detailHeight * reveal
                radius: 8; color: theme.state.subtle; clip: true
                Item {
                    id: detailRow
                    width: parent.width; height: 40
                    UiButton {
                        id: details
                        objectName: "errorDetails"
                        width: parent.width - (copyReport.visible ? copyReport.width + 6 : 0)
                        height: parent.height
                        text: popup.detailsOpen ? i18n.messages["error.hide_details"] : i18n.messages["error.details"]
                        appearance: "quiet"; leftPadding: 12; rightPadding: 10
                        palette.buttonText: hovered || visualFocus ? theme.state.accent : theme.state.secondary
                        contentItem: RowLayout {
                            spacing: 8
                            Image {
                                source: assetsBase + (theme.state.dark ? "icons/chevron_down_dark.svg" : "icons/chevron_down_light.svg")
                                sourceSize: Qt.size(14, 14)
                                rotation: popup.detailsOpen ? 180 : 0
                                Behavior on rotation { NumberAnimation { duration: motion.fast; easing.type: motion.easing } }
                            }
                            UiText {
                                Layout.fillWidth: true; Layout.minimumWidth: 0
                                text: details.text; color: details.palette.buttonText
                                role: "Secondary"; elide: Text.ElideRight
                            }
                        }
                        onClicked: popup.detailsOpen = !popup.detailsOpen
                    }
                    UiButton {
                        id: copyReport; objectName: "errorCopyReport"
                        anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter
                        width: 32; height: 32; leftPadding: 0; rightPadding: 0
                        visible: popup.detailsOpen; opacity: diagnostics.reveal
                        appearance: "quiet"; display: AbstractButton.IconOnly
                        text: i18n.messages["error.copy_report"]; hint: text
                        icon.source: assetsBase + (copied.running ? "icons/check_regular.svg" : "icons/copy_regular.svg")
                        icon.width: 16; icon.height: 16
                        icon.color: copied.running ? theme.state.success : theme.state.accent
                        onClicked: { popup.session.copyReport(); copied.restart() }
                        Timer { id: copied; interval: 1500 }
                    }
                }
                Rectangle {
                    x: 12; y: detailRow.height; width: parent.width - 24; height: 1
                    color: theme.state.stroke; opacity: diagnostics.reveal
                }
                Item {
                    y: detailRow.height; width: parent.width; height: diagnostics.detailHeight
                    opacity: diagnostics.reveal
                    enabled: popup.detailsOpen
                    visible: opacity > 0
                    // Keep the text at its natural height even while the viewport animates from zero.
                    UiScroll {
                        id: detailsView; objectName: "errorDetailsViewport"
                        anchors.fill: parent
                        wheelController.outer: viewport.wheel
                        contentHeight: errorText.implicitHeight + 24
                        onVisibleChanged: if (visible) contentY = originY
                        TextEdit {
                            id: errorText; objectName: "errorDetailsText"
                            x: 12; y: 12; width: Math.max(1, detailsView.width - 12 - detailsView.contentInsetRight)
                            text: popup.s.details || ""; textFormat: TextEdit.PlainText
                            readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap
                            color: theme.state.secondary; selectionColor: theme.state.selection; selectedTextColor: theme.state.text
                            font.family: theme.fontFamily("Caption", text); font.pointSize: theme.fontSize("Caption")
                            font.weight: theme.fontWeight("Caption")
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; visible: popup.s.kind === "update"; spacing: 12
                UiText { objectName: "updateVersions"; Layout.fillWidth: true; text: i18n.messages["update.version_comparison"].replace("{current}", popup.s.currentVersion || "").replace("{target}", popup.s.targetVersion || "").replace("{size}", popup.s.packageSize || ""); wrapMode: Text.Wrap; textFormat: Text.PlainText }
                UiCombo { objectName: "updateLanguage"; accessibleName: i18n.messages["update.notes_language"]; model: [i18n.languages[0].name, i18n.languages[2].name]; currentIndex: popup.s.language === "en" ? 1 : 0; onActivated: popup.session.setLanguage(currentIndex === 1 ? "en" : "zh-CN") }
                UiScrollView {
                    wheel.outer: viewport.wheel
                    contentHeight: notesText.implicitHeight
                    objectName: "updateNotesScroll"
                    Layout.fillWidth: true; Layout.preferredHeight: Math.min(160, Math.max(70, popup.height * 0.24))
                    clip: true; contentWidth: availableWidth
                    TextArea { id: notesText; objectName: "updateNotes"; text: popup.s.notes || ""; textFormat: TextEdit.PlainText; readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap; color: theme.state.text; selectionColor: theme.state.selection; selectedTextColor: theme.state.text; font.family: theme.fontFamily("Body", text); font.pointSize: theme.fontSize("Body"); background: Rectangle { color: theme.state.subtle; radius: 8 } }
                }
                UiProgress { Layout.fillWidth: true; visible: popup.s.progressVisible || false; value: popup.s.progress || 0 }
                UiText { objectName: "updateProgressText"; Layout.fillWidth: true; visible: popup.s.progressVisible || false; text: popup.s.progressText || ""; role: "Caption"; wrapMode: Text.Wrap }
            }
            Loader {
                Layout.fillWidth: true; visible: active; active: popup.isCover
                sourceComponent: Component {
                    CoverControls {
                        s: popup.s; session: popup.session
                        availableHeight: (popup.parent ? popup.parent.height : 760) - 64
                            - popup.header.implicitHeight - popup.footer.implicitHeight
                            - dialogMessage.implicitHeight - body.spacing
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; visible: popup.s.kind === "cookie"; spacing: 10
                UiText { Layout.fillWidth: true; text: i18n.messages["cookie.profile_name_help"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                UiText { text: i18n.messages["cookie.source"]; role: "Caption" }
                UiCombo { objectName: "cookieSourceCombo"; Layout.fillWidth: true; model: [i18n.messages["cookie.source_browser"], i18n.messages["cookie.source_file"]]; currentIndex: popup.s.source === "file" ? 1 : 0; onActivated: popup.session.setSource(currentIndex === 1 ? "file" : "browser") }
                UiText { text: i18n.messages["cookie.profile_name"]; role: "Caption" }
                UiField { objectName: "cookieName"; Layout.fillWidth: true; text: popup.s.name || ""; onTextChanged: popup.session.setField("name", text) }
                UiText { text: i18n.messages["cookie.domain"]; role: "Caption" }
                UiField { objectName: "cookieDomain"; Layout.fillWidth: true; text: popup.s.domain || ""; onTextChanged: popup.session.setField("domain", text); placeholderText: i18n.messages["cookie.domain_placeholder"] }
                UiCombo { objectName: "cookieBrowser"; visible: popup.s.source === "browser"; Layout.fillWidth: true; model: ["Chrome", "Edge", "Firefox", "Brave", "Opera", "Chromium"]; property var values: ["chrome", "edge", "firefox", "brave", "opera", "chromium"]; currentIndex: Math.max(0, values.indexOf(popup.s.browser)); onActivated: popup.session.setField("browser", values[currentIndex]) }
                UiField { objectName: "cookieBrowserProfile"; visible: popup.s.source === "browser"; Layout.fillWidth: true; text: popup.s.browserProfile || ""; placeholderText: i18n.messages["cookie.browser_profile_optional"]; Accessible.name: i18n.messages["cookie.browser_profile"]; onTextChanged: popup.session.setField("browserProfile", text) }
                RowLayout { Layout.fillWidth: true; visible: popup.s.source === "file"
                    UiText { Layout.fillWidth: true; text: popup.s.fileLabel || i18n.messages["cookie.file_not_selected"]; role: "Caption"; elide: Text.ElideLeft }
                    UiButton { objectName: "cookieBrowse"; text: i18n.messages["common.browse"]; onClicked: popup.session.browse() }
                }
                UiText { Layout.fillWidth: true; text: popup.s.source === "file" ? i18n.messages["cookie.file_help"] : i18n.messages["cookie.browser_help"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                UiText { Layout.fillWidth: true; text: popup.s.message || ""; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
            }
        }
    }
    footer: Item {
        implicitHeight: popup.isBrowserGuide ? guideFooter.implicitHeight + 32 : actions.implicitHeight + (popup.compact ? 40 : 32)
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; height: 1; color: theme.state.stroke; visible: popup.isBrowserGuide }
        RowLayout {
            id: guideFooter
            objectName: "guideFooter"
            visible: popup.isBrowserGuide
            x: 24; y: 16; width: parent.width - 48; spacing: 10
            UiGlyph { name: "shield"; size: 18 }
            UiText { objectName: "guidePrivacy"; Layout.fillWidth: true; text: i18n.messages["browser.privacy"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
        }
        Flow {
            id: actions
            Keys.onEscapePressed: if (popup.s.closeEnabled) popup.session.reject()
            readonly property real buttonWidth: Math.max(0, Math.floor((width - spacing) / 2))
            readonly property bool stackExit: popup.isExit && Math.max(confirmAction.implicitWidth, cancelAction.implicitWidth) > buttonWidth
            readonly property real exitWidth: stackExit ? width : buttonWidth
            layoutDirection: popup.compact && !popup.isExit ? Qt.RightToLeft : Qt.LeftToRight
            anchors.leftMargin: popup.compact ? 24 : 16
            anchors.rightMargin: popup.compact ? 24 : 16
            visible: !popup.isBrowserGuide
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 16; spacing: 8
            Repeater {
                model: popup.s.kind === "error" ? (popup.s.errorActions || []) : []
                delegate: UiButton {
                    required property var modelData
                    objectName: "errorAction-" + modelData.id
                    implicitWidth: Math.max(96, implicitContentWidth + leftPadding + rightPadding)
                    width: popup.pairedActions ? actions.buttonWidth : implicitWidth
                    text: modelData.label
                    appearance: modelData.primary ? "primary" : "normal"
                    onClicked: popup.session.runAction(modelData.id)
                }
            }
            UiButton { appearance: "primary"; implicitWidth: Math.max(96, implicitContentWidth + 28); text: i18n.messages["action.retry"]; visible: popup.s.kind === "error" && (popup.s.hasRetry || false) && !(popup.s.errorActions || []).length; onClicked: popup.session.retry() }
            UiButton { text: i18n.messages["action.open_folder"]; visible: popup.s.kind === "confirm" && (popup.s.hasFolder || false); onClicked: popup.session.openFolder() }
            UiButton {
                id: confirmAction
                objectName: "confirmAccept"
                width: popup.isExit ? actions.exitWidth : popup.isRemoval ? actions.buttonWidth : implicitWidth
                leftPadding: popup.isRemoval ? 20 : 14; rightPadding: leftPadding
                text: popup.s.acceptText || ""; appearance: popup.isRemoval || popup.isExit ? "destructive" : "danger"; visible: popup.s.kind === "confirm"
                icon.source: popup.s.removal ? assetsBase + "icons/delete_regular.svg" : ""
                icon.width: 17; icon.height: 17
                onClicked: popup.session.answer(true)
            }
            UiButton {
                objectName: "supportAccept"
                visible: popup.isSupport && !popup.support.busy && !popup.support.outcome
                text: popup.support.action ? i18n.messages["support." + popup.support.action] : ""
                appearance: "primary"; onClicked: coverSupport.accept()
            }
            UiButton { text: popup.s.applyText || i18n.messages["action.set_video_cover"]; appearance: "primary"; visible: popup.s.kind === "cover" && !popup.s.completed; enabled: popup.s.applyEnabled || false; onClicked: popup.session.apply() }
            UiButton { text: i18n.messages["common.preview"]; visible: popup.s.kind === "cover" && !popup.s.completed; enabled: popup.s.previewEnabled || false; onClicked: popup.session.generatePreview() }
            UiButton { objectName: "coverReveal"; text: i18n.messages["action.open_folder"]; visible: popup.isCover && !!popup.s.completed; onClicked: popup.session.revealFile() }
            UiButton { text: i18n.messages["cover.explorer_support"]; visible: popup.s.kind === "cover" && (popup.s.explorerNeedsSupport || false); onClicked: popup.session.openExplorerSupport() }
            UiButton { text: i18n.messages["update.release_notes"]; visible: popup.s.kind === "update" && (popup.s.canRelease || false); onClicked: popup.session.action("release") }
            UiButton { objectName: "updateDownload"; text: popup.s.downloadText || i18n.messages["update.download_install"]; appearance: "primary"; visible: popup.s.kind === "update" && (popup.s.canDownload || false); onClicked: popup.session.action("download") }
            UiButton { text: popup.s.cancelEnabled ? i18n.messages["update.cancel_download"] : i18n.messages["task.status.cancelling"]; enabled: popup.s.cancelEnabled || false; visible: popup.s.kind === "update" && (popup.s.canCancel || false); onClicked: popup.session.action("cancel") }
            UiButton { objectName: "updateInstall"; text: i18n.messages["update.install_restart"]; appearance: "primary"; visible: popup.s.kind === "update" && (popup.s.canInstall || false); onClicked: popup.session.action("install") }
            UiButton { objectName: "cookieTest"; text: i18n.messages["cookie.test"]; visible: popup.s.kind === "cookie"; onClicked: popup.session.test() }
            UiButton { objectName: "cookieSave"; text: i18n.messages["common.save"]; appearance: "primary"; visible: popup.s.kind === "cookie"; onClicked: popup.session.save() }
            UiButton {
                id: cancelAction; objectName: "dialogCancel"
                visible: !popup.pairedActions
                width: popup.isExit ? actions.exitWidth : popup.isRemoval ? actions.buttonWidth : popup.isError ? Math.max(96, implicitWidth) : implicitWidth
                leftPadding: popup.isRemoval ? 26 : 14; rightPadding: leftPadding
                text: popup.isSupport && !popup.support.outcome
                    ? i18n.messages[popup.support.action === "install" && !popup.support.busy ? "common.later" : "common.cancel"]
                    : popup.s.kind === "confirm" ? popup.s.cancelText : popup.s.kind === "update" ? popup.s.dismissText : i18n.messages["common.close"]
                appearance: popup.isExit || popup.s.kind === "empty_media" ? "primary" : "normal"
                enabled: popup.s.closeEnabled; onClicked: popup.session.reject()
            }
        }
    }
}
