import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import "components"

// Choix des pistes à exporter, du mode (séparées / un seul fichier), du format et du dossier.
C.Popup {
    id: root
    property Item backdrop: null
    property string entryId: ""
    property string title: ""
    property var stems: []
    property var selected: ({})
    property bool merge: false
    property string format: "wav"
    property bool busy: false
    readonly property int count: Object.keys(selected).filter(k => selected[k]).length

    function openFor(id) {
        entryId = id
        title = backend.entryTitle(id)
        stems = backend.entryStems(id)
        const sel = {}
        for (const s of stems) sel[s.stem] = true
        selected = sel
        merge = backend.exportMerge
        format = backend.exportFormat
        busy = false
        open()
    }
    function toggle(stem, on) {
        const sel = Object.assign({}, selected)
        sel[stem] = on
        selected = sel
    }
    function setAll(on) {
        const sel = {}
        for (const s of stems) sel[s.stem] = on
        selected = sel
    }

    parent: C.Overlay.overlay
    anchors.centerIn: parent
    width: 540
    modal: true
    padding: 0
    closePolicy: busy ? C.Popup.NoAutoClose : C.Popup.CloseOnEscape | C.Popup.CloseOnPressOutside
    C.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.5) }

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 }
        NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 200; easing.type: Easing.OutCubic }
    }

    Connections {
        target: backend
        function onExportFinished(ok) {
            root.busy = false
            if (ok) root.close()
        }
    }

    FolderDialog {
        id: folderDialog
        title: "Dossier d'export"
        currentFolder: "file:///" + backend.outputDir
        onAccepted: backend.setOutputDirUrl(selectedFolder)
    }

    background: GlassPanel {
        backdrop: root.backdrop
        tint: Qt.rgba(0.06, 0.07, 0.085, 0.82)
    }

    contentItem: ColumnLayout {
        spacing: 16
        anchors.margins: 26

        // En-tête.
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 24
            Layout.leftMargin: 26
            Layout.rightMargin: 20
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                SectionLabel { text: "Exporter" }
                Text {
                    Layout.fillWidth: true
                    text: root.title
                    color: Theme.text
                    font.pixelSize: 18
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
            }
            GlassButton { compact: true; iconName: "close"; iconSize: 14; enabled: !root.busy; onClicked: root.close() }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 26
            Layout.rightMargin: 26
            spacing: 16

            // Pistes.
            RowLayout {
                Layout.fillWidth: true
                SectionLabel { text: "Pistes" }
                Item { Layout.fillWidth: true }
                Text {
                    text: root.count === root.stems.length ? "Aucune" : "Toutes"
                    color: allHover.hovered ? Theme.text : Theme.textDim
                    font.pixelSize: 12
                    HoverHandler { id: allHover; cursorShape: Qt.PointingHandCursor }
                    TapHandler { onTapped: root.setAll(root.count !== root.stems.length) }
                }
            }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 10
                rowSpacing: 10
                Repeater {
                    model: root.stems
                    GlassCheck {
                        required property var modelData
                        Layout.fillWidth: true
                        text: modelData.label
                        accent: modelData.color
                        checked: !!root.selected[modelData.stem]
                        onToggled: root.toggle(modelData.stem, checked)
                    }
                }
            }

            // Mode.
            SectionLabel { text: "Mode" }
            Segmented {
                Layout.fillWidth: true
                model: [{ value: false, label: "Un fichier par piste" }, { value: true, label: "Mixées en un seul" }]
                value: root.merge
                onActivated: (v) => root.merge = v
            }

            // Format.
            SectionLabel { text: "Format" }
            Segmented {
                Layout.fillWidth: true
                model: backend.formats
                value: root.format
                onActivated: (v) => root.format = v
            }
            Text {
                Layout.fillWidth: true
                text: root.format === "mp3" ? "MP3 " + backend.mp3Bitrate + " kb/s"
                    : root.format === "wav" ? "WAV " + (backend.wavBits === 32 ? "32 bits flottant" : backend.wavBits + " bits")
                    : "FLAC 24 bits, sans perte"
                color: Theme.textFaint
                font.pixelSize: 12
            }

            // Dossier.
            SectionLabel { text: "Dossier" }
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
        }

        // Actions.
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 26
            Layout.rightMargin: 26
            Layout.bottomMargin: 26
            Layout.topMargin: 6
            spacing: 10
            Text {
                Layout.fillWidth: true
                text: root.busy ? "Export en cours…"
                    : root.count === 0 ? "Choisis au moins une piste."
                    : root.merge && root.count > 1 ? root.count + " pistes → 1 fichier"
                    : root.count + (root.count > 1 ? " fichiers" : " fichier")
                color: root.count === 0 ? Theme.warning : Theme.textDim
                font.pixelSize: 12
            }
            GlassButton { text: "Annuler"; enabled: !root.busy; onClicked: root.close() }
            GlassButton {
                primary: true
                iconName: "download"
                text: "Exporter"
                enabled: root.count > 0 && !root.busy
                onClicked: {
                    root.busy = true
                    const chosen = root.stems.map(s => s.stem).filter(s => root.selected[s])
                    backend.exportEntry(root.entryId, chosen, root.merge, root.format, "")
                }
            }
        }
    }
}
