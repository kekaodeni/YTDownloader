import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Keep the same format columns and action slot while details open below.
Item {
    id: root
    required property bool compact
    required property bool inlineAction
    readonly property alias actionSlot: slot
    readonly property bool photos: download.fields.imageCount > 0
    readonly property bool stacked: width < 580
    readonly property real infoX: cover.width + (stacked ? 12 : compact ? 26 : 20)
    readonly property real headingHeight: Math.max(cover.height, titleInfo.implicitHeight)
    readonly property string displayTitle: !download.fields.collection && download.fields.filename
            && download.fields.filename !== download.fields.originalFilename ? download.fields.filename : download.fields.title
    implicitHeight: photos ? headingHeight
        : stacked ? headingHeight + 12 + formatSettings.implicitHeight
        : Math.max(cover.height, titleInfo.implicitHeight + 12 + formatSettings.implicitHeight)

    Thumbnail {
        id: cover
        objectName: "resultCover"
        // Reserve the largest cover allocation once. Crossing a layout
        // breakpoint shouldn't cancel and decode the same picture twice.
        decodeExtent: 320
        width: root.stacked ? Math.min(192, Math.max(120, Math.round(root.width * .36)))
               : Math.min(320, 16 * Math.round(root.width / (root.compact ? 52 : 48)))
        height: width * 9 / 16
        radius: 10
        imageFillMode: Image.PreserveAspectFit
        source: download.fields.thumbnail
        pending: download.fields.thumbnailPending
        Rectangle {
            visible: !root.photos && !download.fields.collection && duration.text.length > 0
            anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 9
            width: duration.implicitWidth + 16; height: duration.implicitHeight + 5
            radius: 6; color: "#b40b182b"
            UiText {
                id: duration
                anchors.centerIn: parent
                role: "Caption"; color: "white"; font.weight: Font.DemiBold
                text: download.fields.durationText
            }
        }
    }
    RowLayout {
        id: titleInfo
        x: root.infoX
        y: root.stacked || root.photos ? Math.max(0, (cover.height - implicitHeight) / 2) : 0
        width: Math.max(1, root.width - x)
        spacing: 4
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 0
            spacing: root.compact ? 8 : 4
            UiElidedText {
                objectName: "videoTitle"; Layout.fillWidth: true; Layout.minimumWidth: 0
                text: root.displayTitle
                detail: download.fields.title
                role: root.stacked ? "CardTitle" : "SectionTitle"
                font.pointSize: root.compact ? 15.75 : theme.fontSize(role)
                wrapMode: Text.Wrap; maximumLineCount: 2
            }
            UiElidedText {
                objectName: "resultMetadata"; Layout.fillWidth: true; Layout.minimumWidth: 0
                text: root.photos || download.fields.collection ? download.fields.meta
                    : [download.fields.channel, root.compact ? download.fields.outputSummary : ""].filter(Boolean).join("    ·    ")
                detail: download.fields.technical
                color: uiColors.muted; role: root.compact ? "Body" : "Secondary"
                maximumLineCount: 1; visible: text.length > 0
            }
            UiText {
                Layout.fillWidth: true; Layout.topMargin: 6; visible: root.photos
                text: download.fields.imageCount > 1 ? i18n.messages["download.photo_album"] : i18n.messages["download.photo_single"]
                role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap
            }
        }
        UiButton {
            objectName: "collapseResult"; appearance: "quiet"
            Layout.alignment: Qt.AlignTop
            implicitWidth: 32; implicitHeight: 32; leftPadding: 6; rightPadding: 6
            icon.source: iconsBase + (uiColors.dark ? "chevron_down_dark.svg" : "chevron_down_light.svg")
            icon.width: 14; icon.height: 14; icon.color: uiColors.muted
            rotation: 180
            hint: i18n.messages["common.close"]
            onClicked: download.setPanelOpen(false)
        }
    }
    ColumnLayout {
        id: formatSettings
        visible: !root.photos
        x: root.stacked ? 0 : root.infoX
        y: root.height - implicitHeight
        width: Math.max(1, root.width - x)
        spacing: 6
        GridLayout {
            Layout.fillWidth: true
            columns: root.inlineAction ? 3 : width < 340 ? 1 : 2
            rowSpacing: 8
            columnSpacing: 13
            ColumnLayout {
                Layout.fillWidth: true; Layout.preferredWidth: 180; Layout.minimumWidth: 0; spacing: 7
                UiText { text: i18n.messages["download.content"]; role: "Secondary"; color: uiColors.muted }
                UiCombo { flat: true; implicitHeight: 42; objectName: "modeCombo"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.content"]; model: [i18n.messages["download.mode.video_audio"], i18n.messages["download.mode.video_only"], i18n.messages["download.mode.audio_only"]]; valueIndex: ["video_audio", "video_only", "audio_only"].indexOf(download.fields.mediaMode); onActivated: download.selectMode(["video_audio", "video_only", "audio_only"][currentIndex]) }
            }
            ColumnLayout {
                Layout.fillWidth: true; Layout.preferredWidth: root.compact ? 205 : 260; Layout.minimumWidth: 0; spacing: 7
                UiText { objectName: "collectionQualityLabel"; text: download.fields.mediaMode === "audio_only" ? i18n.messages["download.audio_format"] : download.fields.collection && download.fields.collectionQualityMode !== "RESOLVED_COMMON_FORMATS" ? i18n.messages["download.batch_quality"] : i18n.messages["download.quality"]; role: "Secondary"; color: uiColors.muted }
                UiCombo {
                    flat: true; implicitHeight: 42
                    Accessible.description: qualityHelp.text
                    ToolTip.visible: root.compact && hovered && !popup.visible
                    ToolTip.delay: 650
                    ToolTip.text: qualityHelp.text
                    objectName: download.fields.collection ? "collectionQualityCombo" : "formatCombo"; visible: download.fields.mediaMode !== "audio_only"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: download.fields.collection && download.fields.collectionQualityMode !== "RESOLVED_COMMON_FORMATS" ? i18n.messages["download.batch_quality"] : i18n.messages["download.quality"]; model: download.fields.collection ? download.fields.collectionQualityLabels : download.fields.formats; valueIndex: download.fields.collection ? download.fields.collectionQualityIndex : download.fields.formatIndex; onActivated: download.fields.collection ? download.selectCollectionQuality(currentIndex) : download.selectFormat(currentIndex) }
                UiCombo { flat: true; implicitHeight: 42; objectName: "audioCodecCombo"; visible: download.fields.mediaMode === "audio_only"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.audio_format"]; model: [i18n.messages["download.audio_original_recommended"], "M4A", "MP3", "Opus", "FLAC"]; valueIndex: ["original", "m4a", "mp3", "opus", "flac"].indexOf(download.fields.audioCodec); onActivated: download.selectAudio(["original", "m4a", "mp3", "opus", "flac"][currentIndex], download.fields.audioQuality) }
            }
            Item {
                id: slot
                visible: root.inlineAction
                Layout.alignment: Qt.AlignBottom
                Layout.leftMargin: root.width > 850 ? 15 : 0
                Layout.preferredHeight: 42
                Layout.preferredWidth: Math.min(200, Math.max(144, root.width * .19))
            }
        }
        UiText {
            id: qualityHelp
            objectName: "formatSelectionHint"; Layout.fillWidth: true
            visible: !root.compact && download.fields.mediaMode !== "audio_only" && !download.fields.collection
            text: download.fields.qualityAuto ? i18n.messages["download.quality_auto_hint"] : i18n.messages["download.quality_selected_hint"]
            role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap
        }
    }
}
