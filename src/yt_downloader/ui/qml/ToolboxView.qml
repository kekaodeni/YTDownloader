import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Item {
    id: root
    objectName: "toolboxPage"
    readonly property int category: toolbox.state.category
    readonly property bool browserSelected: category === 2
    readonly property bool cover: toolbox.state.saveCover
    readonly property bool subtitles: toolbox.state.saveSubtitles
    readonly property bool canSave: (cover || subtitles)
        && (!cover || toolbox.state.thumbnailChoices.length > 0)
        && (!subtitles || toolbox.state.toolSubtitleLanguages.length > 0)
        && toolbox.state.directory.trim().length > 0
    readonly property var modes: ["toolbox.thumbnail", "toolbox.subtitles"]
    readonly property var categories: [
        {key: "toolbox.media", icon: "image"},
        {key: "browser.title", icon: "link"}
    ]
    ColumnLayout {
        anchors.fill: parent; anchors.margins: root.width < 620 ? 20 : 32; spacing: 14
        UiText { text: i18n.messages["nav.toolbox"]; role: "PageTitle" }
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
                    icon.source: assetsBase + "icons/book_regular.svg"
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
                    contentHeight: body.y + body.implicitHeight + 20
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
                                Layout.fillWidth: true; visible: toolbox.state.ready; spacing: 4
                                UiText { Layout.fillWidth: true; text: toolbox.state.title; role: "SectionTitle"; wrapMode: Text.Wrap }
                                UiText { Layout.fillWidth: true; text: toolbox.state.meta; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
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
                                        enabled: !toolbox.state.toolBusy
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
                                    text: i18n.messages[toolbox.state.ready ? "toolbox.choose" : "toolbox.subtitle"]
                                    visible: !toolbox.state.ready || parent.columns === 3
                                    role: "Secondary"; color: theme.state.secondary; wrapMode: Text.Wrap
                                }
                            }
                            Rectangle { visible: toolbox.state.ready; Layout.fillWidth: true; implicitHeight: 1; color: theme.state.stroke }
                            UiProgress { Layout.fillWidth: true; visible: toolbox.state.toolBusy; indeterminate: true }
                            GridLayout {
                                id: saveRow
                                visible: toolbox.state.ready
                                Layout.fillWidth: true; rowSpacing: 10; columnSpacing: 10
                                columns: width >= 360 + saveLabel.implicitWidth + saveButton.reservedWidth ? 3 : 1
                                UiText { id: saveLabel; text: i18n.messages["download.save_location"]; role: "Secondary"; color: theme.state.secondary }
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    UiPathField {
                                        objectName: "assetDirectory"
                                        Layout.fillWidth: true; Layout.minimumWidth: 0
                                        text: toolbox.state.directory; enabled: !toolbox.state.toolBusy
                                        Accessible.name: i18n.messages["download.save_location"]
                                        onTextChanged: if (text !== toolbox.state.directory) toolbox.setField("directory", text)
                                    }
                                    UiButton { text: i18n.messages["common.browse"]; implicitHeight: 40; enabled: !toolbox.state.toolBusy; onClicked: toolbox.browse_requested() }
                                }
                                UiButton {
                                    id: saveButton
                                    TextMetrics { id: saveMetrics; font: saveButton.font; text: i18n.messages["toolbox.save_both"] }
                                    readonly property real reservedWidth: Math.ceil(saveMetrics.advanceWidth) + 60
                                    Layout.preferredWidth: Math.max(implicitWidth, reservedWidth)
                                    implicitHeight: 40
                                    Layout.alignment: Qt.AlignRight
                                    icon.source: toolbox.state.toolBusy ? "" : assetsBase + "icons/arrow_download_regular.svg"
                                    objectName: "toolbox-action"; appearance: "primary"
                                    text: toolbox.state.toolBusy ? i18n.messages["common.cancel"] : root.cover && root.subtitles ? i18n.messages["toolbox.save_both"] : root.cover || root.subtitles ? i18n.messages[root.modes[root.cover ? 0 : 1]] : i18n.messages["download.start"]
                                    enabled: toolbox.state.toolBusy || (!toolbox.state.busy && root.canSave)
                                    onClicked: toolbox.requestTool()
                                }
                            }
                            ColumnLayout {
                                objectName: "assetOptions"
                                visible: toolbox.state.ready && (coverReveal.progress > 0 || subtitleReveal.progress > 0)
                                Layout.fillWidth: true; Layout.topMargin: -12; spacing: 0
                                AssetReveal {
                                    id: coverReveal
                                    expanded: root.cover
                                    GridLayout {
                                        id: thumbnailBody; objectName: "toolbox-thumbnailPanel"
                                        width: parent.width; columnSpacing: 20; rowSpacing: 14
                                        columns: width >= 520 ? 2 : 1
                                        Thumbnail {
                                            visible: toolbox.state.thumbnailChoices.length > 0
                                            Layout.fillWidth: thumbnailBody.columns === 1
                                            Layout.preferredWidth: thumbnailBody.columns === 2 ? 208 : 0
                                            Layout.preferredHeight: Math.min(width * 9 / 16, 166)
                                            source: toolbox.state.thumbnail; imageFillMode: Image.PreserveAspectFit
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true; Layout.minimumWidth: 0; spacing: 8
                                            visible: toolbox.state.thumbnailChoices.length > 0
                                            UiText { visible: thumbnailBody.columns === 2; text: i18n.messages["toolbox.cover_size"]; role: "Secondary"; color: theme.state.secondary }
                                            UiCombo { objectName: "toolbox-thumbnailChoice"; Layout.fillWidth: true; model: toolbox.state.thumbnailChoices.map(function(row) { return row.label }); currentIndex: toolbox.state.thumbnailIndex; enabled: !toolbox.state.toolBusy && count > 0; accessibleName: i18n.messages["toolbox.best_thumbnail"]; onActivated: toolbox.selectThumbnail(currentIndex) }
                                        }
                                        UiText { Layout.fillWidth: true; visible: toolbox.state.thumbnailChoices.length === 0; text: i18n.messages["thumbnail.none"]; wrapMode: Text.Wrap; color: theme.state.secondary }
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
                                            UiText { Layout.fillWidth: true; text: i18n.messages[toolbox.state.toolSubtitleChoices.length && !toolbox.state.toolSubtitleLanguages.length ? "download.subtitle_embed_select" : "toolbox.manual_priority"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                                            UiSwitch {
                                                objectName: "toolbox-includeAuto"; Layout.fillWidth: true
                                                text: i18n.messages["download.auto_subtitles"]; enabled: !toolbox.state.toolBusy; checked: toolbox.state.includeAuto
                                                implicitHeight: Math.max(36, implicitContentHeight)
                                                contentItem: UiText { text: parent.text; leftPadding: 54; wrapMode: Text.Wrap; color: parent.enabled ? theme.state.text : theme.state.disabled }
                                                onToggled: toolbox.setIncludeAuto(checked)
                                            }
                                            UiCombo { objectName: "toolbox-subtitleFormat"; Layout.fillWidth: true; model: ["SRT", "VTT", "ASS"]; accessibleName: i18n.messages["download.subtitle_format"]; currentIndex: ["srt", "vtt", "ass"].indexOf(toolbox.state.toolSubtitleFormat); enabled: !toolbox.state.toolBusy; onActivated: toolbox.setToolSubtitleFormat(["srt", "vtt", "ass"][currentIndex]) }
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
                                                    enabled: !toolbox.state.toolBusy; checked: item.selected
                                                    spacing: 8; padding: 0
                                                    indicator: UiCheckIndicator { control: subtitleChoice }
                                                    contentItem: UiText { text: subtitleChoice.text; leftPadding: 28; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; color: subtitleChoice.enabled ? theme.state.text : theme.state.disabled }
                                                    onClicked: toolbox.selectToolSubtitle(item.code, !item.selected)
                                                }
                                            }
                                            UiText { Layout.fillWidth: true; visible: toolbox.state.toolSubtitleChoices.length === 0; text: i18n.messages["download.no_subtitles"]; role: "Caption"; color: theme.state.secondary; wrapMode: Text.Wrap }
                                        }
                                    }
                                }
                            }
                        }
                        SettingCard {
                            Layout.fillWidth: true; visible: toolbox.state.resultFiles.length > 0
                            title: toolbox.state.toolStatus
                            Repeater { model: toolbox.state.resultFiles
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
