import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ComboBox {
    id: control
    // Qt resets currentIndex when a translated string-list model is replaced.
    // Re-evaluate the presentation index even when only the labels changed.
    property int valueIndex: 0
    currentIndex: model && count > 0 ? valueIndex : -1
    implicitHeight: 40
    implicitWidth: 200
    leftPadding: 12
    rightPadding: 34
    font.family: theme.fontFamily("Body", displayText)
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    Accessible.name: control.accessibleName
    property string accessibleName: i18n.messages["ui.select_option"]
    property bool subtleOverscroll: true
    enum InitialPosition { PreferSelectedCenter, Top }
    property int initialPosition: UiCombo.PreferSelectedCenter
    readonly property real optionHeight: 38
    Keys.onPressed: function(event) {
        if (popup.visible && (event.text.length > 0 || [Qt.Key_Up, Qt.Key_Down, Qt.Key_Home, Qt.Key_End, Qt.Key_PageUp, Qt.Key_PageDown].indexOf(event.key) >= 0)) {
            options.initializingViewport = false
            Qt.callLater(function() { if (control.popup.visible) options.positionViewAtIndex(control.highlightedIndex, ListView.Contain) })
        }
        event.accepted = false
    }
    contentItem: UiText {
        text: control.displayText
        font.pointSize: control.flat ? 11.25 : control.font.pointSize
        color: control.enabled ? uiColors.text : uiColors.disabled
        elide: Text.ElideRight
    }
    indicator: Image {
        width: 16; height: 16
        x: control.width - 27; y: (control.height - height) / 2
        rotation: control.popup.visible ? 180 : 0
        Behavior on rotation { NumberAnimation { duration: motion.reduced ? 0 : motion.popup; easing.type: motion.easing } }
        source: iconsBase + "chevron_down_" + (uiColors.dark ? "dark" : "light") + ".svg"
    }
    background: UiInputFrame {
        flat: control.flat
        focused: control.visualFocus || control.popup.visible
        interactive: control.enabled
        hovered: control.hovered
    }
    delegate: ItemDelegate {
        // Native ComboBox connects AbstractButton.hoveredChanged to a
        // positionViewAtIndex call. Keep pointer feedback separate so a
        // partially visible row cannot scroll the popup just by hovering.
        hoverEnabled: false
        HoverHandler { id: optionHover }
        objectName: control.objectName + "-option-" + index
        // Keep the highlight edge aligned with the popup padding. Only the
        // label needs clearance when a scrollbar overlays a long list.
        width: options.width; height: control.optionHeight
        rightPadding: leftPadding + (optionBar.visible ? optionBar.width + optionBar.edgeInset : 0)
        highlighted: control.highlightedIndex === index
        readonly property bool selectedOption: control.currentIndex === index
        contentItem: RowLayout {
            spacing: 8
            UiText { text: "\u2713"; color: uiColors.accent; Layout.preferredWidth: 16; horizontalAlignment: Text.AlignHCenter; opacity: control.currentIndex === index ? 1 : 0; Accessible.ignored: true }
            UiText { Layout.fillWidth: true; text: modelData; elide: Text.ElideRight }
        }
        background: Rectangle {
            radius: 6
            // Interpolating transparent black over the popup creates a dark
            // intermediate frame on both entry and exit. Match its surface.
            // The checkmark keeps the committed value visible while keyboard
            // navigation previews another row with the single blue highlight.
            color: parent.highlighted || (control.highlightedIndex < 0 && parent.selectedOption) ? uiColors.selection
                   : optionHover.hovered ? uiColors.subtle : uiColors.elevated
            Behavior on color { ColorAnimation { duration: motion.micro; easing.type: motion.easing } }
        }
    }
    popup: Popup {
        objectName: "popup-" + control.objectName
        y: control.height + 5
        width: control.width
        padding: 6
        implicitHeight: Math.min(contentItem.implicitHeight + 12, 280)
        background: Rectangle { color: uiColors.elevated; radius: 10; border.color: uiColors.stroke }
        contentItem: ListView {
            id: options
            objectName: "options-" + control.objectName
            clip: true
            implicitHeight: contentHeight
            // All dropdowns share bounded native scrolling. The optional pulse
            // moves only visual content, never the viewport or scrollbar.
            boundsBehavior: Flickable.StopAtBounds
            property real elasticOffset: 0
            property int feedbackDirection: 0
            property bool initializingViewport: false
            contentItem.transform: Translate { y: options.elasticOffset }
            function initialContentY() {
                const top = originY
                const viewportHeight = height > 0 ? height : Math.max(0, control.popup.implicitHeight - control.popup.topPadding - control.popup.bottomPadding)
                const bottom = top + Math.max(0, contentHeight - viewportHeight)
                if (control.initialPosition === UiCombo.Top || control.currentIndex < 0 || control.currentIndex >= count || bottom <= top) return top
                const row = itemAtIndex(control.currentIndex)
                const rowTop = row ? row.y : top + control.currentIndex * control.optionHeight
                const rowHeight = row ? row.height : control.optionHeight
                return Math.max(top, Math.min(bottom, rowTop + (rowHeight - viewportHeight) / 2))
            }
            function applyInitialPosition() {
                if (!initializingViewport) return
                const targetY = initialContentY()
                if (Math.abs(contentY - targetY) > 0.01) contentY = targetY
            }
            onHeightChanged: applyInitialPosition()
            onContentHeightChanged: applyInitialPosition()
            function cancelFeedback() {
                rebound.stop()
                elasticOffset = 0
            }
            function atFeedbackEdge(direction) {
                const bottom = originY + Math.max(0, contentHeight - height)
                return direction > 0 ? contentY <= originY + 0.5 : contentY >= bottom - 0.5
            }
            onContentYChanged: {
                // ComboBox's native visibleChanged callback explicitly places
                // the highlighted row at Beginning. Keep this opening-only
                // viewport guard synchronous, before any frame is rendered.
                if (initializingViewport) {
                    applyInitialPosition()
                    return
                }
                if (rebound.running && !atFeedbackEdge(feedbackDirection)) cancelFeedback()
            }
            // One outward gesture starts one complete pulse. Events during
            // that pulse keep native scrolling, without resetting translation.
            WheelHandler {
                target: null
                blocking: false
                enabled: control.subtleOverscroll
                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                onWheel: function(event) {
                    options.initializingViewport = false
                    const delta = event.pixelDelta.y || event.angleDelta.y
                    if (delta !== 0) {
                        const direction = delta > 0 ? 1 : -1
                        if (rebound.running && direction !== options.feedbackDirection) options.cancelFeedback()
                        if (!motion.reduced && options.atFeedbackEdge(direction) && !rebound.running) {
                            options.feedbackDirection = direction
                            rebound.start()
                        }
                    }
                    event.accepted = false
                }
            }
            SequentialAnimation {
                id: rebound
                NumberAnimation {
                    target: options; property: "elasticOffset"
                    to: options.feedbackDirection * 4
                    duration: motion.edgeIn; easing.type: motion.easing
                }
                NumberAnimation {
                    target: options; property: "elasticOffset"
                    to: 0
                    duration: motion.edgeOut; easing.type: motion.easing
                }
            }
            Connections {
                target: motion
                function onReducedChanged() { if (motion.reduced) options.cancelFeedback() }
            }
            // Prepare rows before visibility so the first rendered frame can
            // already contain the selected item, without a delayed scroll.
            model: control.popup.visible || initializingViewport ? control.delegateModel : null
            // Hover is a visual state, not a request to scroll the viewport.
            currentIndex: -1
            ScrollBar.vertical: UiScrollBar { id: optionBar; compact: true; z: 1 }
        }
        onAboutToShow: {
            options.initializingViewport = true
            options.cancelFeedback()
            options.cancelFlick()
            options.forceLayout()
            options.applyInitialPosition()
        }
        onVisibleChanged: {
            if (visible) {
                options.forceLayout()
                options.applyInitialPosition()
                // Release only the construction guard; never reposition a
                // rendered popup. Wheel/keyboard input releases it immediately.
                Qt.callLater(function() { options.initializingViewport = false })
            }
            else options.initializingViewport = false
        }
        onClosed: options.cancelFeedback()
        // A wide list must not slide sideways as the pointer enters it.
        opacity: 0
        enter: Transition { NumberAnimation { property: "opacity"; to: 1; duration: motion.popup; easing.type: motion.easing } }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: motion.micro; easing.type: motion.exitEasing } }
    }
}
