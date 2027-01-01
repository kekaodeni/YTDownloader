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
    readonly property bool opened: download.fields.panelOpen && !download.fields.busy
    readonly property bool photos: download.fields.imageCount > 0
    readonly property int inset: width < 530 ? 12 : 20
    readonly property bool compact: width >= 780 && !photos && !download.fields.collection
    // Choose the action slot from the viewport, independently of the form's
    // disclosure state. In a narrow window the footer sticks to the viewport
    // until its place in the main form comes into view, even mid-scroll.
    readonly property bool inlineAction: compact && view.height >= 330
    readonly property real footerSpace: inlineAction ? 0 : inset - 5 + footerContent.implicitHeight + 22
    readonly property real baseHeight: videoPanel.implicitHeight + inset + 5 + footerSpace
    readonly property bool pinFooter: !inlineAction && baseHeight - 1 > view.height + view.contentY - view.originY
    readonly property real detailsHeight: photos ? 0 : advancedPanel.implicitHeight
        + advancedPanel.expansion * (videoPanel.spacing + inset - 5)
    readonly property real naturalHeight: baseHeight + detailsHeight
    readonly property bool editing: filename.activeFocus || pathInput.activeFocus
    function finishEdit() { panel.forceActiveFocus(Qt.OtherFocusReason) }
    Shortcut {
        sequence: "F2"
        enabled: panel.opened && !download.fields.collection && shell.state.page === 0 && dialogs.model.count === 0
        onActivated: {
            filename.forceActiveFocus(Qt.TabFocusReason)
            filename.selectAll()
        }
    }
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
            // TextField does not expose Control.visualFocus. The path input
            // can receive Tab focus behind the pinned action in a short window.
            if (!focused || (focused !== filename && focused !== pathInput && !focused.visualFocus)) return
            let ancestor = focused
            while (ancestor && ancestor !== panel && ancestor !== footer) ancestor = ancestor.parent
            if (!ancestor) return
            const v = panel.view
            const top = focused.mapToItem(v, 0, 0).y
            const limit = v.height - (panel.pinFooter && ancestor !== footer ? footer.height : 0)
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
            MediaResultHeader {
                id: mediaGrid
                Layout.fillWidth: true; Layout.minimumWidth: 0
                compact: panel.compact; inlineAction: panel.inlineAction
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4; visible: !download.fields.collection && download.fields.archiveStatus.length > 0
                UiText { objectName: "archiveStatus"; text: download.fields.archiveStatus; role: "Caption"; color: uiColors.success; wrapMode: Text.Wrap; Layout.fillWidth: true }
                UiText { text: download.fields.archiveDetail; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap; Layout.fillWidth: true }
            }
            UiText { objectName: "compatibilityHint"; Layout.fillWidth: true; visible: text.length > 0; text: download.fields.compatibilityHint; color: uiColors.muted; role: "Caption"; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; visible: text.length > 0; text: download.fields.mediaHint; color: uiColors.secondary; role: "Caption"; wrapMode: Text.Wrap }
            UiText { Layout.fillWidth: true; visible: text.length > 0; text: download.fields.modeHint; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap }
            InlineField {
                Layout.fillWidth: true
                visible: download.fields.mediaMode === "audio_only"
                label: i18n.messages["download.audio_quality"]
                UiCombo { enabled: download.fields.audioCodec !== "original" && download.fields.audioCodec !== "flac"; Layout.fillWidth: true; accessibleName: i18n.messages["download.audio_quality"]; model: [i18n.messages["download.audio_original"], "320 kbps", "256 kbps", "192 kbps", "128 kbps"]; valueIndex: ["original", "320", "256", "192", "128"].indexOf(download.fields.audioQuality); onActivated: download.selectAudio(download.fields.audioCodec, ["original", "320", "256", "192", "128"][currentIndex]) }
            }
            Rectangle {
                Layout.fillWidth: true; Layout.topMargin: panel.compact ? 9 : 6; Layout.bottomMargin: panel.compact ? 0 : 6
                implicitHeight: 1; color: uiColors.stroke
            }
            ColumnLayout {
                objectName: "outputEditor"
                Layout.fillWidth: true; Layout.minimumWidth: 0
                spacing: videoPanel.spacing
                InlineField {
                    objectName: "filenameField"
                    Layout.fillWidth: true; visible: !download.fields.collection
                    label: i18n.messages["download.filename"]
                    UiField {
                        id: filename
                        objectName: "filenameInput"; Layout.fillWidth: true; implicitHeight: 40
                        Accessible.name: i18n.messages["download.filename"]
                        placeholderText: i18n.messages["download.filename"]
                        elideWhenInactive: true
                        text: download.fields.filename
                        onTextEdited: download.setField("filename", text)
                        onAccepted: panel.finishEdit()
                    }
                }
                InlineField {
                    objectName: "directoryField"
                    Layout.fillWidth: true
                    label: i18n.messages["download.save_location"]
                    RowLayout {
                        Layout.fillWidth: true; spacing: 8
                        UiPathField {
                            id: pathInput
                            objectName: "directoryInput"; Layout.fillWidth: true; implicitHeight: 40
                            Accessible.name: i18n.messages["download.directory"]
                            text: download.fields.directory
                            onTextChanged: if (text !== download.fields.directory) download.setField("directory", text)
                            onAccepted: panel.finishEdit()
                        }
                        UiButton { text: i18n.messages["common.browse"]; hint: i18n.messages["download.save_location"]; onClicked: download.browse_requested() }
                    }
                }
            }
            GridLayout {
                id: extraActions
                visible: !panel.photos
                Layout.fillWidth: true; columnSpacing: 12; rowSpacing: 6
                readonly property bool joined: width >= subtitleSwitch.implicitWidth + advancedToggle.implicitWidth + 50
                columns: panel.compact ? 4 : joined ? 3 : 1
                Item { visible: extraActions.joined; Layout.fillWidth: true }
                UiButton {
                    id: subtitleSwitch
                    objectName: "subtitleEnabled"
                    Layout.minimumWidth: 0
                    Layout.fillWidth: extraActions.columns === 1
                    appearance: "quiet"; implicitHeight: 36; leftPadding: 8; rightPadding: 8
                    text: !enabled ? i18n.messages["download.subtitles_none"]
                        : checked ? i18n.messages["download.subtitles_on"] : i18n.messages["download.subtitles_off"]
                    icon.source: iconsBase + "captions_regular.svg"
                    icon.width: 18; icon.height: 18
                    palette.buttonText: !enabled ? uiColors.disabled : checked ? uiColors.accent : uiColors.secondary
                    hint: enabled ? i18n.messages["download.subtitles_action"] : i18n.messages["download.no_subtitles"]
                    enabled: download.fields.subtitleCanDownload
                    checkable: true; checked: download.fields.subtitleEnabled
                    onToggled: download.setSubtitleOption("enabled", checked)
                }
                Rectangle {
                    visible: panel.compact
                    Layout.preferredWidth: 1; Layout.preferredHeight: 16; color: uiColors.stroke
                }
                UiDisclosure {
                    id: advancedToggle
                    iconName: "tune"; compact: true
                    implicitWidth: Math.max(96, advancedText.advanceWidth + 36)
                    implicitHeight: 40
                    TextMetrics { id: advancedText; text: advancedToggle.label; font: advancedToggle.font }
                    Layout.fillWidth: extraActions.columns === 1
                    Layout.alignment: Qt.AlignRight
                    Layout.minimumWidth: 0
                    label: i18n.messages["download.advanced"]
                    expanded: download.fields.advancedExpanded
                    onClicked: {
                        panel.anchorController.prepare(advancedToggle, download.fields.advancedExpanded ? panel.detailsHeight : 0)
                        download.setAdvancedToggle("advancedExpanded", !download.fields.advancedExpanded)
                    }
                }
            }
            UiText {
                id: subtitleStatus
                Layout.fillWidth: true; Layout.minimumWidth: 0
                visible: !panel.photos && download.fields.subtitleEnabled
                wrapMode: Text.Wrap; role: "Caption"; color: uiColors.secondary
                text: download.fields.subtitleCapability === "AUTO_ONLY" ? download.fields.subtitleAutoStatus
                    : download.fields.subtitleCapability === "MANUAL_ONLY" ? download.fields.subtitleManualStatus
                    : download.fields.subtitleManualStatus + "    " + download.fields.subtitleAutoStatus
            }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 8; visible: download.fields.subtitleEnabled
                UiSwitch { objectName: "subtitleAuto"; visible: download.fields.subtitleCapability === "MANUAL_AND_AUTO"; text: i18n.messages["download.auto_subtitles"]; enabled: download.fields.subtitleCanAuto; checked: download.fields.subtitleAuto; onToggled: download.setSubtitleOption("auto", checked) }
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
                    model: download.fields.subtitleChoices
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
                        UiCombo { objectName: "subtitleFormat"; enabled: download.fields.subtitleCanFormat; Layout.fillWidth: true; Layout.minimumWidth: 0; accessibleName: i18n.messages["download.subtitle_format"]; model: ["SRT", "VTT"]; valueIndex: download.fields.subtitleFormat === "srt" ? 0 : 1; onActivated: download.selectSubtitleFormat(currentIndex === 0 ? "srt" : "vtt") }
                    }
                    GridLayout {
                        Layout.fillWidth: true; Layout.minimumWidth: 0
                        columns: width > 380 ? 2 : 1
                        columnSpacing: 12; rowSpacing: 4
                        UiSwitch { objectName: "subtitleEmbed"; Layout.alignment: Qt.AlignLeft; visible: download.fields.subtitleCanEmbed; text: i18n.messages["download.embed_subtitle"]; checked: download.fields.subtitleEmbed; enabled: download.fields.subtitleCanEmbed; onToggled: download.setSubtitleOption("embed", checked) }
                        UiText { Layout.fillWidth: true; visible: download.fields.subtitleEnabled; text: download.fields.subtitleEmbed ? i18n.messages["download.embed_subtitle_hint"] : i18n.messages["download.subtitle_separate_hint"]; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap }
                    }
                }
                UiText { Layout.fillWidth: true; text: download.fields.subtitleEmbedHint; visible: text.length > 0 && download.fields.subtitleCapability !== "NONE"; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap }
            }
            UiText { Layout.fillWidth: true; visible: download.fields.collection; text: i18n.messages["collection.filename_hint"]; role: "Caption"; color: uiColors.secondary }
            ColumnLayout {
                Layout.fillWidth: true; visible: download.fields.collection; spacing: 8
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
                        checkState: download.fields.collectionSelectState
                        nextCheckState: function() { return download.fields.collectionSelectState }
                        enabled: download.fields.collectionVisibleSelectableCount > 0
                        Accessible.name: i18n.messages["history.select_all"]
                        Accessible.description: checkState === Qt.Checked ? i18n.messages["history.selection.all"] : checkState === Qt.PartiallyChecked ? i18n.messages["history.selection.partial"] : i18n.messages["history.selection.unselected"]
                        onClicked: download.selectAllEntries(checkState !== Qt.Checked)
                    }
                    UiText { Layout.fillWidth: true; wrapMode: Text.Wrap; text: i18n.messages["collection.selected_count"].replace("{selected}", download.fields.selectedCount).replace("{total}", download.fields.collectionSelectableCount); role: "Caption"; color: uiColors.secondary }
                    UiCombo {
                        objectName: "collectionFilter"
                        Layout.columnSpan: collectionActions.columns === 2 ? 2 : 1
                        Layout.fillWidth: collectionActions.columns === 2
                        Layout.preferredWidth: Math.min(implicitWidth, 190)
                        accessibleName: i18n.messages["playlist.filter"]
                        model: [i18n.messages["playlist.filter_all"], i18n.messages["playlist.filter_new"], i18n.messages["playlist.downloaded"]]
                        valueIndex: ["all", "not_downloaded", "downloaded"].indexOf(download.fields.collectionFilter)
                        onActivated: download.selectCollectionFilter(["all", "not_downloaded", "downloaded"][currentIndex])
                    }
                }
                UiText { Layout.fillWidth: true; visible: download.fields.skippedDownloadedCount > 0; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap; text: i18n.messages["playlist.skipped"].replace("{count}", download.fields.skippedDownloadedCount) }
                UiText { Layout.fillWidth: true; visible: collectionList.count === 0; role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap; text: i18n.messages["playlist.empty_filter"] }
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
                        color: item.selected ? uiColors.selection : rowHover.hovered ? uiColors.subtle : uiColors.surface
                        border.color: item.selected ? uiColors.accent : Qt.alpha(uiColors.accent, 0)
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
                            Thumbnail { Layout.preferredWidth: 64; Layout.preferredHeight: 40; source: item.thumbnail; surround: item.selected ? uiColors.selection : rowHover.hovered ? uiColors.subtle : uiColors.surface; visible: parent.width > 380 }
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 3
                                UiText { objectName: "collectionEntryTitle-" + item.index; Layout.fillWidth: true; text: item.title; elide: Text.ElideRight; maximumLineCount: 1 }
                                UiText { Layout.fillWidth: true; text: item.archiveDetail || item.detail; role: "Caption"; color: uiColors.secondary; elide: Text.ElideRight }
                            }
                            UiText { text: i18n.messages[item.statusKey] || ""; role: "Caption"; color: item.downloaded ? uiColors.accent : uiColors.secondary }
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
                UiText { Layout.fillWidth: true; text: i18n.messages["collection.guidance"]; wrapMode: Text.Wrap; role: "Caption"; color: uiColors.secondary }
            }
        }
        Item {
            x: videoPanel.x
            width: videoPanel.width
            y: videoPanel.y + videoPanel.implicitHeight + panel.footerSpace + (panel.inlineAction ? 0 : 5)
            height: panel.detailsHeight
            Rectangle {
                id: advancedPanel
                objectName: "advancedOptionsPanel"
                width: parent.width
                y: expansion * videoPanel.spacing
                visible: !panel.photos && (download.fields.advancedExpanded || implicitHeight > .1)
                enabled: download.fields.advancedExpanded
                clip: true
                property real expansion: download.fields.advancedExpanded ? 1 : 0
                implicitHeight: expansion * (panelContent.implicitHeight + 28)
                opacity: expansion
                Behavior on expansion { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
                color: uiColors.elevated
                radius: 12
                border.width: 1
                border.color: uiColors.stroke
                ColumnLayout {
                    id: panelContent
                    x: 14; y: 14; width: parent.width - 28
                    spacing: 16
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: !download.fields.collection
                        spacing: 8
                        UiText { text: i18n.messages["clip.title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            id: clipToggle
                            objectName: "clipEnabled"
                            label: i18n.messages["clip.range_toggle"]
                            checked: download.fields.clipEnabled
                            onChanged: function(value) { panel.anchorController.prepare(clipToggle, value ? 0 : clipFields.implicitHeight); download.setAdvancedToggle("clipEnabled", value) }
                        }
                        Item {
                            objectName: "clipFieldsContainer"
                            Layout.fillWidth: true
                            Layout.preferredHeight: download.fields.clipEnabled ? clipFields.implicitHeight : 0
                            Behavior on Layout.preferredHeight { NumberAnimation { duration: motion.geometry; easing.type: motion.easing } }
                            clip: true
                            ColumnLayout {
                                id: clipFields
                                width: parent.width
                                spacing: 8
                                opacity: download.fields.clipEnabled ? 1 : 0
                                enabled: download.fields.clipEnabled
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
                                            timecode: ({longFormat: download.fields.clipLongFormat, value: download.fields.clipStart})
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
                                            timecode: ({longFormat: download.fields.clipLongFormat, value: download.fields.clipEnd})
                                            onValueEdited: function(value) { download.setAdvancedField("clipEnd", value) }
                                        }
                                    }
                                    UiText {
                                        objectName: "clipError"
                                        Layout.fillWidth: true
                                        Layout.columnSpan: parent.columns
                                        visible: download.fields.clipError.length > 0
                                        text: download.fields.clipError
                                        role: "Caption"
                                        color: uiColors.accent
                                        wrapMode: Text.Wrap
                                    }
                                }
                            }
                        }
                    }
                    Rectangle { Layout.fillWidth: true; height: 1; color: uiColors.stroke; opacity: 0.65 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        UiText { text: i18n.messages["postprocess.title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            objectName: "embedThumbnail"
                            label: i18n.messages["postprocess.embed_thumbnail"]
                            checked: download.fields.embedThumbnail
                            onChanged: function(value) { download.setAdvancedToggle("embedThumbnail", value) }
                        }
                        UiSettingToggle {
                            objectName: "embedMetadata"
                            label: i18n.messages["postprocess.embed_metadata"]
                            checked: download.fields.embedMetadata
                            onChanged: function(value) { download.setAdvancedToggle("embedMetadata", value) }
                        }
                        UiSettingToggle {
                            objectName: "embedChapters"
                            label: i18n.messages["postprocess.embed_chapters"]
                            checked: download.fields.embedChapters
                            onChanged: function(value) { download.setAdvancedToggle("embedChapters", value) }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            visible: download.fields.mediaMode !== "audio_only"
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
                                valueIndex: Math.max(0, values.indexOf(download.fields.remuxContainer))
                                onActivated: download.setAdvancedField("remuxContainer", values[currentIndex])
                            }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: download.fields.mediaSite === "youtube" && !download.fields.collection
                        spacing: 8
                        UiText { text: i18n.messages["postprocess.sponsorblock_title"]; role: "SectionTitle" }
                        UiSettingToggle {
                            objectName: "sponsorblockMark"
                            label: i18n.messages["postprocess.sponsorblock_mark"]
                            checked: download.fields.sponsorblockMark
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
        objectName: "resultFooter"
        z: 2
        x: 1; width: parent.width - 2
        visible: !panel.inlineAction
        height: visible ? footerContent.implicitHeight + 22 : 0
        y: panel.pinFooter ? Math.max(0, panel.view.height + panel.view.contentY - panel.view.originY - height)
                           : panel.baseHeight - height - 1
        color: uiColors.surface; radius: uiSizes.corner
        MouseArea { anchors.fill: parent }
        Rectangle { anchors.top: parent.top; width: parent.width; height: 1; color: uiColors.stroke }
        GridLayout {
            id: footerContent
            anchors.centerIn: parent
            width: parent.width - panel.inset * 2
            columns: width < 425 ? 1 : 2
            rowSpacing: 6; columnSpacing: 12
            UiText { objectName: "technicalSummary"; Layout.fillWidth: true; text: download.fields.technical; color: uiColors.muted; role: "Caption"; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
            Item {
                id: footerSlot
                Layout.alignment: Qt.AlignRight
                Layout.preferredWidth: Math.max(148, submit.implicitWidth)
                Layout.maximumWidth: footerContent.width
                Layout.preferredHeight: 42
            }
        }
    }
    UiButton {
        id: submit
        objectName: "downloadButton"
        parent: panel.inlineAction ? mediaGrid.actionSlot : footerSlot
        anchors.fill: parent
        text: download.fields.savingBatch ? i18n.messages["download.preparing_queue"]
            : download.fields.collection ? i18n.messages["collection.start_download"].replace("{count}", download.fields.selectedCount)
            : download.fields.archiveDuplicate ? i18n.messages["archive.download_again"] : i18n.messages["download.start"]
        icon.source: iconsBase + "arrow_download_regular.svg"
        appearance: "primary"; font.weight: Font.DemiBold
        leftPadding: 10; rightPadding: 10
        enabled: download.fields.ready && (download.fields.collection ? download.fields.selectedCount > 0
            : download.fields.formats.length > 0 && download.fields.clipValid) && !download.fields.busy && !download.fields.savingBatch
        onClicked: download.requestDownload()
    }
}
