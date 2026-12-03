import QtQuick
import QtQuick.Layouts
import "components"

// Une source dans le mixeur.
Rectangle {
    id: strip
    required property int index
    required property string stem
    required property string label
    required property color tone
    required property real volume
    required property bool muted
    required property bool solo
    required property real level
    readonly property var player: backend.player

    implicitHeight: 92
    radius: Theme.radiusSmall
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0; color: Theme.alpha(strip.tone, strip.muted ? 0.02 : 0.09) }
        GradientStop { position: 0.6; color: Theme.card }
    }
    border.width: 1
    border.color: strip.solo ? Theme.alpha(strip.tone, 0.65) : Theme.stroke

    // Liseré de couleur à gauche.
    Rectangle {
        width: 3
        radius: 1.5
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: 12; leftMargin: 0 }
        color: strip.tone
        opacity: strip.muted ? 0.3 : 1
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        anchors.leftMargin: 16
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text {
                Layout.fillWidth: true
                text: strip.label
                color: strip.muted ? Theme.textFaint : Theme.text
                font.pixelSize: 14
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
            GlassButton {
                compact: true
                implicitHeight: 28
                implicitWidth: 34
                text: "M"
                checkable: true
                checked: strip.muted
                accent: Theme.danger
                onClicked: strip.player.setMuted(strip.index, checked)
            }
            GlassButton {
                compact: true
                implicitHeight: 28
                implicitWidth: 34
                text: "S"
                checkable: true
                checked: strip.solo
                accent: strip.tone
                onClicked: strip.player.setSolo(strip.index, checked)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            GlassSlider {
                Layout.fillWidth: true
                from: 0; to: 2
                value: strip.volume
                accent: strip.tone
                onMoved: strip.player.setVolume(strip.index, value)
            }
            Text {
                text: Math.round(strip.volume * 100) + " %"
                color: Theme.textDim
                font.pixelSize: 12
                Layout.preferredWidth: 38
                horizontalAlignment: Text.AlignRight
            }
        }
        GlowBar {
            Layout.fillWidth: true
            implicitHeight: 3
            value: strip.level
            color: strip.tone
        }
    }
}
