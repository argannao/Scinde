import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import "components"

C.Popup {
    id: root
    property Item backdrop: null
    signal runtimeRequested()
    parent: C.Overlay.overlay
    anchors.centerIn: parent
    width: 500
    modal: true
    padding: 26
    C.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.5) }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 }
        NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 200; easing.type: Easing.OutCubic }
    }

    background: GlassPanel {
        backdrop: root.backdrop
        tint: Qt.rgba(0.06, 0.07, 0.085, 0.82)
    }

    FolderDialog {
        id: folderDialog
        title: "Dossier d'export par défaut"
        currentFolder: "file:///" + backend.outputDir
        onAccepted: backend.setOutputDirUrl(selectedFolder)
    }

    contentItem: ColumnLayout {
        spacing: 14

        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: "Réglages"
                color: Theme.text
                font.pixelSize: 18
                font.weight: Font.DemiBold
            }
            GlassButton { compact: true; iconName: "close"; iconSize: 14; onClicked: root.close() }
        }

        SectionLabel { text: "Moteur IA"; Layout.topMargin: 6 }
        RowLayout {
            Layout.fillWidth: true
            Rectangle {
                width: 8; height: 8; radius: 4
                color: backend.engineReady ? Theme.accent : backend.runtimeState === "missing" ? Theme.warning : Theme.textFaint
            }
            Text {
                Layout.fillWidth: true
                text: backend.runtimeState === "missing" ? "Pas encore installé" : backend.engineLabel
                color: Theme.textDim
                font.pixelSize: 12
                elide: Text.ElideRight
            }
            GlassButton {
                visible: backend.runtimeState !== "dev"
                compact: true
                text: backend.runtimeState === "missing" ? "Installer…" : "Changer…"
                onClicked: root.runtimeRequested()
            }
        }

        SectionLabel { text: "Calcul" }
        Segmented {
            Layout.fillWidth: true
            model: [{ value: "auto", label: "Auto" }, { value: "cuda", label: "GPU" }, { value: "cpu", label: "Processeur" }]
            value: backend.device
            onActivated: (v) => backend.device = v
        }

        SectionLabel { text: "Qualité de séparation" }
        Segmented {
            Layout.fillWidth: true
            model: [{ value: 1, label: "Normale" }, { value: 2, label: "Élevée (×2)" }, { value: 5, label: "Max (×5)" }]
            value: backend.shifts
            onActivated: (v) => backend.shifts = v
        }
        Text {
            Layout.fillWidth: true
            text: "Plus de passes = un peu plus propre, mais proportionnellement plus long."
            color: Theme.textFaint
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }

        SectionLabel { text: "WAV" }
        Segmented {
            Layout.fillWidth: true
            model: [{ value: 16, label: "16 bits" }, { value: 24, label: "24 bits" }, { value: 32, label: "32 bits float" }]
            value: backend.wavBits
            onActivated: (v) => backend.wavBits = v
        }

        SectionLabel { text: "MP3" }
        Segmented {
            Layout.fillWidth: true
            model: [{ value: 192, label: "192 kb/s" }, { value: 256, label: "256 kb/s" }, { value: 320, label: "320 kb/s" }]
            value: backend.mp3Bitrate
            onActivated: (v) => backend.mp3Bitrate = v
        }

        SectionLabel { text: "Dossier d'export par défaut" }
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 44
            GlassField {
                anchors.fill: parent
                iconName: "folder"
                readOnly: true
                actionWidth: 40
                text: backend.outputDir
            }
            GlassButton {
                anchors.right: parent.right
                anchors.rightMargin: 5
                anchors.verticalCenter: parent.verticalCenter
                implicitHeight: 34
                text: "…"
                compact: true
                onClicked: folderDialog.open()
            }
        }

        Text {
            Layout.topMargin: 8
            text: "Scinde v" + backend.version + " · Demucs (Meta) · " + backend.engineLabel
            color: Theme.textFaint
            font.pixelSize: 11
        }
    }
}
