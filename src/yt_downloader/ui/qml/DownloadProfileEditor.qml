import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Dialog {
    id: profileEditor
    objectName: "downloadProfileEditor"
    property int surfaceRadius: 12
    parent: Overlay.overlay; modal: true; focus: true; closePolicy: Popup.CloseOnEscape
    width: Math.min(560, parent ? parent.width - 32 : 560)
    height: Math.min(720, parent ? parent.height - 36 : 720)
    x: parent ? (parent.width - width) / 2 : 0
    y: parent ? (parent.height - height) / 2 : 0
    padding: 0
    title: ""
    background: Rectangle {
        objectName: "profileEditorSurface"
        radius: profileEditor.surfaceRadius
        color: theme.state.elevated
        border.color: theme.state.stroke
    }
    Overlay.modal: UiDimmer { }
    opacity: 0; scale: motion.popupScale
    enter: UiPopupEnter { duration: motion.dialog }
    exit: UiPopupExit { }
    onRejected: settings.closeProfileEditor()
    property var restoreFocus
    function present() {
        restoreFocus = parent.Window.window.activeFocusItem
        open()
    }
    Component.onCompleted: if (settings.state.profileEditorOpen) present()
    onClosed: if (restoreFocus && restoreFocus.visible) restoreFocus.forceActiveFocus()
    Connections {
        target: settings
        function onChanged() {
            if (settings.state.profileEditorOpen && !profileEditor.visible) profileEditor.present()
            else if (!settings.state.profileEditorOpen && profileEditor.visible) profileEditor.close()
        }
    }
    contentItem: ColumnLayout {
        spacing: 0
        Item {
            objectName: "profileEditorHeader"
            Layout.fillWidth: true
            Layout.preferredHeight: 66
            UiText {
                anchors.left: parent.left; anchors.right: parent.right
                anchors.leftMargin: 24; anchors.rightMargin: 24
                anchors.verticalCenter: parent.verticalCenter
                text: i18n.messages["settings.custom_profile_editor"]; role: "SectionTitle"
            }
        }
        UiScrollView {
            id: profileEditorBody
            objectName: "profileEditorBody"
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.leftMargin: 24; Layout.rightMargin: 24
            clip: true; contentWidth: availableWidth; contentHeight: form.implicitHeight
            ColumnLayout { id: form; width: profileEditorBody.availableWidth; spacing: 14
            SettingField { Layout.fillWidth: true; label: i18n.messages["settings.name"]
                UiField { objectName: "profileNameInput"; Layout.fillWidth: true; text: settings.state.profileDraftName; placeholderText: i18n.messages["settings.profile_name_placeholder"]; onTextEdited: settings.editProfileField("name", text) }
            }
            SettingField { Layout.fillWidth: true; label: i18n.messages["settings.download_content"]
                UiCombo { objectName: "profileContentMode"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.download_content"]; model: [i18n.messages["settings.content_video_audio"], i18n.messages["settings.content_video"], i18n.messages["settings.content_audio"]]; property var values: ["video_audio", "video_only", "audio_only"]; currentIndex: values.indexOf(settings.state.profileDraftContentMode); onActivated: settings.editProfileField("content_mode", values[currentIndex]) }
            }
            SettingField { Layout.fillWidth: true; label: i18n.messages["download.quality"]
                UiCombo { objectName: "profileQuality"; Layout.fillWidth: true; accessibleName: i18n.messages["download.quality"]; model: [i18n.messages["settings.quality_recommended"], i18n.messages["settings.quality_highest"], "2160p", "1440p", "1080p", "720p"]; property var values: ["recommended", "highest", "2160p", "1440p", "1080p", "720p"]; currentIndex: values.indexOf(settings.state.profileDraftQuality); onActivated: settings.editProfileField("quality_tier", values[currentIndex]) }
            }
            SettingField { Layout.fillWidth: true; label: i18n.messages["settings.video_codec"]
                UiCombo { objectName: "profileCodec"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.video_codec"]; model: [i18n.messages["settings.codec_auto"], "AV1", "VP9", "H.264"]; property var values: ["auto", "av1", "vp9", "h264"]; currentIndex: values.indexOf(settings.state.profileDraftCodec); onActivated: settings.editProfileField("codec_preference", values[currentIndex]) }
            }
            GridLayout { Layout.fillWidth: true; columns: 2; columnSpacing: 12; rowSpacing: 0
                SettingField { Layout.fillWidth: true; label: i18n.messages["settings.audio_format"]
                    UiCombo { objectName: "profileAudioCodec"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.audio_format"]; model: [i18n.messages["settings.audio_original"], "M4A", "MP3", "Opus", "FLAC"]; property var values: ["original", "m4a", "mp3", "opus", "flac"]; currentIndex: values.indexOf(settings.state.profileDraftAudioCodec); onActivated: settings.editProfileField("audio_codec", values[currentIndex]) }
                }
                SettingField { Layout.fillWidth: true; label: i18n.messages["settings.audio_quality"]
                    UiCombo { objectName: "profileAudioQuality"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.audio_quality"]; model: [i18n.messages["settings.audio_original_short"], "320 kbps", "256 kbps", "192 kbps", "128 kbps"]; property var values: ["original", "320", "256", "192", "128"]; currentIndex: values.indexOf(settings.state.profileDraftAudioQuality); onActivated: settings.editProfileField("audio_quality", values[currentIndex]) }
                }
            }
            RowLayout { Layout.fillWidth: true; spacing: 20
                UiSwitch { objectName: "profileSubtitleEnabled"; text: i18n.messages["settings.subtitle_download"]; checked: settings.state.profileDraftSubtitleEnabled; onToggled: settings.editProfileField("subtitle_enabled", checked) }
                UiSwitch { objectName: "profileSubtitleAuto"; text: i18n.messages["settings.subtitle_auto"]; enabled: settings.state.profileDraftSubtitleEnabled; checked: settings.state.profileDraftSubtitleAuto; onToggled: settings.editProfileField("subtitle_auto", checked) }
            }
            SettingField { Layout.fillWidth: true; label: i18n.messages["settings.subtitle_format"]
                UiCombo { objectName: "profileSubtitleFormat"; Layout.fillWidth: true; accessibleName: i18n.messages["settings.subtitle_format"]; model: ["SRT", "VTT"]; property var values: ["srt", "vtt"]; currentIndex: values.indexOf(settings.state.profileDraftSubtitleFormat); enabled: settings.state.profileDraftSubtitleEnabled; onActivated: settings.editProfileField("subtitle_format", values[currentIndex]) }
            }
            UiSwitch { objectName: "profileSubtitleEmbed"; text: i18n.messages["settings.subtitle_embed"]; enabled: settings.state.profileDraftSubtitleEnabled; checked: settings.state.profileDraftSubtitleEmbed; onToggled: settings.editProfileField("subtitle_embed", checked) }
            UiText { objectName: "profileEditorMessage"; Layout.fillWidth: true; visible: text.length > 0; text: i18n.sourceText(settings.state.profileMessage); role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
            }
        }
        RowLayout {
            objectName: "profileEditorActions"
            Layout.fillWidth: true
            Layout.leftMargin: 24; Layout.rightMargin: 24
            Layout.topMargin: 20; Layout.bottomMargin: 24
            spacing: 8
            Item { Layout.fillWidth: true }
            UiButton { objectName: "profileEditorCancel"; text: i18n.messages["common.cancel"]; onClicked: settings.closeProfileEditor() }
            UiButton { objectName: "saveProfile"; text: i18n.messages["common.save"]; appearance: "primary"; onClicked: settings.saveProfile() }
        }
    }
}
