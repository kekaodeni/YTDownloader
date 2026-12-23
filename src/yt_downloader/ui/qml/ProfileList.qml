import QtQuick
import QtQuick.Layouts

SettingCard {
    id: list
    required property bool cookie
    readonly property var entries: cookie ? cookies.state.profileCards : settings.state.customProfiles
    objectName: cookie ? "cookieProfiles" : "downloadProfilesSection"
    Layout.fillWidth: true
    SettingHeader {
        title: i18n.messages[list.cookie ? "settings.saved_cookies" : "settings.custom_profiles"]
        iconName: list.cookie ? "account" : "preferences"
        labelSpace: 188
        UiButton {
            objectName: list.cookie ? "newCookieProfile" : "newDownloadProfile"
            appearance: "primary"
            icon.source: assetsBase + "icons/plus_regular.svg"
            icon.width: 16; icon.height: 16
            text: i18n.messages[list.cookie ? "settings.cookie_new" : "settings.new_profile"].replace(/^\+\s*/, "")
            onClicked: if (list.cookie) cookies.newProfile(); else settings.newProfile()
        }
    }
    UiText {
        visible: list.entries.length === 0
        objectName: list.cookie ? "emptyCookieProfiles" : "emptyDownloadProfiles"
        Layout.fillWidth: true; Layout.leftMargin: 48
        text: i18n.messages[list.cookie ? "common.none_configured" : "settings.empty_profiles"]
        role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
    }
    ColumnLayout {
        visible: list.entries.length > 0
        Layout.fillWidth: true; Layout.topMargin: 6; Layout.bottomMargin: -6
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: theme.state.stroke }
        Repeater {
            model: list.entries
            delegate: ProfileRow {
                required property var modelData
                required property int index
                cookie: list.cookie; profile: modelData
                separator: index < list.entries.length - 1
                onEditRequested: if (cookie) cookies.editProfile(index); else settings.editProfile(profile.id)
                onDeleteRequested: if (cookie) cookies.requestDelete(index); else settings.deleteProfile(profile.id)
            }
        }
    }
}
