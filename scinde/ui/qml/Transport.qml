import QtQuick
import QtQuick.Layouts
import "components"

// Barre de lecture flottante.
GlassPanel {
    id: root
    readonly property var player: backend.player
    padding: 12
    radius: height / 2

    function fmt(s) {
        s = Math.max(0, Math.floor(s || 0))
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0")
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 4
        anchors.rightMargin: 10
        spacing: 14
        enabled: root.player.loaded

        GlassButton {
            implicitHeight: 52
            primary: true
            iconName: root.player.playing ? "pause" : "play"
            iconSize: 20
            onClicked: root.player.toggle()
        }
        GlassButton {
            compact: true
            implicitHeight: 36
            iconName: "stop"
            iconSize: 14
            onClicked: root.player.stop()
        }
        Text {
            text: root.fmt(seek.pressed ? seek.value : root.player.position)
            color: Theme.text
            font.pixelSize: 13
            font.features: { "tnum": 1 }
            Layout.preferredWidth: 40
            horizontalAlignment: Text.AlignRight
        }
        GlassSlider {
            id: seek
            Layout.fillWidth: true
            from: 0
            to: Math.max(root.player.duration, 0.01)
            accent: "#e2e8f0"
            trackHeight: 5
            Binding on value { when: !seek.pressed; value: root.player.position }
            onPressedChanged: if (!pressed) root.player.seek(value)
        }
        Text {
            text: root.fmt(root.player.duration)
            color: Theme.textDim
            font.pixelSize: 13
            font.features: { "tnum": 1 }
            Layout.preferredWidth: 40
        }
        GlassButton {
            compact: true
            implicitHeight: 36
            iconName: "loop"
            iconSize: 15
            checkable: true
            checked: root.player.loop
            onClicked: root.player.loop = checked
        }
    }
}
