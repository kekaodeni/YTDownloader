import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: row
    required property var profile
    required property bool cookie
    property bool separator: false
    signal editRequested()
    signal deleteRequested()

    objectName: (cookie ? "cookieProfile-" : "customProfile-") + profile.id
    readonly property string sourceLabel: !cookie ? "" : profile.source === "file" ? "cookies.txt"
        : profile.browser ? profile.browser.charAt(0).toUpperCase() + profile.browser.slice(1) : i18n.messages["cookie.source_browser"]
    readonly property bool showSource: cookie && width >= 570
    Layout.fillWidth: true
    implicitHeight: Math.max(60, content.implicitHeight + 20)
    HoverHandler { id: hover }
    Rectangle {
        anchors.fill: parent; anchors.leftMargin: -8; anchors.rightMargin: -8
        color: theme.state.subtle; radius: 7
        opacity: hover.hovered ? .55 : 0
        Behavior on opacity { NumberAnimation { duration: motion.micro } }
    }
    RowLayout {
        id: content
        width: parent.width; anchors.verticalCenter: parent.verticalCenter; spacing: 12
        Rectangle {
            visible: row.cookie
            implicitWidth: 36; implicitHeight: 36; radius: 9
            color: theme.state.subtle
            UiText {
                anchors.centerIn: parent
                role: "CardTitle"; color: theme.state.secondary
                // Local initials avoid making any network requests for site icons.
                text: Array.from(row.profile.name.trim())[0]?.toUpperCase() || "•"
                Accessible.ignored: true
            }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0
            spacing: 4
            UiText {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: row.profile.name; font.weight: Font.DemiBold; wrapMode: Text.Wrap
            }
            UiText {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                visible: text.length > 0
                text: row.showSource ? row.profile.domain : row.profile.summary
                role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
            }
        }
        RowLayout {
            objectName: "cookieSource-" + row.profile.id
            visible: row.showSource
            Layout.fillWidth: false; Layout.preferredWidth: Math.round(row.width * .27); spacing: 8
            UiGlyph { name: row.profile.source === "file" ? "folder" : "browser"; size: 16 }
            UiText {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: row.sourceLabel; role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
            }
        }
        RowLayout {
            id: actions
            Layout.fillWidth: false
            readonly property bool compact: row.width < 450
            spacing: 8
            uniformCellSizes: true
            UiButton {
                objectName: (row.cookie ? "cookieEdit-" : "editProfile-") + row.profile.id
                Layout.fillWidth: true
                text: actions.compact ? "" : i18n.messages["common.edit"]
                hint: i18n.messages["common.edit"] + " · " + row.profile.name
                ToolTip.visible: actions.compact && hovered
                icon.source: assetsBase + "icons/edit_regular.svg"
                icon.width: 17; icon.height: 17
                implicitHeight: 36; leftPadding: 10; rightPadding: 10
                Accessible.name: hint
                onClicked: row.editRequested()
            }
            UiDeleteButton {
                objectName: (row.cookie ? "cookieDelete-" : "deleteProfile-") + row.profile.id
                Layout.fillWidth: true
                text: actions.compact ? "" : i18n.messages["common.delete"]
                hint: i18n.messages["common.delete"] + " · " + row.profile.name
                ToolTip.visible: actions.compact && hovered
                implicitHeight: 36; leftPadding: 10; rightPadding: 10
                Accessible.name: hint
                onClicked: row.deleteRequested()
            }
        }
    }
    Rectangle {
        visible: row.separator; height: 1; anchors.left: parent.left
        anchors.leftMargin: row.cookie ? 48 : 0
        anchors.right: parent.right; anchors.bottom: parent.bottom; color: theme.state.stroke
    }
}
