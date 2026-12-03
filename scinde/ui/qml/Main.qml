import QtQuick
import QtQuick.Window
import "components"

Window {
    id: win
    width: 1500
    height: 920
    minimumWidth: 1200
    minimumHeight: 760
    visible: true
    color: Theme.bg
    title: backend.player.loaded ? backend.player.title + " — Scinde" : "Scinde"

    readonly property int margin: 20
    property bool askedCheck: false

    Scene {
        id: scene
        anchors.fill: parent
        player: backend.player
    }

    TopBar {
        id: topBar
        anchors { left: parent.left; right: parent.right; top: parent.top }
        onSettingsRequested: settings.open()
        onVersionClicked: (hasUpdate) => {
            if (hasUpdate) updateCard.reopen()
            else { win.askedCheck = true; backend.toast("Recherche de mises à jour…", "info", ""); backend.checkUpdate() }
        }
    }

    SidePanel {
        id: side
        objectName: "side"
        backdrop: scene
        anchors { left: parent.left; top: topBar.bottom; bottom: parent.bottom; margins: win.margin; topMargin: 4 }
        width: 370
        onExportRequested: (id) => exporter.openFor(id)
    }

    MixerPanel {
        id: mixer
        backdrop: scene
        anchors { right: parent.right; top: topBar.bottom; bottom: parent.bottom; margins: win.margin; topMargin: 4 }
        width: 380
        onExportRequested: (id) => exporter.openFor(id)
    }

    Transport {
        id: transport
        // Centrée entre les panneaux, sans s'étirer sur les grands écrans.
        readonly property real area: mixer.x - (side.x + side.width)
        backdrop: scene
        height: 76
        width: Math.min(820, area - 56)
        x: side.x + side.width + (area - width) / 2
        anchors { bottom: parent.bottom; bottomMargin: win.margin }
    }

    // Invitation au centre tant que rien n'est chargé.
    Column {
        visible: !backend.player.loaded
        anchors.horizontalCenter: transport.horizontalCenter
        anchors.bottom: transport.top
        anchors.bottomMargin: 34
        spacing: 6
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Dépose un morceau pour le scinder"
            color: Theme.text
            font.pixelSize: 20
            font.weight: Font.Light
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Chaque anneau est une source : batterie, basse, autres, voix."
            color: Theme.textDim
            font.pixelSize: 13
        }
    }

    Toasts {
        backdrop: scene
        anchors { right: mixer.left; top: topBar.bottom; rightMargin: 28; topMargin: 4 }
    }

    // Glisser-déposer n'importe où dans la fenêtre.
    DropArea {
        id: drop
        anchors.fill: parent
        keys: ["text/uri-list", "text/plain"]
        onDropped: (ev) => {
            if (ev.hasUrls) backend.addFiles(ev.urls)
            else if (ev.hasText) backend.addUrl(ev.text)
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: 8
        visible: drop.containsDrag
        radius: 26
        color: Theme.alpha(Theme.accent, 0.06)
        border.width: 2
        border.color: Theme.alpha(Theme.accent, 0.8)
        Text {
            anchors.centerIn: parent
            text: "Lâche pour séparer"
            color: Theme.text
            font.pixelSize: 26
            font.weight: Font.Light
        }
    }

    UpdateCard {
        id: updateCard
        backdrop: scene
        anchors { right: parent.right; top: topBar.bottom; rightMargin: win.margin + 12; topMargin: 16 }
        z: 10
    }

    RuntimeDialog { id: runtimeDialog; objectName: "runtimeDialog"; backdrop: scene }

    Connections {
        target: backend
        function onRuntimeNeeded() { runtimeDialog.open() }
        function onUpdateChanged() {
            const st = backend.updateInfo.state
            if (win.askedCheck && (st === "none" || st === "error")) {
                win.askedCheck = false
                backend.toast(st === "none" ? "Scinde est à jour (v" + backend.version + ")."
                                            : "Impossible de vérifier les mises à jour pour l'instant.",
                              st === "none" ? "success" : "error", "")
            } else if (st !== "checking") {
                win.askedCheck = false
            }
        }
    }

    Timer {
        interval: 900
        running: true
        onTriggered: {
            if (backend.runtimeState === "missing") runtimeDialog.open()
            if (backend.previousVersion && backend.previousVersion !== backend.version)
                backend.toast("Scinde est passé en v" + backend.version + ".", "success", "")
        }
    }

    ExportDialog { id: exporter; objectName: "exporter"; backdrop: scene }
    SettingsDialog {
        id: settings
        objectName: "settings"
        backdrop: scene
        onRuntimeRequested: { settings.close(); runtimeDialog.open() }
    }

    Shortcut {
        sequence: "Space"
        enabled: backend.player.loaded && !(win.activeFocusItem && win.activeFocusItem.hasOwnProperty("cursorPosition"))
        onActivated: backend.player.toggle()
    }
}
