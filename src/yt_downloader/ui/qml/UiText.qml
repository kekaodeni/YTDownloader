import QtQuick

Text {
    property string role: "Body"
    color: uiColors.text
    font.family: theme.fontFamily(role, text)
    font.pointSize: role === "PageTitle" ? 21 : theme.fontSize(role)
    font.weight: theme.fontWeight(role)
    textFormat: Text.PlainText
    renderType: Text.QtRendering
    verticalAlignment: Text.AlignVCenter
}
