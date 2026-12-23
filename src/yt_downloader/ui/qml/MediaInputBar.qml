import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ColumnLayout {
    id: root
    required property var controller
    property alias resultHost: resultSlot
    property real resultWidth: 0
    property string itemPrefix: ""
    readonly property alias focusOutset: urlField.focusOutset
    readonly property bool showAlert: controller.state.cookieAuthInvalid && controller.state.cookieAuthWarning.length > 0
    readonly property bool locked: controller.state.toolBusy === true
    Layout.fillWidth: true; Layout.minimumWidth: 0
    spacing: 9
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
        reparseWidth.advanceWidth + (showParseIcon ? 56 : 30), manageCookie.implicitWidth + 2)))
    TextMetrics { id: stopWidth; text: i18n.messages["download.stop_parsing"]; font: parseAction.font }
    TextMetrics { id: reparseWidth; text: i18n.messages["download.reparse"]; font: parseAction.font }
        GridLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; columnSpacing: 10; rowSpacing: 10
            columns: root.width < 360 ? 1 : 2
            UiField {
                id: urlField; parsing: controller.state.busy; objectName: root.itemPrefix + "urlInput"
                Layout.fillWidth: true; Layout.minimumWidth: 0; implicitHeight: root.actionHeight
                // In a compact window, reserve space for the website and video ID
                // before spending it on a decorative glyph or a common prefix.
                readonly property bool compactUrl: width < 255
                leftPadding: compactUrl ? 12 : 42
                elideWhenInactive: true
                abbreviatedText: compactUrl ? text.replace(/^https:\/\/(www\.)?/i, "") : text
                ToolButton {
                    visible: !urlField.compactUrl
                    width: 32; height: 32; x: 6; anchors.verticalCenter: parent.verticalCenter
                    enabled: false; Accessible.ignored: true; padding: 0
                    icon.source: assetsBase + "icons/link_regular.svg"; icon.width: 19; icon.height: 19
                    icon.color: urlField.activeFocus ? theme.state.accent : theme.state.muted
                    background: null
                }
                placeholderText: i18n.messages["download.url_placeholder"]
                text: controller.state.url
                enabled: !controller.state.busy && !root.locked
                Accessible.name: i18n.messages["download.url_placeholder"]
                onTextChanged: controller.setField("url", text)
                onAccepted: controller.requestParse()
                UiFlowLine {
                    objectName: root.itemPrefix + "parseLight"
                    anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                    anchors.leftMargin: 6; anchors.rightMargin: 6; anchors.bottomMargin: 1
                    delayed: true; busy: controller.state.busy
                }
                rightPadding: (clearUrl.visible ? 40 : linkShortcut.visible ? 68 : 12) + resultSlot.width
                UiText {
                    id: linkShortcut
                    visible: !urlField.activeFocus && !urlField.text.length && !root.locked
                             && urlField.width > placeholderMetrics.advanceWidth + 126
                    anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                    text: "Ctrl+L"; role: "Caption"; color: theme.state.muted
                    Accessible.ignored: true
                    TextMetrics { id: placeholderMetrics; font: urlField.font; text: urlField.placeholderText }
                }
                Item {
                    id: resultSlot
                    anchors.right: parent.right; anchors.rightMargin: 4
                    anchors.verticalCenter: parent.verticalCenter
                    width: root.resultWidth; height: parent.height
                    Rectangle {
                        visible: resultSlot.width > 0
                        anchors.verticalCenter: parent.verticalCenter
                        width: 1; height: 20; color: theme.state.stroke
                    }
                }
                UiButton {
                    id: clearUrl
                    objectName: root.itemPrefix + "clearUrl"
                    width: 32; height: 32; padding: 0; leftPadding: 0; rightPadding: 0
                    anchors.right: resultSlot.left; anchors.rightMargin: 2; anchors.verticalCenter: parent.verticalCenter
                    visible: urlField.text.length > 0
                    icon.source: assetsBase + "icons/dismiss_regular.svg"
                    icon.width: 16; icon.height: 16
                    hint: i18n.messages["download.link_clear"]
                    appearance: "quiet"
                    onClicked: { controller.setField("url", ""); urlField.forceActiveFocus() }
                }
            }
            UiButton {
                id: parseAction
                Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
                objectName: root.itemPrefix + "parseButton"
                Layout.preferredWidth: root.actionWidth; Layout.minimumWidth: root.actionWidth
                TextMetrics { id: parseWidth; text: i18n.messages["download.cancel_parse"]; font: parseAction.font }
                icon.source: !controller.state.busy && root.showParseIcon ? assetsBase + "icons/parse_regular.svg" : ""
                icon.width: 16; icon.height: 16
                text: !controller.state.busy && controller.state.cookieAuthInvalid ? i18n.messages["download.reparse"] : controller.state.parseText
                appearance: controller.state.busy || controller.state.panelOpen ? "normal" : "primary"; implicitHeight: root.actionHeight
                enabled: !controller.state.cancelling && !root.locked
                onClicked: controller.requestParse()
            }
        }
        GridLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; columnSpacing: 8; rowSpacing: 8
            columns: root.width < 670 ? 2 : 4
            UiText {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                visible: !root.showAlert || controller.state.busy || error
                Layout.columnSpan: root.showAlert ? (root.width < 670 ? 2 : 4) : 1
                text: controller.state.busy ? (controller.state.parseHint || (controller.state.cancelling ? i18n.messages["download.stop_parsing"] : i18n.messages["download.fetching_info"]))
                      : error ? i18n.messages["download.parse_error"]
                      : done ? i18n.messages["download.parse_done"]
                      : controller.state.clipboardHint || (controller.state.cookieEnabled && !controller.state.url.trim()
                        ? i18n.messages["download.cookie_waiting"] : "")
                readonly property bool error: ["FAILED", "TIMED_OUT"].indexOf(controller.state.parseOutcome) !== -1
                readonly property bool done: controller.state.parseOutcome === "SUCCEEDED" && controller.state.ready
                elide: Text.ElideRight; role: "Caption"
                color: controller.state.busy ? theme.state.accent : error ? theme.state.danger : done ? theme.state.success : theme.state.secondary
                Behavior on color { ColorAnimation { duration: motion.fast } }
                ToolTip.visible: infoHover.hovered && truncated
                ToolTip.text: text
                HoverHandler { id: infoHover }
            }
            UiText {
                objectName: root.showAlert ? "" : root.itemPrefix + "cookieAuthStatus"
                visible: !root.showAlert && (root.width < 670 || text.length > 0)
                text: controller.state.cookieAuthStatus
                role: "Caption"
                Layout.fillWidth: true; wrapMode: Text.Wrap
                color: controller.state.cookieAuthSeverity === "success" ? theme.state.success : controller.state.cookieAuthSeverity === "error" ? theme.state.danger : theme.state.secondary
            }
            Item { Layout.fillWidth: true; visible: !root.showAlert && root.width >= 670 }
            RowLayout {
                objectName: root.itemPrefix + "cookieNotice"
                visible: root.showAlert
                Layout.columnSpan: root.width < 670 ? 2 : 3
                Layout.fillWidth: true; Layout.minimumWidth: 0
                Layout.rightMargin: root.width < 670 ? 0 : 12
                spacing: 10
                Rectangle {
                    implicitWidth: 32; implicitHeight: 32; radius: 9
                    color: Qt.alpha(theme.state.dark ? "#ffc665" : "#c67700", .12)
                    UiGlyph {
                        anchors.centerIn: parent; name: "info"; size: 18
                        tint: theme.state.dark ? "#ffc665" : "#955300"
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 3
                    UiText {
                        objectName: root.showAlert ? root.itemPrefix + "cookieAuthStatus" : ""
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        text: controller.state.cookieAuthStatus
                        color: controller.state.ready ? theme.state.text : theme.state.danger
                        font.weight: Font.DemiBold; wrapMode: Text.Wrap
                    }
                    UiText {
                        objectName: root.showAlert ? root.itemPrefix + "cookieAuthWarning" : ""
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        text: controller.state.cookieAuthWarning
                        role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                    }
                }
            }
            RowLayout {
                Layout.columnSpan: root.width < 670 ? 2 : 1
                Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
                spacing: 8
                UiSwitch {
                    id: cookieToggle
                    objectName: root.itemPrefix + "useCookieSwitch"
                    // Reserve the switch track and gap before choosing the label.
                    // A long translation must not push the action column out of bounds.
                    TextMetrics { id: toggleLabel; text: i18n.messages["download.use_cookie"]; font: cookieToggle.font }
                    font.family: theme.fontFamily("Body", toggleLabel.text)
                    readonly property bool compactLabel: toggleLabel.advanceWidth + 68 + root.actionWidth > root.width
                    text: compactLabel ? "Cookie" : toggleLabel.text
                    Accessible.name: toggleLabel.text
                    ToolTip.visible: compactLabel && hovered
                    ToolTip.delay: 700
                    ToolTip.text: toggleLabel.text
                    enabled: !controller.state.busy && !root.locked
                    checked: controller.state.cookieEnabled
                    onToggled: controller.setCookieEnabled(checked)
                }
                UiButton {
                    id: manageCookie
                    implicitHeight: root.actionHeight
                    Layout.preferredWidth: root.actionWidth
                    Layout.minimumWidth: root.actionWidth
                    objectName: root.itemPrefix + "cookieManagementButton"
                    text: i18n.messages["download.manage_cookie"]
                    enabled: !controller.state.busy && !root.locked
                    onClicked: shell.openCookieSettings()
                }
            }

        }
        UiText {
            objectName: root.showAlert ? "" : root.itemPrefix + "cookieAuthWarning"
            Layout.fillWidth: true; Layout.minimumWidth: 0
            visible: !root.showAlert && text.length > 0
            text: controller.state.cookieAuthWarning || controller.state.cookieHint
            role: "Caption"; wrapMode: Text.Wrap
            color: controller.state.cookieAuthWarning ? theme.state.accent : theme.state.secondary
        }
}
