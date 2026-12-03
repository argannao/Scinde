import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import "components"

// Panneau de gauche : import (fichiers, lien, options, file d'attente) et historique.
GlassPanel {
    id: root
    signal exportRequested(string entryId)
    property string tab: "import"

    FileDialog {
        id: fileDialog
        title: "Choisir des morceaux"
        fileMode: FileDialog.OpenFiles
        nameFilters: ["Audio et vidéo (*.mp3 *.wav *.flac *.ogg *.m4a *.aac *.opus *.wma *.aiff *.aif *.mp4 *.mkv *.webm *.mov)", "Tous les fichiers (*)"]
        onAccepted: backend.addFiles(selectedFiles)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 18

        Segmented {
            Layout.fillWidth: true
            model: [{ value: "import", label: "Importer" }, { value: "history", label: "Historique" }]
            value: root.tab
            onActivated: (v) => root.tab = v
        }

        // ---------------------------------------------------------------- Import
        ColumnLayout {
            visible: root.tab === "import"
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // Zone de dépôt.
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 150
                Shape {
                    anchors.fill: parent
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeColor: dropHover.hovered ? Theme.alpha(Theme.accent, 0.7) : Theme.strokeStrong
                        strokeWidth: 1.2
                        strokeStyle: ShapePath.DashLine
                        dashPattern: [5, 5]
                        fillColor: dropHover.hovered ? Theme.alpha(Theme.accent, 0.05) : Qt.rgba(1, 1, 1, 0.02)
                        PathRectangle { x: 0.5; y: 0.5; width: root.width - root.padding * 2 - 1; height: 149; radius: 18 }
                    }
                }
                HoverHandler { id: dropHover }
                TapHandler { onTapped: fileDialog.open() }
                Column {
                    anchors.centerIn: parent
                    spacing: 10
                    Rectangle {
                        width: 46; height: 46; radius: 23
                        anchors.horizontalCenter: parent.horizontalCenter
                        color: Theme.alpha(Theme.accent, 0.12)
                        border.width: 1
                        border.color: Theme.alpha(Theme.accent, 0.45)
                        Icon { anchors.centerIn: parent; name: "upload"; size: 20; color: Theme.accent }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "Glisse tes morceaux ici"
                        color: Theme.text
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: "ou clique pour parcourir · MP3, WAV, FLAC, M4A…"
                        color: Theme.textFaint
                        font.pixelSize: 12
                    }
                }
            }

            // Lien YouTube.
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 44
                GlassField {
                    id: urlField
                    anchors.fill: parent
                    iconName: "link"
                    actionWidth: 40
                    placeholderText: "Coller un lien YouTube…"
                    onAccepted: root.submitUrl()
                }
                GlassButton {
                    anchors.right: parent.right
                    anchors.rightMargin: 5
                    anchors.verticalCenter: parent.verticalCenter
                    implicitHeight: 34
                    iconName: "plus"
                    iconSize: 16
                    primary: urlField.text.length > 0
                    enabled: urlField.text.trim().length > 0
                    onClicked: root.submitUrl()
                }
            }

            // Options de séparation.
            SectionLabel { text: "Modèle"; Layout.topMargin: 6 }
            Segmented {
                Layout.fillWidth: true
                columns: 2
                model: backend.models.map(m => ({ value: m.name, label: m.label }))
                value: backend.model
                onActivated: (v) => backend.model = v
            }
            Text {
                Layout.fillWidth: true
                text: {
                    const m = backend.models.find(x => x.name === backend.model)
                    return m ? m.description + "\n" + m.stems : ""
                }
                color: Theme.textDim
                font.pixelSize: 12
                lineHeight: 1.25
                wrapMode: Text.WordWrap
            }
            GlassSwitch {
                Layout.fillWidth: true
                text: "Voix + instrumental seulement"
                checked: backend.vocalsOnly
                onToggled: backend.vocalsOnly = checked
            }

            // File d'attente.
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 6
                SectionLabel { text: "File d'attente" }
                Item { Layout.fillWidth: true }
                Text {
                    visible: backend.jobs.count > backend.activeJobs
                    text: "Vider"
                    color: clearHover.hovered ? Theme.text : Theme.textDim
                    font.pixelSize: 12
                    HoverHandler { id: clearHover; cursorShape: Qt.PointingHandCursor }
                    TapHandler { onTapped: backend.clearFinishedJobs() }
                }
            }
            ListView {
                id: jobList
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 8
                model: backend.jobs
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded; width: 6 }
                delegate: JobCard { width: jobList.width }
                Text {
                    anchors.centerIn: parent
                    visible: jobList.count === 0
                    text: "Rien en cours."
                    color: Theme.textFaint
                    font.pixelSize: 12
                }
            }
        }

        // ------------------------------------------------------------- Historique
        ListView {
            id: historyList
            visible: root.tab === "history"
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            model: backend.history
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded; width: 6 }
            delegate: HistoryCard {
                width: historyList.width
                onExportRequested: (id) => root.exportRequested(id)
                onDeleteRequested: (id, title) => { deletePopup.entryId = id; deletePopup.title = title; deletePopup.open() }
            }
            Text {
                anchors.centerIn: parent
                width: parent.width - 40
                horizontalAlignment: Text.AlignHCenter
                visible: historyList.count === 0
                text: "Tes séparations apparaîtront ici."
                color: Theme.textFaint
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
        }
    }

    function submitUrl() {
        if (backend.addUrl(urlField.text))
            urlField.clear()
    }

    C.Popup {
        id: deletePopup
        property string entryId: ""
        property string title: ""
        parent: C.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        width: 400
        padding: 22
        background: Rectangle {
            radius: Theme.radius
            color: Theme.panelSolid
            border.width: 1
            border.color: Theme.strokeStrong
        }
        C.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
        contentItem: ColumnLayout {
            spacing: 14
            Text {
                text: "Retirer « " + deletePopup.title + " » ?"
                color: Theme.text
                font.pixelSize: 16
                font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            Text {
                text: "Tu peux garder les pistes sur le disque ou les supprimer définitivement."
                color: Theme.textDim
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            RowLayout {
                Layout.topMargin: 6
                spacing: 10
                GlassButton {
                    text: "Annuler"
                    compact: true
                    onClicked: deletePopup.close()
                }
                Item { Layout.fillWidth: true }
                GlassButton {
                    text: "Retirer"
                    compact: true
                    onClicked: { backend.removeEntry(deletePopup.entryId, false); deletePopup.close() }
                }
                GlassButton {
                    text: "Supprimer les fichiers"
                    compact: true
                    primary: true
                    accent: Theme.danger
                    onClicked: { backend.removeEntry(deletePopup.entryId, true); deletePopup.close() }
                }
            }
        }
    }
}
