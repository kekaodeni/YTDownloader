import QtQuick

// Convert each semantic value to its Qt type once per theme change. Controls
// bind to these typed properties, including in the Windows contrast themes.
QtObject {
    readonly property bool dark: theme.fields.dark
    readonly property bool highContrast: theme.fields.highContrast

    readonly property color canvas: theme.fields.canvas
    readonly property color sidebar: theme.fields.sidebar
    readonly property color navEnd: theme.fields.navEnd
    readonly property color surface: theme.fields.surface
    readonly property color elevated: theme.fields.elevated
    readonly property color subtle: theme.fields.subtle
    readonly property color stroke: theme.fields.stroke
    readonly property color divider: theme.fields.divider
    readonly property color controlStroke: theme.fields.controlStroke

    readonly property color text: theme.fields.text
    readonly property color secondary: theme.fields.secondary
    readonly property color muted: theme.fields.muted
    readonly property color disabled: theme.fields.disabled

    readonly property color accent: theme.fields.accent
    readonly property color accentHover: theme.fields.accentHover
    readonly property color accentPressed: theme.fields.accentPressed
    readonly property color accentText: theme.fields.onAccent
    readonly property color selection: theme.fields.selection
    readonly property color navActive: theme.fields.navActive
    readonly property color navHover: theme.fields.navHover

    readonly property color primary: theme.fields.primary
    readonly property color primaryText: theme.fields.primaryText
    readonly property color primaryHover: theme.fields.primaryHover
    readonly property color primaryPressed: theme.fields.primaryPressed

    readonly property color danger: theme.fields.danger
    readonly property color warning: theme.fields.warning
    readonly property color success: theme.fields.success
    readonly property color badge: theme.fields.badge
}
