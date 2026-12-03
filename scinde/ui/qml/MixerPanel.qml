import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "components"

// Panneau de droite : une tranche par source (volume, mute, solo, niveau) + export.
GlassPanel {
    id: root
    signal exportRequested(string entryId)
    readonly property var player: backend.player

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                spacing: 3
                Layout.fillWidth: true
                SectionLabel { text: "Mixeur" }
                Text {
                    Layout.fillWidth: true
                    text: root.player.loaded ? root.player.title : "Aucun morceau"
                    color: root.player.loaded ? Theme.text : Theme.textFaint
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
            }
            GlassButton {
                visible: root.player.loaded
                compact: true
                iconName: "reset"
                iconSize: 15
                onClicked: root.player.reset()
            }
        }

        // Refaire la séparation avec le modèle choisi à gauche.
        GlassButton {
            Layout.fillWidth: true
            visible: root.player.loaded
            compact: true
            iconName: "layers"
            iconSize: 15
            text: "Regénérer avec le modèle " + (backend.models.find(m => m.name === backend.model) || {}).label
            onClicked: backend.regenerate(root.player.entryId)
        }

        // Tranches.
        ListView {
            id: strips
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 10
            model: root.player.tracks
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded; width: 6 }
            delegate: StemStrip { width: strips.width }

            Column {
                anchors.centerIn: parent
                width: parent.width - 30
                spacing: 10
                visible: !root.player.loaded
                Icon { name: "layers"; size: 28; color: Theme.textFaint; anchors.horizontalCenter: parent.horizontalCenter }
                Text {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    text: "Sépare un morceau, ou ouvre une séparation depuis l'historique."
                    color: Theme.textFaint
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
            }
        }

        // Volume général.
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            visible: root.player.loaded
            Icon { name: "volume"; size: 17; color: Theme.textDim }
            GlassSlider {
                Layout.fillWidth: true
                from: 0; to: 1.5
                value: root.player.master
                accent: "#e2e8f0"
                onMoved: root.player.master = value
            }
            Text {
                text: Math.round(root.player.master * 100) + " %"
                color: Theme.textDim
                font.pixelSize: 12
                Layout.preferredWidth: 38
                horizontalAlignment: Text.AlignRight
            }
        }

        GlassButton {
            Layout.fillWidth: true
            primary: true
            enabled: root.player.loaded
            iconName: "download"
            text: "Exporter les pistes"
            onClicked: root.exportRequested(root.player.entryId)
        }
    }
}
