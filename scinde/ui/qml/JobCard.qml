import QtQuick
import QtQuick.Layouts
import "components"

Rectangle {
    id: card
    required property int jobId
    required property string title
    required property string status
    required property real progress
    required property string message
    required property bool isUrl
    required property bool active

    readonly property color tone: status === "failed" ? Theme.danger
                                : status === "cancelled" ? Theme.textFaint
                                : Theme.accent

    implicitHeight: col.implicitHeight + 24
    radius: Theme.radiusSmall
    color: hover.hovered ? Theme.cardHover : Theme.card
    border.width: 1
    border.color: status === "running" ? Theme.alpha(Theme.accent, 0.35) : Theme.stroke
    HoverHandler { id: hover }

    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Icon { name: card.isUrl ? "link" : "waves"; size: 14; color: Theme.textDim }
            Text {
                Layout.fillWidth: true
                text: card.title
                color: Theme.text
                font.pixelSize: 13
                font.weight: Font.DemiBold
                elide: Text.ElideMiddle
            }
            Text {
                visible: card.status === "running"
                text: Math.round(card.progress * 100) + " %"
                color: Theme.accent
                font.pixelSize: 12
                font.weight: Font.DemiBold
            }
            Item {
                implicitWidth: 22; implicitHeight: 22
                Icon {
                    anchors.centerIn: parent
                    name: card.status === "done" ? "check" : "close"
                    size: 14
                    color: card.status === "done" ? Theme.accent : (closeHover.hovered ? Theme.text : Theme.textDim)
                }
                HoverHandler { id: closeHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: card.active ? backend.cancelJob(card.jobId) : backend.dismissJob(card.jobId) }
            }
        }
        GlowBar {
            Layout.fillWidth: true
            visible: card.status === "running" || card.status === "queued"
            value: card.progress
            color: card.tone
        }
        Text {
            Layout.fillWidth: true
            text: card.message
            color: card.status === "failed" ? Theme.danger : Theme.textDim
            font.pixelSize: 12
            elide: Text.ElideRight
            maximumLineCount: 2
            wrapMode: Text.WordWrap
        }
    }
}
