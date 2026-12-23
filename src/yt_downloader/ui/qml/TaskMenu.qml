import QtQuick
import QtQuick.Controls.Basic

// Use one command surface for the whole queue. Keep the exact clicked
// snapshot while open, even if a delegate is recycled for a different task.
UiMenu {
    id: actions
    objectName: "taskContextMenu"
    lightweight: true
    property Item owner: null
    property var task: ({id: "", cancel: false, cancelEnabled: false, retry: false,
                         pauseEnabled: false, resumeEnabled: false, open: false, folder: false})
    property bool choosing: false
    readonly property bool summary: task.kind === "summary"

    function present(card, point) {
        owner = card
        task = card.item
        choosing = card.choosing
        if (point) popup(card, point.x, point.y)
        else openAtButton(card.menuButton, true, 0)
    }
    onOwnerChanged: if (!owner && visible) close()
    onClosed: {
        if (owner && owner.item.id === task.id && owner.menuButton.visible)
            owner.menuButton.forceActiveFocus()
        owner = null
    }
    Connections {
        target: actions.owner
        function onItemChanged() {
            // A new progress tick is harmless. A different task or status
            // would change the action under the pointer.
            if (!actions.owner) return
            const row = actions.owner.item
            if (!row || row.id !== actions.task.id || row.status !== actions.task.status)
                actions.close()
        }
    }
    component Command: UiMenuItem {
        required property string command
        required property string labelKey
        required property string glyph
        objectName: "taskMenu-" + command + "-" + actions.task.id
        text: i18n.messages[labelKey]
        icon.source: assetsBase + "icons/" + glyph + "_regular.svg"
        implicitHeight: visible ? 36 : 0
        onTriggered: {
            if (actions.summary) download.summaryAction(actions.task.id, command)
            else download.taskAction(actions.task.id, command)
        }
    }
    spacing: 0
    implicitWidth: {
        let w = 184
        for (let i = 0; i < count; i++) {
            const entry = itemAt(i)
            if (entry) w = Math.max(w, entry.implicitWidth + 16)
        }
        return Math.min(w, actions.owner ? actions.owner.width - 24 : w)
    }
    Command {
        command: "details"; labelKey: actions.task.expanded ? "batch.hide_details" : "batch.details"
        glyph: "checklist"
        visible: actions.summary && !actions.choosing
    }
    Command {
        command: "pause"; labelKey: "task.action.pause"; glyph: "pause"
        visible: !actions.summary && actions.task.pauseEnabled
    }
    Command {
        command: "resume"; labelKey: "task.action.resume"; glyph: "resume"
        visible: !actions.summary && actions.task.resumeEnabled
    }
    Command {
        command: "cancel"; labelKey: "update.cancel_download"; glyph: "dismiss"
        visible: !actions.summary && actions.task.cancel && actions.task.cancelEnabled
    }
    Command {
        command: "retry"; labelKey: "action.retry"; glyph: "retry"
        visible: !actions.summary && actions.task.retry && !actions.choosing
    }
    Command {
        command: "open"; labelKey: "action.open_file"; glyph: "open"
        visible: !actions.summary && actions.task.open
    }
    Command {
        command: "folder"; labelKey: "action.open_folder"; glyph: "folder"
        visible: actions.summary || actions.task.folder
    }
    Command {
        command: "redownload"; labelKey: "action.redownload"; glyph: "retry"
        visible: !actions.summary && !actions.task.cancel && !actions.task.retry && !actions.choosing
        enabled: !download.state.busy
    }
    Command {
        command: "copy"; labelKey: "action.copy_link"; glyph: "copy"
        visible: !actions.summary
    }
    MenuSeparator {
        padding: 5
        contentItem: Rectangle { implicitHeight: 1; color: theme.state.stroke }
    }
    Command {
        objectName: "taskRemove-" + actions.task.id
        command: "remove"; glyph: "delete"; destructive: true
        labelKey: actions.task.cancel ? "app.delete_task_accept" : "task.remove_card"
        enabled: !actions.task.cancel || actions.task.cancelEnabled
    }
}
