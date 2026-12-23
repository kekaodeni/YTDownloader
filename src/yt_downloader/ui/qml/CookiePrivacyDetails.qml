import QtQuick
import QtQuick.Layouts

// Keep the text laid out at its final width. Only the reveal and the space
// above the profiles change, including when the user reverses mid-animation.
Item {
    id: details
    objectName: "cookiePrivacyDetails"
    required property bool expanded
    property real reveal: expanded ? 1 : 0
    Behavior on reveal {
        enabled: !motion.reduced
        NumberAnimation { duration: motion.movement; easing.type: motion.easing }
    }
    Layout.fillWidth: true
    implicitHeight: Math.round((topics.implicitHeight + 38) * reveal)
    visible: expanded || reveal > 0
    clip: reveal < 1
    opacity: reveal

    Rectangle {
        width: parent.width; height: 1
        color: theme.state.stroke
    }
    component Topic: RowLayout {
        id: topic
        required property string symbol
        required property string key
        required property string labelName
        Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.preferredWidth: 0
        Layout.alignment: Qt.AlignTop
        spacing: 10
        UiGlyph {
            Layout.alignment: Qt.AlignTop; Layout.topMargin: 1
            name: topic.symbol; size: 18; tint: theme.state.accent
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 4
            UiText {
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: i18n.messages[topic.key + "_title"]
                role: "CardTitle"; wrapMode: Text.Wrap
            }
            UiText {
                objectName: topic.labelName
                Layout.fillWidth: true; Layout.minimumWidth: 0
                text: i18n.messages[topic.key]
                role: "Secondary"; color: theme.state.secondary
                wrapMode: Text.Wrap; lineHeight: 1.22
            }
        }
    }

    GridLayout {
        id: topics
        y: 16; width: parent.width
        columns: width >= 680 ? 2 : 1
        columnSpacing: 36; rowSpacing: 16
        Topic { symbol: "browser"; key: "cookie.privacy_read"; labelName: "privacyRead" }
        Topic { symbol: "preferences"; key: "cookie.privacy_disable"; labelName: "privacyDisable" }
        Topic { symbol: "folder"; key: "cookie.privacy_storage"; labelName: "privacyStorage" }
        Topic { symbol: "shield"; key: "cookie.privacy_safety"; labelName: "privacySafety" }
    }
}
