import QtQuick
import QtQuick.Layouts
import "components"

Rectangle {
    id: card
    required property string entryId
    required property string title
    required property string model
    required property string duration
    required property string created
    required property string stems
    required property bool available
    required property bool isUrl
    required property bool current
    signal exportRequested(string entryId)
    signal deleteRequested(string entryId, string title)

    implicitHeight: col.implicitHeight + 26
    radius: Theme.radiusSmall
    color: current ? Theme.alpha(Theme.accent, 0.08) : hover.hovered ? Theme.cardHover : Theme.card
    border.width: 1
    border.color: current ? Theme.alpha(Theme.accent, 0.5) : Theme.stroke
    opacity: available ? 1 : 0.55

    HoverHandler { id: hover; cursorShape: card.available ? Qt.PointingHandCursor : Qt.ArrowCursor }
    TapHandler { onTapped: if (card.available) backend.loadEntry(card.entryId) }

    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 13 }
        spacing: 5
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Text {
                Layout.fillWidth: true
                text: card.title
                color: Theme.text
                font.pixelSize: 13
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
            GlassButton {
                visible: hover.hovered
                compact: true
                implicitHeight: 28
                iconName: "layers"
                iconSize: 14
                onClicked: backend.regenerate(card.entryId)  // avec le modèle choisi à gauche
            }
            GlassButton {
                visible: hover.hovered && card.available
                compact: true
                implicitHeight: 28
                iconName: "download"
                iconSize: 14
                onClicked: card.exportRequested(card.entryId)
            }
            GlassButton {
                visible: hover.hovered
                compact: true
                implicitHeight: 28
                iconName: "trash"
                iconSize: 14
                accent: Theme.danger
                onClicked: card.deleteRequested(card.entryId, card.title)
            }
        }
        Text {
            text: card.model + "  ·  " + card.duration + "  ·  " + card.created
            color: Theme.textDim
            font.pixelSize: 12
        }
        Text {
            Layout.fillWidth: true
            text: card.available ? card.stems : "Fichiers introuvables"
            color: card.available ? Theme.textFaint : Theme.danger
            font.pixelSize: 11
            elide: Text.ElideRight
        }
    }
}
