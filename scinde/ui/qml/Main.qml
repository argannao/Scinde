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

    Scene {
        id: scene
        anchors.fill: parent
        player: backend.player
    }

    TopBar {
        id: topBar
        anchors { left: parent.left; right: parent.right; top: parent.top }
        onSettingsRequested: settings.open()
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
        backdrop: scene
        height: 76
        anchors { left: side.right; right: mixer.left; bottom: parent.bottom; margins: win.margin; leftMargin: 28; rightMargin: 28 }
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

    ExportDialog { id: exporter; objectName: "exporter"; backdrop: scene }
    SettingsDialog { id: settings; objectName: "settings"; backdrop: scene }

    Shortcut {
        sequence: "Space"
        enabled: backend.player.loaded && !(win.activeFocusItem && win.activeFocusItem.hasOwnProperty("cursorPosition"))
        onActivated: backend.player.toggle()
    }
}
