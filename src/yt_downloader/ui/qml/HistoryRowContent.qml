import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// The delegate itself keeps selection, pointer handling and cover requests.
// Incubate just the visual content in long histories.
RowLayout {
    id: content
    required property var item
    required property bool compact
    required property real manageProgress
    required property color surface
    signal openMenu(Item button)
    spacing: content.compact ? 10 : 18
    Item {
        Layout.preferredWidth: content.compact ? 72 : 104
        Layout.preferredHeight: content.compact ? 60 : 66
        Thumbnail {
            id: historyCover
            surround: content.surface
            decodeExtent: Math.max(parent.width, parent.height)
            objectName: "historyCover-" + item.id
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height * sourceAspectRatio)
            height: width / sourceAspectRatio
            imageFillMode: Image.PreserveAspectFit
            source: item.thumbnail; placeholder: i18n.messages["thumbnail.video"]
        }
    }
    ColumnLayout { Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 6
        UiElidedText { role: "CardTitle"; objectName: "historyTitle-" + item.id; Layout.fillWidth: true; text: item.title; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
        UiText { objectName: "historySubtitle-" + item.id; Layout.fillWidth: true; text: item.subtitle + (item.date && /^\d{4}-\d{2}-\d{2}/.test(item.date) ? "    ·    " + item.date.slice(0, 10) : ""); role: "Secondary"; color: uiColors.muted; elide: Text.ElideRight }
        UiText { objectName: "historyStatusMobile-" + item.id; visible: content.compact; text: i18n.messages[item.statusKey]; role: "Caption"; color: uiColors.secondary }
    }
    Rectangle {
        visible: !content.compact
        readonly property color tone: item.statusCode === "COMPLETED" ? uiColors.success
            : item.statusCode === "FAILED" ? uiColors.danger
            : item.deletable ? uiColors.secondary : uiColors.accent
        implicitHeight: 26; implicitWidth: statusLabel.implicitWidth + 22
        radius: 13; color: Qt.tint(uiColors.surface, Qt.alpha(tone, .085))
        UiText {
            id: statusLabel; objectName: "historyStatus-" + item.id; anchors.centerIn: parent
            text: i18n.messages[item.statusKey]; role: "Caption"; color: parent.tone
        }
    }
    // Share a single trailing slot with the row actions, just
    // like TaskCard. Switching modes never rewraps a title.
    Item {
        implicitWidth: 34; implicitHeight: 34
        CheckBox {
            id: selectCheck
            objectName: "historySelect-" + item.id
            anchors.fill: parent
            visible: history.fields.managing || opacity > 0
            enabled: history.fields.managing && item.deletable
            opacity: content.manageProgress
            checked: item.checked
            padding: 0; leftPadding: 8
            Accessible.name: i18n.messages["action.select_item"].replace("{title}", item.title)
            onClicked: history.toggle(item.id)
            indicator: UiCheckIndicator {
                control: selectCheck
                objectName: "historyCheckboxIndicator-" + item.id
                implicitWidth: 18; implicitHeight: 18
            }
            contentItem: Item { }
        }
        UiButton {
            objectName: "historyRowMore-" + item.id
            anchors.fill: parent
            enabled: !history.fields.managing
            visible: enabled || opacity > 0
            opacity: 1 - content.manageProgress
            implicitWidth: 34; implicitHeight: 34
            leftPadding: 5; rightPadding: 5; appearance: "quiet"
            icon.source: iconsBase + "more_regular.svg"
            Accessible.name: i18n.messages["common.more"] + " " + item.title
            onClicked: {
                history.prepareContext(item.id)
                content.openMenu(this)
            }
        }
    }
}
