import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects

Menu {
    id: control
    property bool lightweight: false
    // UiButton scales on press. Anchor to its unscaled layout so the popup
    // stays at its final position throughout the button's release animation.
    function openAtButton(button: Item, alignRight: bool, gap: real) {
        const left = button.x + (alignRight ? button.width - control.width : 0)
        control.popup(button.parent, left, button.y + button.height + gap)
    }

    popupType: Popup.Item
    modal: true
    dim: false
    margins: 12
    padding: 6
    spacing: 2
    implicitWidth: 224
    font.family: theme.fontFamily("Body", "菜单")
    font.pointSize: theme.fontSize("Body")
    font.weight: theme.fontWeight("Body")
    palette.window: theme.state.elevated
    palette.text: theme.state.text
    palette.windowText: theme.state.text
    palette.highlight: theme.state.selection
    palette.highlightedText: theme.state.text
    transformOrigin: Item.TopLeft
    background: Rectangle {
        id: surface
        radius: 9
        color: theme.state.elevated
        border.color: control.lightweight ? theme.state.controlStroke : theme.state.stroke
        Loader {
            anchors.fill: parent; z: -1
            active: !control.lightweight
            sourceComponent: Component {
                RectangularShadow {
                    radius: surface.radius; blur: 18; offset.y: 5
                    color: theme.state.dark ? "#50000000" : "#200E1B30"
                }
            }
        }
        Rectangle {
            visible: control.lightweight
            z: -1; y: 3; x: -1; width: parent.width + 2; height: parent.height + 1
            radius: surface.radius + 1
            color: theme.state.dark ? "#33000000" : "#0F12233A"
        }
    }
    contentItem: ListView {
        implicitHeight: contentHeight
        model: control.contentModel
        currentIndex: control.currentIndex
        spacing: control.spacing
        clip: true
        interactive: contentHeight > height
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: UiScrollBar { compact: true }
    }
    opacity: 0; scale: lightweight ? 1 : motion.popupScale
    // A zero-duration close can leave the popup at full opacity on reuse.
    onAboutToShow: if (lightweight) opacity = 0
    enter: UiPopupEnter { duration: control.lightweight ? motion.micro : motion.popup }
    exit: UiPopupExit { duration: control.lightweight ? 0 : motion.popup }
}
