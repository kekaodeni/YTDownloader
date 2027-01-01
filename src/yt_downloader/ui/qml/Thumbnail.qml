import QtQuick

Rectangle {
    id: root
    property string source: ""
    property string placeholder: i18n.messages["thumbnail.none"]
    // For aspect-fit covers the visual width depends on the decoded aspect
    // ratio. Request pixels from the fixed allocation, never from that ratio.
    property real decodeExtent: width
    // Qt multiplies the logical sourceSize by the window's device pixel
    // ratio before asking the provider for pixels.
    readonly property int decodeWidth: Math.max(64, Math.min(960, Math.ceil(decodeExtent / 64) * 64))
    property bool pending: false
    property string current: ""
    property int imageFillMode: Image.PreserveAspectCrop
    readonly property real sourceAspectRatio: incoming.status === Image.Ready && incoming.implicitHeight > 0
        ? incoming.implicitWidth / incoming.implicitHeight
        : outgoing.status === Image.Ready && outgoing.implicitHeight > 0 ? outgoing.implicitWidth / outgoing.implicitHeight : 16 / 9
    color: uiColors.subtle
    property color surround: uiColors.surface
    radius: 7
    clip: true
    // A parse may replace a cover several times within the same UI event.
    // Let the event return before Qt cancels a previous asynchronous request.
    // The provider runs on an image thread and also needs the Python GIL.
    onSourceChanged: Qt.callLater(loadLatest)
    function loadLatest() {
        if (incoming.source.toString() === source && incoming.status !== Image.Error) return
        if (incoming.status === Image.Ready && incoming.opacity > 0.5) current = incoming.source
        else current = ""
        incoming.source = ""
        incoming.opacity = 0
        incoming.source = source
        if (!source) current = ""
    }
    UiText { anchors.centerIn: parent; text: root.placeholder; role: "Caption"; color: uiColors.muted; visible: !root.pending && !root.current && (incoming.status === Image.Null || incoming.status === Image.Error) }
    Image { id: outgoing; anchors.fill: parent; source: root.current; fillMode: root.imageFillMode; asynchronous: true; cache: true; sourceSize.width: root.decodeWidth; sourceSize.height: root.decodeWidth }
    Image {
        id: incoming
        anchors.fill: parent
        opacity: 0
        fillMode: root.imageFillMode
        asynchronous: true
        cache: true
        sourceSize.width: root.decodeWidth; sourceSize.height: root.decodeWidth
        Behavior on opacity { enabled: incoming.status === Image.Ready; NumberAnimation { duration: motion.imageFade; easing.type: motion.easing } }
        onOpacityChanged: if (opacity === 1 && status === Image.Ready) root.current = ""
        onStatusChanged: {
            if (status === Image.Ready) opacity = 1
            else if (status === Image.Error) root.current = ""
        }
    }
    // A clipped outer stroke rounds the image without an offscreen layer.
    Rectangle {
        anchors.fill: parent; anchors.margins: -8
        color: "transparent"; radius: 8 + root.radius
        border.width: 8; border.color: root.surround
    }
}
