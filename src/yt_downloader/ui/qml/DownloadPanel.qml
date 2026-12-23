import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Inline ListView header. The action row has one instance and is pinned
// only while its natural position lies below the visible viewport.
Item {
    id: panel
    objectName: "downloadPanel"
    required property var view
    required property var anchorController
    required property var wheelController
    readonly property bool opened: download.state.panelOpen && !download.state.busy
    readonly property int inset: width < 530 ? 12 : 20
    readonly property real naturalHeight: videoPanel.implicitHeight + inset * 2 + footer.height
    property real reveal: opened ? 1 : 0
    visible: opened || reveal > 0
    enabled: opened
    clip: reveal < 1
    height: naturalHeight * reveal
    opacity: Math.min(1, reveal * 1.4)
    Behavior on reveal {
        NumberAnimation { duration: panel.opened ? motion.sheet : motion.standard; easing.type: motion.easing }
    }
    // Wait for the collapsed frame to reach the screen. Reopening the
    // result or navigating away must also release an interrupted submission.
    property bool waitingForCollapse: false
    function settleSubmission() {
        if (!waitingForCollapse) return
        waitingForCollapse = false
        download.submissionSettled()
    }
    Connections {
        target: download
        function onSubmissionStarted() { panel.waitingForCollapse = true }
        function onSubmissionSettled() { panel.waitingForCollapse = false }
    }
    Connections {
        target: panel.Window.window
        enabled: panel.waitingForCollapse && !panel.visible
        function onFrameSwapped() { panel.settleSubmission() }
    }
    onOpenedChanged: {
        if (opened) settleSubmission()
        if (!view || !anchorController) return
        wheelController.stop()
        view.cancelFlick()
        anchorController.takeControl()
        if (opened) anchorController.positionAt(view.headerItem)
    }
    Connections {
        target: panel.Window.window
        enabled: panel.opened
        function onActiveFocusItemChanged() {
            const focused = target.activeFocusItem
            if (!focused || !focused.visualFocus) return
            let ancestor = focused
            while (ancestor && ancestor !== panel && ancestor !== footer) ancestor = ancestor.parent
            if (!ancestor) return
            const v = panel.view
            const top = focused.mapToItem(v, 0, 0).y
            const limit = v.height - (ancestor === footer ? 0 : footer.height)
            const delta = top < 0 ? top - 6 : Math.max(0, top + focused.height + 6 - limit)
            if (delta) panel.wheelController.move(delta, true)
        }
    }
    UiCard {
        objectName: "videoPanel"
        width: parent.width; height: panel.naturalHeight
        ColumnLayout {
            id: videoPanel
            x: panel.inset; y: panel.inset; width: parent.width - panel.inset * 2
            spacing: 10
            // Compute the two responsive arrangements from available width only.
            // Title wrapping and format hints can change height without feeding
            // back into the column count or reparenting focused controls.
            Item {
                id: mediaGrid
                Layout.fillWidth: true; Layout.minimumWidth: 0
                readonly property bool stacked: videoPanel.width < 580
                readonly property real infoX: cover.width + (stacked ? 12 : 20)
                readonly property real headingHeight: Math.max(cover.height, titleInfo.implicitHeight)
                implicitHeight: stacked ? headingHeight + 12 + formatSettings.implicitHeight
                    : Math.max(cover.height, titleInfo.implicitHeight + 12 + formatSettings.implicitHeight)
                Thumbnail {
                    id: cover
                    objectName: "resultCover"
                    width: mediaGrid.stacked
                        ? Math.min(192, Math.max(120, Math.round(videoPanel.width * .36)))
                        : Math.min(320, 16 * Math.round(videoPanel.width / 48))
                    height: width * 9 / 16
                    source: download.state.thumbnail
                    pending: download.state.thumbnailPending
                }
                RowLayout {
                    id: titleInfo
                    x: mediaGrid.infoX
                    y: mediaGrid.stacked ? Math.max(0, (cover.height - implicitHeight) / 2) : 0
                    width: Math.max(1, videoPanel.width - x)
                    ColumnLayout {
                        Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 4
                        UiText { objectName: "videoTitle"; Layout.fillWidth: true; text: download.state.title; role: mediaGrid.stacked ? "CardTitle" : "SectionTitle"; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                        UiText { Layout.fillWidth: true; text: download.state.meta; color: theme.state.secondary; role: "Secondary"; elide: Text.ElideRight }
                    }
                    UiButton {
                        objectName: "collapseResult"; appearance: "quiet"
                        Layout.alignment: Qt.AlignTop
                        implicitWidth: 32; implicitHeight: 32; leftPadding: 6; rightPadding: 6
                        icon.source: assetsBase + (theme.state.dark ? "icons/chevron_down_dark.svg" : "icons/chevron_down_light.svg")
                        icon.width: 14; icon.height: 14
                        rotation: 180
                        hint: i18n.messages["common.close"]
                        onClicked: download.setPanelOpen(false)
                    }
                }
                ColumnLayout {
                    id: formatSettings
                    x: mediaGrid.stacked ? 0 : mediaGrid.infoX
                    y: mediaGrid.height - implicitHeight
                    width: Math.max(1, videoPanel.width - x)
                    spacing: 6
                    GridLayout {
                        Layout.fillWidth: true
                        columns: width < 340 ? 1 : 2
                        rowSpacing: 8
                        columnSpacing: 12
                        ColumnLayout {
                            Layout.fillWidth: true; Layout.preferredWidth: 180; Layout.minimumWidth: 0; spacing: 4
                            UiText { text: i18n.messages["download.content"]; role: "Caption" }
                            UiCombo { objectName: "modeCombo"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.content"]; model: [i18n.messages["download.mode.video_audio"], i18n.messages["download.mode.video_only"], i18n.messages["download.mode.audio_only"]]; currentIndex: ["video_audio", "video_only", "audio_only"].indexOf(download.state.mediaMode); onActivated: download.selectMode(["video_audio", "video_only", "audio_only"][currentIndex]) }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; Layout.preferredWidth: 260; Layout.minimumWidth: 0; spacing: 4
                            UiText { objectName: "collectionQualityLabel"; text: download.state.mediaMode === "audio_only" ? i18n.messages["download.audio_format"] : download.state.collection && download.state.collectionQualityMode !== "RESOLVED_COMMON_FORMATS" ? i18n.messages["download.batch_quality"] : i18n.messages["download.quality"]; role: "Caption" }
                            UiCombo { objectName: download.state.collection ? "collectionQualityCombo" : "formatCombo"; visible: download.state.mediaMode !== "audio_only"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: download.state.collection && download.state.collectionQualityMode !== "RESOLVED_COMMON_FORMATS" ? i18n.messages["download.batch_quality"] : i18n.messages["download.quality"]; model: download.state.collection ? download.state.collectionQualityLabels : download.state.formats; currentIndex: download.state.collection ? download.state.collectionQualityIndex : download.state.formatIndex; onActivated: download.state.collection ? download.selectCollectionQuality(currentIndex) : download.selectFormat(currentIndex) }
                            UiCombo { objectName: "audioCodecCombo"; visible: download.state.mediaMode === "audio_only"; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.audio_format"]; model: [i18n.messages["download.audio_original_recommended"], "M4A", "MP3", "Opus", "FLAC"]; currentIndex: ["original", "m4a", "mp3", "opus", "flac"].indexOf(download.state.audioCodec); onActivated: download.selectAudio(["original", "m4a", "mp3", "opus", "flac"][currentIndex], download.state.audioQuality) }
                        }
                    }
                    UiText { objectName: "formatSelectionHint"; Layout.fillWidth: true; visible: download.state.mediaMode !== "audio_only" && !download.state.collection; text: download.state.qualityAuto ? i18n.messages["download.quality_auto_hint"] : i18n.messages["download.quality_selected_hint"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4; visible: !download.state.collection && download.state.archiveStatus.length > 0
                UiText { objectName: "archiveStatus"; text: download.state.archiveStatus; role: "Caption"; color: theme.state.success; wrapMode: Text.Wrap; Layout.fillWidth: true }
                UiText { text: download.state.archiveDetail; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap; Layout.fillWidth: true }
            }
            UiText { objectName: "compatibilityHint"; Layout.fillWidth: true; visible: text.length > 0; text: download.state.compatibilityHint; color: theme.state.muted; role: "Caption"; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; visible: text.length > 0; text: download.state.mediaHint; color: theme.state.secondary; role: "Caption"; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; visible: text.length > 0; text: download.state.modeHint; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
            InlineField {
                Layout.fillWidth: true
                visible: download.state.mediaMode === "audio_only"
                label: i18n.messages["download.audio_quality"]
                UiCombo { enabled: download.state.audioCodec !== "original" && download.state.audioCodec !== "flac"; Layout.fillWidth: true; accessibleName: i18n.messages["download.audio_quality"]; model: [i18n.messages["download.audio_original"], "320 kbps", "256 kbps", "192 kbps", "128 kbps"]; currentIndex: ["original", "320", "256", "192", "128"].indexOf(download.state.audioQuality); onActivated: download.selectAudio(download.state.audioCodec, ["original", "320", "256", "192", "128"][currentIndex]) }
            }
            Rectangle {
                Layout.fillWidth: true; Layout.topMargin: 6; Layout.bottomMargin: 6
                implicitHeight: 1; color: theme.state.stroke
            }
            InlineField {
                objectName: "filenameField"
                Layout.fillWidth: true; visible: !download.state.collection; label: i18n.messages["download.filename"]
                UiField { objectName: "filenameInput"; Layout.fillWidth: true; implicitHeight: 40; Accessible.name: i18n.messages["download.filename"]; placeholderText: i18n.messages["download.filename"]; text: download.state.filename; onTextEdited: download.setField("filename", text) }
            }
            InlineField {
                objectName: "directoryField"
                Layout.fillWidth: true; visible: true; label: i18n.messages["download.save_location"]
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    UiPathField { objectName: "directoryInput"; Layout.fillWidth: true; implicitHeight: 40; Accessible.name: i18n.messages["download.directory"]; text: download.state.directory; onTextChanged: if (text !== download.state.directory) download.setField("directory", text) }
                    UiButton { text: i18n.messages["common.browse"]; hint: i18n.messages["download.save_location"]; onClicked: download.browse_requested() }
                }
            }
            GridLayout {
                id: extraActions
                Layout.fillWidth: true; columnSpacing: 16; rowSpacing: 6
                columns: width >= subtitleSwitch.implicitWidth + advancedToggle.implicitWidth + columnSpacing ? 2 : 1
                GridLayout {
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    columns: width >= subtitleSwitch.implicitWidth + 280 ? 2 : 1
                    columnSpacing: 16; rowSpacing: 2
                    UiSwitch { id: subtitleSwitch; objectName: "subtitleEnabled"; text: i18n.messages["download.subtitles_action"]; enabled: download.state.subtitleCanDownload; checked: download.state.subtitleEnabled; onToggled: download.setSubtitleOption("enabled", checked) }
                    Item { visible: !subtitleStatus.visible; Layout.fillWidth: true }
                    UiText {
                        id: subtitleStatus
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        visible: download.state.subtitleEnabled || download.state.subtitleCapability === "NONE"
                        wrapMode: Text.Wrap; role: "Caption"; color: theme.state.secondary
                        text: download.state.subtitleCapability === "NONE" ? i18n.messages["download.no_subtitles"]
                            : download.state.subtitleCapability === "AUTO_ONLY" ? download.state.subtitleAutoStatus
                            : download.state.subtitleCapability === "MANUAL_ONLY" ? download.state.subtitleManualStatus
                            : download.state.subtitleManualStatus + "    " + download.state.subtitleAutoStatus
                    }
                }
                UiDisclosure {
                    id: advancedToggle
                    implicitWidth: Math.max(148, implicitContentWidth + 28)
                    implicitHeight: 40
                    Layout.fillWidth: extraActions.columns === 1
                    Layout.alignment: Qt.AlignRight
                    Layout.minimumWidth: 0
                    label: i18n.messages["download.advanced"]
                    expanded: download.state.advancedExpanded
                    onClicked: { panel.anchorController.prepare(advancedToggle, download.state.advancedExpanded ? advancedPanel.height + 10 : 0); download.setAdvancedToggle("advancedExpanded", !download.state.advancedExpanded) }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 8; visible: download.state.subtitleEnabled
                UiSwitch { objectName: "subtitleAuto"; visible: download.state.subtitleCapability === "MANUAL_AND_AUTO"; text: i18n.messages["download.auto_subtitles"]; enabled: download.state.subtitleCanAuto; checked: download.state.subtitleAuto; onToggled: download.setSubtitleOption("auto", checked) }
                GridView {
                    id: tracks
                    objectName: "subtitleTracks"
                    readonly property int across: Math.max(1, Math.min(4, Math.floor((width - 16) / 164)))
                    cellWidth: Math.max(1, Math.floor((width - 16) / across))
                    cellHeight: 36
                    WheelSmoother { id: trackWheel; view: tracks; outer: panel.wheelController }
                    Layout.fillWidth: true; Layout.minimumWidth: 0
                    Layout.preferredHeight: Math.min(Math.ceil(count / across), 5) * cellHeight
                    clip: true; reuseItems: true; boundsBehavior: Flickable.StopAtBounds
                    model: download.state.subtitleChoices
                    delegate: CheckBox {
                        id: track
                        required property var modelData
                        objectName: "subtitleTrack-" + modelData.code
                        width: tracks.cellWidth; height: tracks.cellHeight
                        leftPadding: 0; rightPadding: 8
                        text: modelData.name; checked: modelData.selected
                        indicator: UiCheckIndicator { control: track }
                        contentItem: UiText { leftPadding: 30; text: track.text; elide: Text.ElideRight }
                        onToggled: download.selectSubtitle(modelData.code, checked)
                    }
                    ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) trackWheel.stop() }
                }
                GridLayout {
                    Layout.fillWidth: true
                    columns: videoPanel.width > 600 ? 2 : 1
                    columnSpacing: 24; rowSpacing: 8
                    InlineField {
                        Layout.fillWidth: true; Layout.maximumWidth: 380
                        label: i18n.messages["download.subtitle_format"]
                        columns: width >= 300 ? 2 : 1
                        UiCombo { objectName: "subtitleFormat"; enabled: download.state.subtitleCanFormat; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.subtitle_format"]; model: ["SRT", "VTT"]; currentIndex: download.state.subtitleFormat === "srt" ? 0 : 1; onActivated: download.selectSubtitleFormat(currentIndex === 0 ? "srt" : "vtt") }
                    }
                    GridLayout {
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        columns: width > 380 ? 2 : 1
                        columnSpacing: 12; rowSpacing: 4
                        UiSwitch { objectName: "subtitleEmbed"; Layout.alignment: Qt.AlignLeft; visible: download.state.subtitleCanEmbed; text: i18n.messages["download.embed_subtitle"]; checked: download.state.subtitleEmbed; enabled: download.state.subtitleCanEmbed; onToggled: download.setSubtitleOption("embed", checked) }
                        UiText { Layout.fillWidth: true; visible: download.state.subtitleEnabled; text: download.state.subtitleEmbed ? i18n.messages["download.embed_subtitle_hint"] : i18n.messages["download.subtitle_separate_hint"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                    }
                }
                UiText { Layout.fillWidth: true; text: download.state.subtitleEmbedHint; visible: text.length > 0 && download.state.subtitleCapability !== "NONE"; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
            }
            UiText { Layout.fillWidth: true; visible: download.state.collection; text: i18n.messages["collection.filename_hint"]; role: "Caption"; color: theme.state.secondary }
            ColumnLayout {
                Layout.fillWidth: true; visible: download.state.collection; spacing: 8
                GridLayout {
                    id: collectionActions
                    Layout.fillWidth: true
                    columnSpacing: 14; rowSpacing: 8
                    columns: videoPanel.width < 600 ? 2 : 3
                    CheckBox {
                        id: collectionSelectAll
                        indicator: UiCheckIndicator { control: collectionSelectAll }
                        objectName: "collectionSelectAll"
                        text: i18n.messages["history.select_all"]
                        tristate: true
                        checkState: download.state.collectionSelectState
                        nextCheckState: function() { return download.state.collectionSelectState }
                        enabled: download.state.collectionVisibleSelectableCount > 0
                        Accessible.name: i18n.messages["history.select_all"]
                        Accessible.description: checkState === Qt.Checked ? i18n.messages["history.selection.all"] : checkState === Qt.PartiallyChecked ? i18n.messages["history.selection.partial"] : i18n.messages["history.selection.unselected"]
                        onClicked: download.selectAllEntries(checkState !== Qt.Checked)
                    }
                    UiText { Layout.fillWidth: true; wrapMode: Text.Wrap; text: i18n.messages["collection.selected_count"].replace("{selected}", download.state.selectedCount).replace("{total}", download.state.collectionSelectableCount); role: "Caption"; color: theme.state.secondary }
                    UiCombo {
                        objectName: "collectionFilter"
                        Layout.columnSpan: collectionActions.columns === 2 ? 2 : 1
                        Layout.fillWidth: collectionActions.columns === 2
                        Layout.preferredWidth: Math.min(implicitWidth, 190)
                        accessibleName: i18n.messages["playlist.filter"]
                        model: [i18n.messages["playlist.filter_all"], i18n.messages["playlist.filter_new"], i18n.messages["playlist.downloaded"]]
                        currentIndex: ["all", "not_downloaded", "downloaded"].indexOf(download.state.collectionFilter)
                        onActivated: download.selectCollectionFilter(["all", "not_downloaded", "downloaded"][currentIndex])
                    }
                }
                UiText { Layout.fillWidth: true; visible: download.state.skippedDownloadedCount > 0; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap; text: i18n.messages["playlist.skipped"].replace("{count}", download.state.skippedDownloadedCount) }
                UiText { Layout.fillWidth: true; visible: collectionList.count === 0; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap; text: i18n.messages["playlist.empty_filter"] }
                ListView {
                    id: collectionList
                    WheelSmoother { id: collectionWheel; view: collectionList; outer: panel.wheelController }
                    objectName: "collectionItems"
                    Layout.fillWidth: true; Layout.preferredHeight: Math.min(count * 76, 380)
                    model: download.filteredEntries; clip: true; reuseItems: true
                    boundsBehavior: Flickable.StopAtBounds; spacing: 3
                    ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) collectionWheel.stop() }
                    delegate: Rectangle {
                        required property var item
                        width: ListView.view.width - 20; height: 72; radius: 8
                        color: item.selected ? theme.state.selection : rowHover.hovered ? theme.state.subtle : theme.state.surface
                        border.color: item.selected ? theme.state.accent : Qt.alpha(theme.state.accent, 0)
                        Behavior on color { ColorAnimation { duration: motion.micro } }
                        Behavior on border.color { ColorAnimation { duration: motion.fast } }
                        RowLayout {
                            z: 1
                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 10
                            CheckBox {
                                id: entryCheck
                                indicator: UiCheckIndicator { control: entryCheck }
                                objectName: "collectionEntryCheck-" + item.index
                                enabled: !item.unavailable
                                checked: item.selected
                                Accessible.name: item.title
                                onClicked: download.selectEntry(item.index, !item.selected)
                            }
                            Thumbnail { Layout.preferredWidth: 64; Layout.preferredHeight: 40; source: item.thumbnail; surround: item.selected ? theme.state.selection : rowHover.hovered ? theme.state.subtle : theme.state.surface; visible: parent.width > 380 }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 3
                                UiText { objectName: "collectionEntryTitle-" + item.index; Layout.fillWidth: true; text: item.title; elide: Text.ElideRight; maximumLineCount: 1 }
                                UiText { Layout.fillWidth: true; text: item.archiveDetail || item.detail; role: "Caption"; color: theme.state.secondary; elide: Text.ElideRight }
                            }
                            UiText { text: i18n.messages[item.statusKey] || ""; role: "Caption"; color: item.downloaded ? theme.state.accent : theme.state.secondary }
                        }
                        HoverHandler { id: rowHover }
                        ToolTip.visible: rowHover.hovered && item.archiveTooltip.length > 0
                        ToolTip.text: item.archiveTooltip
                        TapHandler {
                            id: entryTap
                            acceptedButtons: Qt.LeftButton
                            onTapped: function(point) {
                                if (!item.unavailable && point.position.x > entryCheck.width + 24)
                                    download.selectEntry(item.index, !item.selected)
                            }
                        }
                    }
                }
                UiText { Layout.fillWidth: true; text: i18n.messages["collection.guidance"]; wrapMode: Text.Wrap; role: "Caption"; color: theme.state.secondary }
            }
            Rectangle {
                id: advancedPanel
                objectName: "advancedOptionsPanel"
                Layout.fillWidth: true
                visible: download.state.advancedExpanded || implicitHeight > .1
                enabled: download.state.advancedExpanded
                clip: true
                property real expansion: download.state.advancedExpanded ? 1 : 0
                implicitHeight: expansion * (panelContent.implicitHeight + 28)
                opacity: expansion
                Behavior on expansion { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
                color: theme.state.elevated
                radius: 12
                border.width: 1
                border.color: theme.state.stroke
                ColumnLayout {
                    id: panelContent
                    x: 14; y: 14; width: parent.width - 28
                    spacing: 16
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: !download.state.collection
                        spacing: 8
                        UiText { text: i18n.messages["clip.title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            id: clipToggle
                            objectName: "clipEnabled"
                            label: i18n.messages["clip.range_toggle"]
                            checked: download.state.clipEnabled
                            onChanged: function(value) { panel.anchorController.prepare(clipToggle, value ? 0 : clipFields.implicitHeight); download.setAdvancedToggle("clipEnabled", value) }
                        }
                        Item {
                            objectName: "clipFieldsContainer"
                            Layout.fillWidth: true
                            Layout.preferredHeight: download.state.clipEnabled ? clipFields.implicitHeight : 0
                            Behavior on Layout.preferredHeight { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
                            clip: true
                            ColumnLayout {
                                id: clipFields
                                width: parent.width
                                spacing: 8
                                opacity: download.state.clipEnabled ? 1 : 0
                                enabled: download.state.clipEnabled
                                Behavior on opacity { NumberAnimation { duration: motion.standard } }
                                GridLayout {
                                    Layout.fillWidth: true
                                    columns: width >= 560 ? 2 : 1
                                    columnSpacing: 14
                                    rowSpacing: 10
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        UiText { text: i18n.messages["clip.start"]; role: "Caption" }
                                        UiTimeField {
                                            objectName: "clipStart"
                                            Layout.fillWidth: true
                                            Accessible.name: i18n.messages["clip.start"]
                                            timecode: ({longFormat: download.state.clipLongFormat, value: download.state.clipStart})
                                            onValueEdited: function(value) { download.setAdvancedField("clipStart", value) }
                                        }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        UiText { text: i18n.messages["clip.end"]; role: "Caption" }
                                        UiTimeField {
                                            objectName: "clipEnd"
                                            Layout.fillWidth: true
                                            Accessible.name: i18n.messages["clip.end"]
                                            timecode: ({longFormat: download.state.clipLongFormat, value: download.state.clipEnd})
                                            onValueEdited: function(value) { download.setAdvancedField("clipEnd", value) }
                                        }
                                    }
                                    UiText {
                                        objectName: "clipError"
                                        Layout.fillWidth: true
                                        Layout.columnSpan: parent.columns
                                        visible: download.state.clipError.length > 0
                                        text: download.state.clipError
                                        role: "Caption"
                                        color: theme.state.accent
                                        wrapMode: Text.Wrap
                                    }
                                }
                            }
                        }
                    }
                    Rectangle { Layout.fillWidth: true; height: 1; color: theme.state.stroke; opacity: 0.65 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        UiText { text: i18n.messages["postprocess.title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            objectName: "embedThumbnail"
                            label: i18n.messages["postprocess.embed_thumbnail"]
                            checked: download.state.embedThumbnail
                            onChanged: function(value) { download.setAdvancedToggle("embedThumbnail", value) }
                        }
                        UiSettingToggle {
                            objectName: "embedMetadata"
                            label: i18n.messages["postprocess.embed_metadata"]
                            checked: download.state.embedMetadata
                            onChanged: function(value) { download.setAdvancedToggle("embedMetadata", value) }
                        }
                        UiSettingToggle {
                            objectName: "embedChapters"
                            label: i18n.messages["postprocess.embed_chapters"]
                            checked: download.state.embedChapters
                            onChanged: function(value) { download.setAdvancedToggle("embedChapters", value) }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            visible: download.state.mediaMode !== "audio_only"
                            spacing: 14
                            UiText { Layout.fillWidth: true; text: i18n.messages["postprocess.remux"]; role: "Body"; elide: Text.ElideRight }
                            UiCombo {
                                objectName: "remuxContainer"
                                Layout.preferredWidth: 220
                                Layout.minimumWidth: 160
                                Layout.maximumWidth: 240
                                accessibleName: i18n.messages["postprocess.remux"]
                                property var values: ["", "mp4", "mkv", "webm"]
                                model: [i18n.messages["postprocess.original"], "MP4", "MKV", "WebM"]
                                currentIndex: Math.max(0, values.indexOf(download.state.remuxContainer))
                                onActivated: download.setAdvancedField("remuxContainer", values[currentIndex])
                            }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: download.state.mediaSite === "youtube" && !download.state.collection
                        spacing: 8
                        UiText { text: i18n.messages["postprocess.sponsorblock_title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            objectName: "sponsorblockMark"
                            label: i18n.messages["postprocess.sponsorblock_mark"]
                            checked: download.state.sponsorblockMark
                            onChanged: function(value) { download.setAdvancedToggle("sponsorblockMark", value) }
                        }
                    }
                }
            }
        }
    }
    component InlineField: GridLayout {
        property string label
        default property alias editor: editors.data
        columns: width >= 510 ? 2 : 1
        columnSpacing: 12
        data: [
            UiText { text: parent.label; role: "FormLabel"; Layout.preferredWidth: parent.columns > 1 ? 92 : implicitWidth; wrapMode: Text.Wrap },
            RowLayout { id: editors; Layout.fillWidth: true; Layout.minimumWidth: 0 }
        ]
    }
    Rectangle {
        id: footer
        z: 2
        x: 1; width: parent.width - 2
        height: footerContent.implicitHeight + 22
        y: Math.max(0, Math.min(panel.naturalHeight - height - 1,
            panel.view.height + panel.view.contentY - panel.view.originY - height))
        color: theme.state.surface; radius: 11
        MouseArea { anchors.fill: parent }
        Rectangle { anchors.top: parent.top; width: parent.width; height: 1; color: theme.state.stroke }
        GridLayout {
            id: footerContent
            anchors.centerIn: parent
            width: parent.width - panel.inset * 2
            columns: width < 425 ? 1 : 2
            rowSpacing: 6; columnSpacing: 12
            UiText { objectName: "technicalSummary"; Layout.fillWidth: true; text: download.state.technical; color: theme.state.muted; role: "Caption"; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
            UiButton { objectName: "downloadButton"; Layout.alignment: Qt.AlignRight; text: download.state.collection ? i18n.messages["collection.start_download"].replace("{count}", download.state.selectedCount) : download.state.archiveDuplicate ? i18n.messages["archive.download_again"] : i18n.messages["download.start"]; icon.source: assetsBase + "icons/arrow_download_regular.svg"; appearance: "primary"; enabled: download.state.ready && (download.state.collection ? download.state.selectedCount > 0 : download.state.formats.length > 0 && download.state.clipValid) && !download.state.busy; onClicked: download.requestDownload() }
        }
    }
}
