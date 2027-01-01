import QtQuick

// ListView lays an inline header out above originY. Resizing that header
// moves originY and can also reposition contentY. Keep the logical offset
// from the header top through the whole layout, including animated changes.
QtObject {
    id: anchor
    required property var view
    required property var header
    property real offset: 0
    property bool pending: false
    property var target: null
    property real headerHeight: header ? header.height : 0
    property bool positioning: false
    property bool bottomAnchored: false
    property real bottomDistance: 0
    property bool mutating: false
    property real mutationHeaderHeight: 0
    property real renderedMutationHeader: -1
    property real renderedMutationContent: -1
    property real boundaryReserve: 0
    property real boundaryTarget: 0
    property real collapseStart: 0
    property real collapseExtent: 0
    property real collapseEnd: 0
    property bool finishingBoundary: false
    property bool removingLastTask: false
    property bool removalAnimating: false
    property bool rowsChanging: false
    property SequentialAnimation removalHold: SequentialAnimation {
        PauseAnimation { duration: (anchor.rowsChanging ? motion.standard : motion.fast) + 32 }
        ScriptAction { script: { anchor.removalAnimating = false; anchor.view.Window.window.update() } }
    }
    onOffsetChanged: if (boundary.running) {
        boundaryReserve = Math.max(0, offset - boundaryTarget)
        restore()
    }
    property NumberAnimation boundary: NumberAnimation {
        target: anchor; property: "offset"
        duration: motion.geometry
        easing.type: motion.easing
        onFinished: {
            anchor.mutating = true
            anchor.pending = true
            anchor.finishingBoundary = true
            anchor.renderedMutationHeader = -1
            anchor.renderedMutationContent = -1
            anchor.boundaryReserve = 0
            anchor.restore()
        }
    }

    function takeControl() {
        // User movement has precedence over a pending layout correction.
        if (mutating || boundary.running) {
            boundary.stop()
            layoutHold.stop()
            collapseExtent = 0
            removalHold.stop()
            mutating = false
            bottomAnchored = false
            boundaryReserve = 0
        }
        pending = false
        target = null
        offset = view.contentY - view.originY
        headerHeight = header.height
    }
    // Multiple frames may be presented between two geometry animation ticks.
    // Hold the bottom anchor until the entire disclosure animation has finished.
    property Timer layoutHold: Timer {
        interval: motion.geometry + 12
        onTriggered: {
            if (anchor.removingLastTask) {
                anchor.view.Window.window.update()
                return
            }
            anchor.restore()
            if (anchor.collapseExtent > 0) {
                // Removing the temporary footer resets contentY in a later
                // empty-list polish. Keep the logical offset until that pass.
                anchor.offset = anchor.collapseEnd
                anchor.finishingBoundary = true
                anchor.pending = true
                anchor.collapseExtent = 0
                anchor.restore()
                anchor.view.Window.window.update()
            } else {
                anchor.mutating = false
                anchor.settle()
            }
        }
    }
    function prepare(item, shrinkingHeight = 0, removingLast = false) {
        if (!removingLast) layoutHold.restart()
        rowsChanging = false
        boundary.stop()
        finishingBoundary = false
        removingLastTask = removingLast
        removalAnimating = removingLast
        if (removingLast) removalHold.restart()
        else removalHold.stop()
        boundaryReserve = 0
        mutating = true
        const viewportHeight = view.height
        const oldContentHeight = view.contentHeight
        const oldContentY = view.contentY
        mutationHeaderHeight = header.height
        renderedMutationHeader = -1
        renderedMutationContent = -1
        const anchorY = item.mapToItem(view, 0, 0).y
        // The controls precede the region they resize inside the same inline
        // header. Its logical offset preserves their captured screen Y.
        offset = item.mapToItem(view.contentItem, 0, 0).y - view.originY - anchorY
        const maximum = Math.max(0, oldContentHeight - viewportHeight)
        bottomDistance = Math.max(0, maximum - (oldContentY - view.originY))
        // A short queue can hit the end while the disclosure is still in
        // view. Following the growing bottom then scrolls the clicked button
        // out of reach. Preserve its screen position on expansion. Keep the
        // bottom for offscreen mutations and when shrinking back to the end.
        const expandingInView = shrinkingHeight === 0 && anchorY >= 0 && anchorY + item.height <= viewportHeight
        bottomAnchored = !removingLast && !expandingInView && view.count > 0
                         && maximum > 0 && bottomDistance <= 6
        if (removingLast) boundaryReserve = Math.max(0, shrinkingHeight)
        // If collapse would strand the viewport past the new end, spread
        // just that unavoidable distance over the animation, even in a queue
        // with a few tasks. A late clamp otherwise looks like a second jump.
        collapseStart = offset
        collapseEnd = Math.max(0, maximum - shrinkingHeight)
        collapseExtent = !removingLast && !bottomAnchored && offset > collapseEnd ? shrinkingHeight : 0
        schedule()
    }

    function seekBoundary(toEnd) {
        if (!header) return
        view.cancelFlick()
        takeControl()
        if (!view.count) {
            // With no delegate the entire form is a scrollable list header.
            view.contentY = view.originY + (toEnd ? Math.max(0, view.contentHeight - view.height) : 0)
            return
        }
        if (!toEnd) {
            view.positionViewAtBeginning()
            return
        }
        // Reuse the same bounded bottom anchor as an expanding disclosure.
        // The last cards can finish loading after ListView estimates the end.
        prepare(header)
        bottomAnchored = true
        bottomDistance = 0
        view.positionViewAtEnd()
        restore()
    }
    function prepareRows() {
        // Reserve the old extent through aggregation and disclosure. The
        // viewport stays put; if the new extent is shorter, clamp smoothly.
        prepare(header, Math.max(0, view.contentHeight - header.height), true)
        rowsChanging = true
        bottomAnchored = false
    }

    function schedule() {
        pending = true
        Qt.callLater(settle)
    }
    function positionAt(item) {
        target = item
        schedule()
    }
    function settle() {
        if (mutating || boundary.running) return
        if (target) {
            offset = target.mapToItem(view.contentItem, 0, 0).y - view.originY
            target = null
        }
        restore()
        offset = view.contentY - view.originY
        headerHeight = header.height
        pending = false
        bottomAnchored = false
    }
    function finishMutation() {
        // Only release bookkeeping after the corrected geometry was rendered.
        // Position changes happen synchronously in geometry handlers, never
        // here or on the following frame.
        if (!mutating || layoutHold.running) return
        if (removingLastTask && removalAnimating) return
        // A frame can swap before ListView has polished the resized header.
        // Keep the transaction until changed geometry has rendered stably.
        // Rows can also change height during a download, so do not require
        // the content delta to equal only the header delta.
        if (renderedMutationHeader !== header.height || renderedMutationContent !== view.contentHeight) {
            renderedMutationHeader = header.height
            renderedMutationContent = view.contentHeight
            view.Window.window.update()
            return
        }
        // The last native empty-list polish may reset contentY before its
        // notifications arrive. Commit our boundary target, not that reset.
        if (finishingBoundary) restore()
        offset = view.contentY - view.originY
        headerHeight = header.height
        mutating = false
        finishingBoundary = false
        pending = false
        bottomAnchored = false
        boundaryTarget = Math.min(offset, Math.max(0, view.contentHeight - boundaryReserve - view.height))
        if (boundaryReserve > 0 && offset > boundaryTarget) {
            // ListView can reset contentY when the animated footer reaches
            // zero. Keep the logical offset authoritative through that last
            // polish pass, including the animation's final value notification.
            pending = true
            boundary.from = offset
            boundary.to = boundaryTarget
            boundary.start()
        } else {
            if (boundaryReserve > 0) {
                // Footer removal itself is an empty-ListView layout mutation.
                mutating = true
                pending = true
                finishingBoundary = true
                renderedMutationHeader = -1
                renderedMutationContent = -1
            }
            boundaryReserve = 0
            restore()
            if (mutating) view.Window.window.update()
        }
    }
    property Connections frame: Connections {
        target: anchor.view.Window.window
        enabled: anchor.mutating
        function onFrameSwapped() { anchor.finishMutation() }
    }
    function restore() {
        const maximum = Math.max(0, view.contentHeight - view.height)
        // originY and contentHeight can notify separately in one polish pass.
        // Keep the desired logical offset until both have settled; clamping
        // that stored value against an intermediate height loses the anchor.
        let desired = bottomAnchored ? maximum - bottomDistance : offset
        if (mutating && collapseExtent > 0) {
            const delta = Math.max(0, mutationHeaderHeight - header.height)
            desired = collapseStart - (collapseStart - collapseEnd) * Math.min(1, delta / collapseExtent)
            offset = desired
        }
        positioning = true
        view.contentY = view.originY + Math.max(0, Math.min(desired, maximum))
        positioning = false
    }
    property Connections geometry: Connections {
        target: anchor.header
        function onHeightChanged() { anchor.schedule() }
    }
    function contentGeometryChanged() {
        // ListView also changes its estimated origin when recycling rows of
        // different heights. Outside a header/row transaction let it settle
        // the user's scroll first, including a direct jump to the final row.
        if (!header) return
        if (pending || mutating || boundary.running || header.height !== headerHeight) {
            restore()
            schedule()
        } else if (!positioning) {
            offset = view.contentY - view.originY
        }
    }
    property Connections viewport: Connections {
        target: anchor.view
        // Correct the inline-header origin during the same polish pass, before
        // the scene graph renders. A next-frame correction exposes a jump.
        function onOriginYChanged() { anchor.contentGeometryChanged() }
        function onContentHeightChanged() { anchor.contentGeometryChanged() }
        function onContentYChanged() {
            if (anchor.positioning || !anchor.header) return
            if (anchor.pending || anchor.header.height !== anchor.headerHeight) {
                anchor.restore()
                anchor.schedule()
            }
            else anchor.offset = anchor.view.contentY - anchor.view.originY
        }
    }
}
