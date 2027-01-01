import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: root
    objectName: "toolboxPage"
    readonly property int category: toolbox.fields.category
    readonly property bool browserSelected: category === 2
    readonly property bool cover: toolbox.fields.saveCover
    readonly property bool subtitles: toolbox.fields.saveSubtitles
    readonly property string promptKey: {
        if (!toolbox.fields.ready) return "toolbox.subtitle"
        if (!cover && !subtitles) return "toolbox.choose"
        if (cover && !toolbox.fields.thumbnailChoices.length) return "thumbnail.none"
        if (subtitles && !toolbox.fields.toolSubtitleLanguages.length) {
            if (languageList.count) return "download.subtitle_embed_select"
            return toolbox.fields.toolAutoCount ? "toolbox.enable_auto" : "download.no_subtitles"
        }
        if (!toolbox.fields.directory.trim()) return "app.download_directory_empty"
        return ""
    }
    readonly property bool canSave: toolbox.fields.ready && !promptKey
    readonly property string selectionSummary: {
        if (promptKey) return i18n.messages[promptKey]
        const parts = []
        if (cover) {
            const entry = toolbox.fields.thumbnailChoices[toolbox.fields.thumbnailIndex]
            if (entry) parts.push(entry.label)
        }
        if (subtitles) parts.push(toolbox.fields.toolSubtitleFormat.toUpperCase() + " × " + toolbox.fields.toolSubtitleLanguages.length)
        return parts.join("  ·  ")
    }
    readonly property var modes: ["toolbox.thumbnail", "toolbox.subtitles"]
    readonly property var categories: [
        {key: "toolbox.media", icon: "image"},
        {key: "browser.title", icon: "link"}
    ]
    ColumnLayout {
        anchors.fill: parent; anchors.margins: uiSizes.gutter(root.width)
        anchors.topMargin: uiSizes.top(root.width)
        anchors.rightMargin: Math.max(4, uiSizes.gutter(root.width) - 18); spacing: 14
        UiText { Layout.preferredHeight: 46; Layout.leftMargin: heading.inset; text: i18n.messages["nav.toolbox"]; role: "PageTitle" }
        ColumnLayout {
            id: stage
            objectName: "toolboxStage"
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 14

            // Composite one opaque browser page over the stationary media
            // form. Its inputs keep their normal palette until fully covered.
            property real blend: root.browserSelected ? 1 : 0
            Behavior on blend { NumberAnimation { duration: motion.standard; easing.type: Easing.InOutSine } }
            Item {
                id: heading
                Layout.fillWidth: true; implicitHeight: 42
                readonly property real contentWidth: Math.min(980, width - scroll.contentInsetRight)
                readonly property real inset: Math.max(0, (width - scroll.contentInsetRight - contentWidth) / 2)
                SectionTabs {
                    id: tabs
                    objectName: "toolboxNavigation"; itemPrefix: "toolboxNav-"
                    x: heading.inset
                    width: heading.contentWidth - guideButton.implicitWidth - 12
                    model: root.categories; currentIndex: root.browserSelected ? 1 : 0
                    onActivated: function(index) {
                        if (index === 1) toolbox.selectCategory(2)
                        else toolbox.showAssets()
                    }
                }
                // Keep the baseline full-width when the installation guide
                // is hidden without moving either tab during the switch.
                Rectangle {
                    x: tabs.x + tabs.width
                    width: heading.contentWidth - tabs.width
                    anchors.bottom: parent.bottom; height: 1
                    color: uiColors.stroke; opacity: 1 - stage.blend
                }
                UiHelpButton {
                    id: guideButton
                    objectName: "browser-install-guide"
                    x: heading.inset + heading.contentWidth - width
                    anchors.verticalCenter: parent.verticalCenter
                    visible: stage.blend > 0
                    enabled: root.browserSelected
                    opacity: stage.blend
                    text: i18n.messages["browser.guide_entry"]
                    // Reserve enough space even while the guide is fading out.
                    TextMetrics { id: guideLabel; font: guideButton.font; text: guideButton.text }
                    readonly property real fullWidth: leftPadding + icon.width + spacing + guideLabel.advanceWidth + rightPadding
                    display: heading.contentWidth < tabs.naturalWidth + 12 + fullWidth
                             ? AbstractButton.IconOnly : AbstractButton.TextBesideIcon
                    hint: display === AbstractButton.IconOnly ? text : ""
                    icon.source: iconsBase + "book_regular.svg"
                    onClicked: browserCompanion.showInstallGuide()
                }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                Loader {
                    objectName: "browserCompanionLoader"
                    anchors.fill: parent
                    z: 1
                    visible: stage.blend > 0
                    enabled: visible
                    opacity: stage.blend
                    layer.enabled: visible && stage.blend < 1
                    property bool warmed: false
                    active: warmed || root.browserSelected
                    onLoaded: Qt.callLater(function() { warmed = true })
                    sourceComponent: BrowserCompanionView {}
                }
                UiScroll {
                    id: scroll
                    objectName: "toolboxScroll"
                    visible: stage.blend < 1
                    enabled: visible
                    anchors.fill: parent
                    // Leave the first field's focus ring inside the clipped viewport.
                    anchors.leftMargin: -mediaInput.focusOutset
                    anchors.topMargin: -mediaInput.focusOutset
                    contentHeight: paddedHeight(body.y + body.implicitHeight)
                    ColumnLayout {
                        id: body
                        width: heading.contentWidth
                        x: mediaInput.focusOutset + heading.inset
                        y: mediaInput.focusOutset
                        spacing: 16
                        MediaInputBar { id: mediaInput; itemPrefix: "toolbox-"; controller: toolbox }
                        SettingCard {
                            objectName: "assetCard"
                            Layout.fillWidth: true; spacing: 12
                            ColumnLayout {
                                Layout.fillWidth: true; Layout.minimumWidth: 0; visible: toolbox.fields.ready; spacing: 4
                                UiElidedText {
                                    objectName: "toolbox-videoTitle"
                                    Layout.fillWidth: true; Layout.minimumWidth: 0
                                    text: toolbox.fields.title; role: "SectionTitle"
                                    wrapMode: Text.Wrap; maximumLineCount: 2
                                }
                                UiElidedText {
                                    objectName: "toolbox-videoMeta"
                                    Layout.fillWidth: true; Layout.minimumWidth: 0
                                    text: toolbox.fields.meta; role: "Caption"; color: uiColors.secondary
                                    maximumLineCount: 1; elide: Text.ElideMiddle
                                }
                            }
                            GridLayout {
                                Layout.fillWidth: true; columnSpacing: 10; rowSpacing: 8
                                columns: width < 305 ? 1 : width < 620 ? 2 : 3
                                Repeater {
                                    model: root.modes
                                    delegate: AssetChoice {
                                        required property int index
                                        required property string modelData
                                        objectName: "toolboxMode-" + index
                                        text: i18n.messages[modelData]
                                        glyph: index === 0 ? "image" : "captions"
                                        enabled: !toolbox.fields.toolBusy
                                        checked: index === 0 ? root.cover : root.subtitles
                                        Layout.minimumWidth: 0
                                        Layout.fillWidth: parent.columns < 3
                                        Layout.fillHeight: true
                                        onClicked: toolbox.toggleAsset(index)
                                    }
                                }
                                UiText {
                                    Layout.fillWidth: true; Layout.minimumWidth: 0
                                    Layout.columnSpan: parent.columns === 2 ? 2 : 1
                                    objectName: "assetSelectionHint"
                                    text: root.selectionSummary
                                    // Reserve the same line on compact layouts so selecting
                                    // a language never pushes the destination or action down.
                                    maximumLineCount: parent.columns === 3 ? 2 : 1
                                    elide: Text.ElideRight
                                    ToolTip.visible: hintHover.hovered && truncated
                                    ToolTip.text: text
                                    HoverHandler { id: hintHover }
                                    role: "Secondary"; color: uiColors.secondary; wrapMode: Text.Wrap
                                }
                            }
                            Rectangle { visible: toolbox.fields.ready; Layout.fillWidth: true; implicitHeight: 1; color: uiColors.stroke }
                            UiProgress { Layout.fillWidth: true; visible: toolbox.fields.toolBusy; indeterminate: true }
                            GridLayout {
                                id: saveRow
                                visible: toolbox.fields.ready
                                Layout.fillWidth: true; rowSpacing: 10; columnSpacing: 10
                                columns: width >= 360 + saveLabel.implicitWidth + saveButton.reservedWidth ? 3 : 1
                                UiText { id: saveLabel; text: i18n.messages["download.save_location"]; role: "Secondary"; color: uiColors.secondary }
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    UiPathField {
                                        objectName: "assetDirectory"
                                        Layout.fillWidth: true; Layout.minimumWidth: 0
                                        text: toolbox.fields.directory; enabled: !toolbox.fields.toolBusy
                                        Accessible.name: i18n.messages["download.save_location"]
                                        onTextChanged: if (text !== toolbox.fields.directory) toolbox.setField("directory", text)
                                    }
                                    UiButton { text: i18n.messages["common.browse"]; implicitHeight: 40; enabled: !toolbox.fields.toolBusy; onClicked: toolbox.browse_requested() }
                                }
                                UiButton {
                                    id: saveButton
                                    TextMetrics { id: saveMetrics; font: saveButton.font; text: i18n.messages["toolbox.save_both"] }
                                    readonly property real reservedWidth: Math.ceil(saveMetrics.advanceWidth) + 60
                                    Layout.preferredWidth: Math.max(implicitWidth, reservedWidth)
                                    implicitHeight: 40
                                    Layout.alignment: Qt.AlignRight
                                    icon.source: toolbox.fields.toolBusy ? "" : iconsBase + "arrow_download_regular.svg"
                                    objectName: "toolbox-action"; appearance: "primary"
                                    text: toolbox.fields.toolBusy ? i18n.messages["common.cancel"] : root.cover && root.subtitles ? i18n.messages["toolbox.save_both"] : root.cover || root.subtitles ? i18n.messages[root.modes[root.cover ? 0 : 1]] : i18n.messages["download.start"]
                                    Accessible.description: root.selectionSummary
                                    enabled: toolbox.fields.toolBusy || (!toolbox.fields.busy && root.canSave)
                                    onClicked: toolbox.requestTool()
                                }
                            }
                            ColumnLayout {
                                objectName: "assetOptions"
                                visible: toolbox.fields.ready && (coverReveal.progress > 0 || subtitleReveal.progress > 0)
                                Layout.fillWidth: true; Layout.topMargin: -12; spacing: 0
                                AssetReveal {
                                    id: coverReveal
                                    expanded: root.cover
                                    GridLayout {
                                        id: thumbnailBody; objectName: "toolbox-thumbnailPanel"
                                        width: parent.width; columnSpacing: 20; rowSpacing: 14
                                        columns: width >= 520 ? 2 : 1
                                        Thumbnail {
                                            objectName: "toolboxCover"
                                            visible: toolbox.fields.thumbnailChoices.length > 0
                                            Layout.fillWidth: thumbnailBody.columns === 1
                                            Layout.preferredWidth: thumbnailBody.columns === 2 ? 208 : 0
                                            Layout.preferredHeight: Math.min(width * 9 / 16, 166)
                                            source: toolbox.fields.thumbnail; imageFillMode: Image.PreserveAspectFit
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 8
                                            visible: toolbox.fields.thumbnailChoices.length > 0
                                            UiText { visible: thumbnailBody.columns === 2; text: i18n.messages["toolbox.cover_size"]; role: "Secondary"; color: uiColors.secondary }
                                            UiCombo { flat: true; objectName: "toolbox-thumbnailChoice"; Layout.fillWidth: true; model: toolbox.fields.thumbnailChoices.map(function(row) { return row.label }); valueIndex: toolbox.fields.thumbnailIndex; enabled: !toolbox.fields.toolBusy && count > 0; accessibleName: i18n.messages["toolbox.best_thumbnail"]; onActivated: toolbox.selectThumbnail(currentIndex) }
                                        }
                                        UiText { Layout.fillWidth: true; visible: toolbox.fields.thumbnailChoices.length === 0; text: i18n.messages["thumbnail.none"]; wrapMode: Text.Wrap; color: uiColors.secondary }
                                    }
                                }
                                AssetReveal {
                                    id: subtitleReveal
                                    expanded: root.subtitles
                                    GridLayout {
                                        id: subtitleBody; objectName: "toolbox-subtitlePanel"
                                        width: parent.width; columns: width >= 520 ? 2 : 1
                                        columnSpacing: 20; rowSpacing: 8
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.minimumWidth: 0
                                            Layout.preferredWidth: 320; spacing: 6
                                            visible: languageList.count > 0 || toolbox.fields.toolAutoCount > 0
                                            UiText {
                                                Layout.fillWidth: true
                                                text: languageList.count && !toolbox.fields.toolSubtitleLanguages.length
                                                    ? i18n.messages["download.subtitle_embed_select"]
                                                    : toolbox.fields.toolAutoCount ? i18n.messages["toolbox.manual_priority"]
                                                    : i18n.messages["download.subtitle_manual_status"].replace("{count}", languageList.count)
                                                role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap
                                            }
                                            UiSwitch {
                                                objectName: "toolbox-includeAuto"; Layout.fillWidth: true
                                                text: i18n.messages["download.auto_subtitles"]; enabled: !toolbox.fields.toolBusy && toolbox.fields.toolAutoCount > 0
                                                checked: toolbox.fields.toolAutoCount > 0 && toolbox.fields.includeAuto
                                                implicitHeight: Math.max(36, implicitContentHeight)
                                                contentItem: UiText { text: parent.text; leftPadding: 54; wrapMode: Text.Wrap; color: parent.enabled ? uiColors.text : uiColors.disabled }
                                                onToggled: toolbox.setIncludeAuto(checked)
                                            }
                                            UiCombo { flat: true; objectName: "toolbox-subtitleFormat"; Layout.fillWidth: true; model: ["SRT", "VTT", "ASS"]; accessibleName: i18n.messages["download.subtitle_format"]; valueIndex: ["srt", "vtt", "ass"].indexOf(toolbox.fields.toolSubtitleFormat); enabled: !toolbox.fields.toolBusy && languageList.count > 0; onActivated: toolbox.setToolSubtitleFormat(["srt", "vtt", "ass"][currentIndex]) }
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.minimumWidth: 0
                                            Layout.preferredWidth: 320
                                            ListView {
                                                id: languageList
                                                WheelSmoother { id: subtitleWheel; view: languageList; outer: scroll.wheelController }
                                                objectName: "toolbox-subtitleList"
                                                Layout.fillWidth: true; Layout.preferredHeight: Math.min(count * 46, 184)
                                                model: toolbox.subtitleEntries; reuseItems: true; clip: true
                                                boundsBehavior: Flickable.StopAtBounds
                                                ScrollBar.vertical: UiScrollBar { onPressedChanged: if (pressed) subtitleWheel.stop() }
                                                delegate: CheckBox {
                                                    id: subtitleChoice
                                                    required property var item
                                                    objectName: "toolbox-subtitle-" + item.code
                                                    width: ListView.view.width - 20; height: 46
                                                    text: item.name + " · " + i18n.messages[item.auto ? "toolbox.auto" : "toolbox.manual"]
                                                    enabled: !toolbox.fields.toolBusy; checked: item.selected
                                                    spacing: 8; padding: 0
                                                    indicator: UiCheckIndicator { control: subtitleChoice }
                                                    contentItem: UiText { text: subtitleChoice.text; leftPadding: 28; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; color: subtitleChoice.enabled ? uiColors.text : uiColors.disabled }
                                                    onClicked: toolbox.selectToolSubtitle(item.code, !item.selected)
                                                }
                                            }
                                            UiText {
                                                objectName: "toolbox-subtitleAvailability"
                                                Layout.fillWidth: true; visible: languageList.count === 0
                                                text: toolbox.fields.toolAutoCount
                                                    ? i18n.messages["download.subtitle_auto_status"].replace("{count}", toolbox.fields.toolAutoCount)
                                                    : i18n.messages["download.no_subtitles"]
                                                role: "Caption"; color: uiColors.secondary; wrapMode: Text.Wrap
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        SettingCard {
                            Layout.fillWidth: true; visible: toolbox.fields.resultFiles.length > 0
                            title: toolbox.fields.toolStatus
                            Repeater { model: toolbox.fields.resultFiles
                                delegate: RowLayout {
                                    required property string modelData; required property int index
                                    Layout.fillWidth: true
                                    UiText { Layout.fillWidth: true; text: modelData.split(/[\\/]/).pop(); elide: Text.ElideMiddle; role: "Caption" }
                                    UiButton { text: i18n.messages["action.open_file"]; onClicked: toolbox.openResult(index) }
                                }
                            }
                            UiButton { text: i18n.messages["action.open_folder"]; onClicked: toolbox.openResultFolder() }
                        }
                    }
                }
                MouseArea {
                    // Do not activate controls on the outgoing page.
                    anchors.fill: parent; z: 2
                    visible: root.browserSelected ? stage.blend < .5 : stage.blend > 0
                    acceptedButtons: Qt.AllButtons
                    onWheel: event => event.accepted = true
                }
            }
        }
    }
}
