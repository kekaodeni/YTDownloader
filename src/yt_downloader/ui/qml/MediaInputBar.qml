import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

GridLayout {
    id: root
    columns: downloadPage ? 3 : width >= 670 ? 2 : 1
    columnSpacing: downloadPage ? 0 : 16
    required property var controller
    property bool downloadPage: false
    readonly property bool showResult: downloadPage && controller.fields.ready
                                       && !controller.fields.panelOpen && !controller.fields.busy
    function focusResult() {
        if (showResult) reopen.forceActiveFocus()
    }
    property string itemPrefix: ""
    readonly property alias focusOutset: urlField.focusOutset
    readonly property bool showAlert: controller.fields.cookieAuthInvalid && controller.fields.cookieAuthWarning.length > 0
    // Download feedback belongs to the link. Tools retain their two-line notice.
    readonly property bool toolAlert: !downloadPage && showAlert
    readonly property color cookieStatusColor: controller.fields.cookieAuthSeverity === "success"
        ? uiColors.success : controller.fields.cookieAuthSeverity === "error"
        ? uiColors.danger : uiColors.warning
    readonly property bool locked: controller.fields.toolBusy === true
    Layout.fillWidth: true; Layout.minimumWidth: 0
    rowSpacing: downloadPage ? (width < 580 ? 8 : 12) : 9
    readonly property int footerInset: width < 540 ? 12 : 18
    readonly property int footerBottom: 4
    readonly property bool recoverable: downloadPage && showAlert && !controller.fields.linkHint
                                       && !controller.fields.busy
    // Width decisions use intrinsic text sizes, never the result of the layout.
    readonly property int statusExtent: Math.ceil(authStatus.implicitWidth) + 3
    readonly property bool inlineNotice: recoverable && !parseStatus.visible
        && width >= 2 * footerInset + cookieControls.implicitWidth + statusExtent
                    + explanationWidth.advanceWidth + 32
    readonly property bool joined: width >= 360
    Shortcut {
        sequence: "Ctrl+L"
        enabled: urlField.visible && urlField.enabled && dialogs.model.count === 0
                 && (root.itemPrefix ? shell.state.page === 2 && toolbox.state.category !== 2 : shell.state.page === 0)
        onActivated: { urlField.forceActiveFocus(); urlField.selectAll() }
    }
    readonly property int actionHeight: 46
    readonly property bool showParseIcon: root.width > 570
    readonly property real actionWidth: Math.min(200, Math.ceil(Math.max(
        120, stopWidth.advanceWidth + 28, parseWidth.advanceWidth + 32,
        reparseWidth.advanceWidth + (showParseIcon ? 56 : 30), downloadPage ? 0 : manageCookie.implicitWidth + 2,
        !downloadPage ? 0 : resultWidth.advanceWidth + (showParseIcon ? 56 : 30))))
    TextMetrics { id: resultWidth; text: i18n.messages["download.reopen"]; font: reopen.font }
    TextMetrics { id: stopWidth; text: i18n.messages["download.stop_parsing"]; font: parseAction.font }
    TextMetrics { id: reparseWidth; text: i18n.messages["download.reparse"]; font: parseAction.font }
    UiText {
        objectName: root.itemPrefix + "downloadTitle"
        Layout.row: 0; Layout.column: 0; Layout.columnSpan: root.columns
        Layout.minimumWidth: 1; Layout.fillWidth: true
        Layout.preferredHeight: root.width < 540 ? 40 : 46
        visible: root.downloadPage; elide: Text.ElideRight
        text: i18n.messages["nav.download"]; role: "PageTitle"
    }
    GridLayout {
        id: addressRow
        Layout.column: 0; Layout.columnSpan: root.columns; Layout.row: root.downloadPage ? 1 : 0
        Layout.fillWidth: true; Layout.minimumWidth: 0; columnSpacing: root.joined ? 9 : 10; rowSpacing: 10
        Layout.topMargin: root.joined ? 4 : 0
        Layout.bottomMargin: root.joined ? 4 : 0
        Layout.leftMargin: root.joined ? 6 : 0; Layout.rightMargin: root.joined ? 6 : 0
        columns: root.width < 360 ? 1 : 2
        UiField {
            id: urlField; integrated: root.joined; parsing: controller.fields.busy; objectName: root.itemPrefix + "urlInput"
            Layout.fillWidth: true; Layout.minimumWidth: 0; implicitHeight: root.actionHeight
            UiCard {
                objectName: root.itemPrefix + "linkSurface"
                z: -2
                visible: root.joined
                x: -6; y: -4
                width: root.width
                // The lower row is part of the same surface as its address.
                readonly property Item footerEnd: root.recoverable && !root.inlineNotice ? notice : feedback
                height: root.downloadPage ? footerEnd.y + footerEnd.height + footerEnd.Layout.bottomMargin - addressRow.y + 4
                                          : root.actionHeight + 8
                radius: uiSizes.popupRadius
                border.width: urlField.showFocus ? 2 : 1
                border.color: urlField.showFocus ? uiColors.accent : uiColors.stroke
                Behavior on border.color { ColorAnimation { duration: motion.micro } }
                Rectangle {
                    visible: root.downloadPage
                    x: root.footerInset; width: parent.width - 2 * x; height: 1
                    y: root.actionHeight + 7
                    color: uiColors.stroke
                }
                Rectangle {
                    width: 1; height: 22; color: uiColors.stroke
                    y: 16; x: parent.width - root.actionWidth - 11
                }
            }
            // In a compact window, reserve space for the website and video ID
            // before spending it on a decorative glyph or a common prefix.
            readonly property bool compactUrl: width < 255
            leftPadding: compactUrl ? 12 : 42
            elideWhenInactive: true
            // For long share addresses, show the site and video ID before the
            // query tail. This never changes the editable or submitted URL.
            abbreviationMode: root.downloadPage && text.indexOf("?") !== -1 ? Text.ElideRight : Text.ElideMiddle
            abbreviatedText: compactUrl ? text.replace(/^https:\/\/(www\.)?/i, "") : text
            ToolButton {
                visible: !urlField.compactUrl
                width: 32; height: 32; x: 6; anchors.verticalCenter: parent.verticalCenter
                enabled: false; Accessible.ignored: true; padding: 0
                icon.source: iconsBase + "link_regular.svg"; icon.width: 21; icon.height: 21
                icon.color: urlField.activeFocus ? uiColors.accent : uiColors.muted
                background: null
            }
            placeholderText: i18n.messages["download.url_placeholder"]
            text: controller.fields.url
            enabled: !controller.fields.busy && !root.locked
            Accessible.name: i18n.messages["download.url_placeholder"]
            onTextChanged: controller.setField("url", text)
            onAccepted: controller.requestParse()
            UiFlowLine {
                objectName: root.itemPrefix + "parseLight"
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                anchors.leftMargin: root.downloadPage ? root.footerInset - 6 : 6
                anchors.rightMargin: root.downloadPage ? urlField.width - root.width + root.footerInset + 6 : 6
                anchors.bottomMargin: root.downloadPage ? -4 : 1
                height: root.downloadPage ? 2 : implicitHeight
                delayed: true; busy: controller.fields.busy
            }
            rightPadding: clearUrl.visible ? 40 : linkShortcut.visible ? 68 : 12
            UiText {
                id: linkShortcut
                visible: !urlField.activeFocus && !urlField.text.length && !root.locked
                         && urlField.width > placeholderMetrics.advanceWidth + 126
                anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                text: "Ctrl+L"; role: "Caption"; color: uiColors.muted
                Accessible.ignored: true
                TextMetrics { id: placeholderMetrics; font: urlField.font; text: urlField.placeholderText }
            }
            UiButton {
                id: clearUrl
                objectName: root.itemPrefix + "clearUrl"
                width: 32; height: 32; padding: 0; leftPadding: 0; rightPadding: 0
                anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter
                visible: urlField.text.length > 0
                icon.source: iconsBase + "dismiss_regular.svg"
                icon.width: 16; icon.height: 16
                hint: i18n.messages["download.link_clear"]
                appearance: "quiet"
                onClicked: { controller.setField("url", ""); urlField.forceActiveFocus() }
            }
        }
        UiButton {
            id: reopen
            objectName: root.itemPrefix + "reopenResult"
            visible: root.showResult
            Layout.preferredWidth: root.actionWidth; Layout.minimumWidth: root.actionWidth
            implicitHeight: root.actionHeight
            icon.source: root.showParseIcon ? iconsBase + "result_regular.svg" : ""
            icon.width: 17; icon.height: 17
            text: i18n.messages["download.reopen"]
            appearance: root.joined ? "quiet" : "primary"
            selected: root.joined
            onClicked: controller.setPanelOpen(true)
        }
        UiButton {
            id: parseAction
            visible: !root.showResult
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            objectName: root.itemPrefix + "parseButton"
            Layout.preferredWidth: root.actionWidth; Layout.minimumWidth: root.actionWidth
            TextMetrics { id: parseWidth; text: i18n.messages["download.cancel_parse"]; font: parseAction.font }
            readonly property bool reparse: !controller.fields.busy && (controller.fields.cookieAuthInvalid
                                           || (root.downloadPage && controller.fields.ready))
            icon.source: !controller.fields.busy && root.showParseIcon
                         ? iconsBase + (reparse ? "retry_regular.svg" : "parse_regular.svg") : ""
            icon.width: 16; icon.height: 16
            text: reparse ? i18n.messages["download.reparse"] : controller.fields.parseText
            appearance: controller.fields.busy || controller.fields.panelOpen ? (root.joined ? "quiet" : "normal") : "primary"
            implicitHeight: root.actionHeight
            enabled: !controller.fields.cancelling && !root.locked && !controller.fields.linkHint
            onClicked: controller.requestParse()
        }
    }
    RowLayout {
        id: cookieControls
        Layout.row: root.downloadPage || root.columns === 1 ? 2 : 1
        Layout.column: root.downloadPage ? 0 : root.columns - 1
        Layout.alignment: (root.downloadPage ? Qt.AlignLeft : Qt.AlignRight) | Qt.AlignVCenter
        Layout.fillWidth: root.columns === 1
        Layout.maximumWidth: root.downloadPage ? implicitWidth : Number.POSITIVE_INFINITY
        Layout.leftMargin: root.downloadPage ? root.footerInset : 0
        Layout.rightMargin: root.joined ? 6 : 0
        Layout.topMargin: root.downloadPage ? -root.rowSpacing : 0
        Layout.bottomMargin: root.downloadPage ? root.footerBottom : 0
        spacing: root.downloadPage ? 4 : 8
        Item { Layout.fillWidth: true; visible: !root.downloadPage && root.columns === 1 }
        UiSwitch {
            id: cookieToggle
            trailing: root.downloadPage
            objectName: root.itemPrefix + "useCookieSwitch"
            // Reserve the switch track and gap before choosing the label.
            // A long translation must not push the action column out of bounds.
            TextMetrics { id: toggleLabel; text: i18n.messages["download.use_cookie"]; font: cookieToggle.font }
            font.family: theme.fontFamily("Body", toggleLabel.text)
            readonly property bool compactLabel: toggleLabel.advanceWidth + 68 + manageCookie.Layout.preferredWidth + (root.downloadPage ? 246 : 0) > root.width
            text: compactLabel ? "Cookie" : toggleLabel.text
            Accessible.name: toggleLabel.text
            ToolTip.visible: compactLabel && hovered
            ToolTip.delay: 700
            ToolTip.text: toggleLabel.text
            enabled: !controller.fields.busy && !root.locked
            checked: controller.fields.cookieEnabled
            onToggled: controller.setCookieEnabled(checked)
        }
        UiButton {
            id: manageCookie
            objectName: root.itemPrefix + "cookieManagementButton"
            implicitHeight: root.downloadPage ? 38 : root.actionHeight
            Layout.preferredWidth: root.downloadPage ? 38 : root.actionWidth
            Layout.minimumWidth: Layout.preferredWidth
            appearance: root.downloadPage ? "quiet" : "normal"
            text: root.downloadPage ? "" : i18n.messages["download.manage_cookie"]
            hint: root.downloadPage ? i18n.messages["download.manage_cookie"] : ""
            Accessible.description: root.recoverable ? controller.fields.cookieAuthWarning : ""
            leftPadding: root.downloadPage ? 8 : 14; rightPadding: leftPadding
            icon.source: root.downloadPage ? iconsBase + "settings_regular.svg" : ""
            icon.width: 18; icon.height: 18
            palette.buttonText: !enabled ? uiColors.disabled : root.downloadPage ? uiColors.secondary : uiColors.text
            enabled: !controller.fields.busy && !root.locked
            onClicked: shell.openCookieSettings()
        }
    }
    ColumnLayout {
        id: feedback
        Layout.row: root.downloadPage ? 2 : 1
        Layout.column: root.downloadPage ? 1 : 0
        Layout.columnSpan: root.downloadPage && !root.inlineNotice ? 2 : 1
        Layout.fillWidth: !root.inlineNotice; Layout.minimumWidth: 1; spacing: 6
        Layout.preferredWidth: root.inlineNotice ? root.statusExtent : -1
        Layout.maximumWidth: root.inlineNotice ? root.statusExtent : Number.POSITIVE_INFINITY
        Layout.rightMargin: root.downloadPage && !root.inlineNotice ? root.footerInset : 0
        Layout.topMargin: root.downloadPage ? -root.rowSpacing : 0
        Layout.bottomMargin: root.downloadPage ? root.footerBottom : 0
        // A delayed account check must not move the result or the queue.
        Layout.minimumHeight: root.downloadPage ? manageCookie.implicitHeight : root.columns === 1 ? 20 : 0
        GridLayout {
            id: statuses
            Layout.fillWidth: true; Layout.minimumWidth: 0
            columnSpacing: root.downloadPage ? 8 : 12; rowSpacing: 3
            readonly property bool sideBySide: parseStatus.visible && authStatus.visible
                && (root.downloadPage || Math.ceil(parseStatus.implicitWidth) + Math.ceil(authStatus.implicitWidth)
                   + divider.implicitWidth + 2 * columnSpacing <= width)
            columns: root.downloadPage ? 2 : sideBySide ? 3 : 1
            visible: !root.toolAlert || controller.fields.busy
            // Even with the progress caption hidden this column must stretch:
            // otherwise the grid shrinks the entire address to the switch width.
            Item {
                visible: root.downloadPage && !parseStatus.visible
                Layout.column: 1; Layout.row: 0
                Layout.fillWidth: true; Layout.preferredWidth: 1
            }
            UiElidedText {
                id: parseStatus
                Layout.column: root.downloadPage ? (authStatus.visible ? 1 : 0) : -1
                Layout.row: root.downloadPage ? 0 : -1
                Layout.columnSpan: root.downloadPage && !authStatus.visible ? 2 : 1
                objectName: root.itemPrefix + "parseStatus"
                Layout.fillWidth: root.downloadPage || !statuses.sideBySide
                Layout.minimumWidth: 0
                Layout.preferredWidth: root.downloadPage ? 0 : implicitWidth
                horizontalAlignment: root.downloadPage ? Text.AlignRight : Text.AlignLeft
                visible: text.length > 0
                // The cancel button already describes cancellation.
                readonly property bool compactProgress: root.downloadPage && root.width < 620
                    && controller.fields.busy && !controller.fields.parseHint && !controller.fields.cancelling
                detail: compactProgress ? i18n.messages["download.fetching_info"] : ""
                Accessible.name: detail || text
                text: controller.fields.linkHint ? controller.fields.linkHint
                    : controller.fields.busy ? (controller.fields.parseHint || (controller.fields.cancelling
                        ? (root.downloadPage ? "" : i18n.messages["download.stop_parsing"])
                        : compactProgress ? i18n.messages["download.parse_compact"] : i18n.messages["download.fetching_info"]))
                    : error ? (root.recoverable ? "" : i18n.messages["download.parse_error"])
                    : partial ? i18n.messages["download.douyin_partial"]
                    : done ? (root.downloadPage ? "" : i18n.messages["download.parse_done"])
                    : controller.fields.clipboardHint || (controller.fields.cookieEnabled && !controller.fields.url.trim()
                        ? i18n.messages["download.cookie_waiting"] : "")
                readonly property bool error: ["FAILED", "TIMED_OUT"].indexOf(controller.fields.parseOutcome) !== -1
                readonly property bool done: controller.fields.parseOutcome === "SUCCEEDED" && controller.fields.ready
                readonly property bool partial: done && controller.fields.shareOnly === true
                wrapMode: controller.fields.linkHint ? Text.Wrap : Text.NoWrap
                role: "Caption"
                color: controller.fields.busy ? (root.downloadPage ? uiColors.secondary : uiColors.accent) : error ? uiColors.danger
                     : partial ? uiColors.warning : done ? uiColors.success : uiColors.secondary
                Behavior on color { ColorAnimation { duration: motion.fast } }
            }
            Rectangle {
                id: divider
                visible: statuses.sideBySide && !root.downloadPage
                implicitWidth: 1; implicitHeight: 14; color: uiColors.stroke
            }
            UiElidedText {
                id: authStatus
                Layout.column: root.downloadPage ? 0 : -1
                Layout.row: root.downloadPage ? 0 : -1
                objectName: root.toolAlert ? "" : root.itemPrefix + "cookieAuthStatus"
                visible: !root.toolAlert && !controller.fields.linkHint && text.length > 0
                text: root.downloadPage && controller.fields.cookieSummary ? controller.fields.cookieSummary : controller.fields.cookieAuthStatus
                detail: root.downloadPage ? controller.fields.cookieAuthStatus : ""
                Accessible.name: detail || text
                role: "Caption"
                Layout.fillWidth: !root.downloadPage
                Layout.minimumWidth: 0
                // Keep the site at a fixed distance from the switch. The
                // remaining space belongs to the action on the right.
                Layout.preferredWidth: root.inlineNotice ? root.statusExtent
                    : root.downloadPage ? Math.min(260, Math.floor(feedback.width * .64)) : implicitWidth
                Layout.alignment: (root.downloadPage ? Qt.AlignLeft : Qt.AlignRight) | Qt.AlignVCenter
                leftPadding: root.downloadPage ? (root.width < 540 ? 29 : 36) : 0
                horizontalAlignment: Text.AlignLeft
                Rectangle {
                    visible: root.downloadPage
                    anchors.verticalCenter: parent.verticalCenter
                    width: 1; height: 14; color: uiColors.stroke
                }
                elide: Text.ElideMiddle; maximumLineCount: 1
                readonly property bool verifying: root.downloadPage && controller.fields.busy
                    && controller.fields.cookieAuthSeverity === "neutral"
                color: verifying ? uiColors.secondary : root.cookieStatusColor
                UiGlyph {
                    objectName: root.itemPrefix + "authIndicator"
                    visible: root.downloadPage
                    name: controller.fields.cookieSignedIn ? "verified" : "info"
                    x: authStatus.leftPadding - 21
                    size: 16; tint: authStatus.color
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
        RowLayout {
            objectName: root.downloadPage ? "" : root.itemPrefix + "cookieNotice"
            visible: root.toolAlert
            Layout.fillWidth: true; Layout.minimumWidth: 0
            spacing: 10
            Rectangle {
                implicitWidth: 32; implicitHeight: 32; radius: 9
                color: Qt.alpha(root.cookieStatusColor, .12)
                UiGlyph {
                    anchors.centerIn: parent; name: "info"; size: 18
                    tint: root.cookieStatusColor
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 3
                UiElidedText {
                    objectName: root.toolAlert ? root.itemPrefix + "cookieAuthStatus" : ""
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    text: controller.fields.cookieAuthStatus
                    color: root.cookieStatusColor
                    font.weight: Font.DemiBold; elide: Text.ElideMiddle; maximumLineCount: 1
                }
                UiText {
                    objectName: root.toolAlert ? root.itemPrefix + "cookieAuthWarning" : ""
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    text: controller.fields.cookieAuthWarning
                    role: "Secondary"; color: uiColors.secondary; wrapMode: Text.Wrap
                }
            }
        }
    }
    RowLayout {
        id: notice
        objectName: root.downloadPage ? root.itemPrefix + "cookieNotice" : ""
        visible: !root.toolAlert && !controller.fields.linkHint && warning.text.length > 0
                 && (!root.downloadPage || !root.showAlert || root.recoverable)
        Layout.row: root.inlineNotice ? 2 : root.downloadPage || root.columns === 1 ? 3 : 2
        Layout.column: root.inlineNotice ? 2 : 0
        Layout.columnSpan: root.inlineNotice ? 1 : root.columns
        Layout.fillWidth: true; Layout.minimumWidth: 0
        Layout.leftMargin: root.recoverable ? (root.inlineNotice ? 6 : root.footerInset) : 0
        Layout.rightMargin: root.recoverable ? root.footerInset : 0
        Layout.topMargin: root.recoverable ? -root.rowSpacing : root.downloadPage ? 8 - root.rowSpacing : 0
        Layout.bottomMargin: root.recoverable ? (root.inlineNotice ? root.footerBottom : 12) : 0
        spacing: 8
        Rectangle {
            visible: root.inlineNotice
            implicitWidth: 3; implicitHeight: 3; radius: 1.5
            color: warning.color; opacity: 0.6
        }
        TextMetrics { id: explanationWidth; text: warning.text; font: warning.font }
        UiElidedText {
            id: warning
            objectName: root.toolAlert ? "" : root.itemPrefix + "cookieAuthWarning"
            Layout.fillWidth: true; Layout.minimumWidth: 0
            Layout.maximumWidth: root.inlineNotice ? Math.ceil(explanationWidth.advanceWidth) + 3 : Number.POSITIVE_INFINITY
            text: root.recoverable && controller.fields.cookieGuestAccess
                ? i18n.messages["download.cookie_guest_summary"]
                : controller.fields.cookieAuthWarning || controller.fields.cookieHint
            detail: root.recoverable ? controller.fields.cookieAuthWarning : ""
            Accessible.description: detail
            role: "Caption"; wrapMode: Text.Wrap; elide: Text.ElideNone
            color: root.recoverable && controller.fields.cookieGuestAccess ? authStatus.color
                 : root.recoverable || !controller.fields.cookieAuthWarning ? uiColors.secondary : uiColors.accent
        }
        Item { visible: root.inlineNotice; Layout.fillWidth: true; Layout.preferredWidth: 1 }
    }
}
