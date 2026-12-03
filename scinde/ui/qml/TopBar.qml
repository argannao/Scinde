import QtQuick
import QtQuick.Layouts
import "components"

Item {
    id: root
    signal settingsRequested()
    signal versionClicked(bool hasUpdate)
    implicitHeight: 72
    readonly property var player: backend.player

    function fmt(s) {
        s = Math.round(s || 0)
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0")
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 26
        anchors.rightMargin: 22
        spacing: 26

        Row {
            spacing: 12
            Image {
                source: "icons/logo.svg"
                sourceSize: Qt.size(68, 68)
                width: 34; height: 34
                anchors.verticalCenter: parent.verticalCenter
            }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Text {
                    text: "SCINDE"
                    color: Theme.text
                    font.pixelSize: 17
                    font.weight: Font.DemiBold
                    font.letterSpacing: 4
                }
                Text {
                    text: "Séparation de pistes · v" + backend.version
                    color: Theme.textFaint
                    font.pixelSize: 11
                }
            }
        }

        Rectangle { width: 1; height: 30; color: Theme.stroke }

        Stat {
            iconName: "layers"
            label: "Pistes\nactives"
            value: root.player.loaded ? String(root.player.tracks.count) : "–"
        }
        Rectangle { width: 1; height: 30; color: Theme.stroke }
        Stat {
            iconName: "waves"
            label: "Durée du\nmorceau"
            value: root.player.loaded ? root.fmt(root.player.duration) : "–"
        }
        Rectangle { width: 1; height: 30; color: Theme.stroke }
        Stat {
            iconName: "download"
            label: "En\ncours"
            value: String(backend.activeJobs)
            valueColor: backend.activeJobs > 0 ? Theme.accent : Theme.text
        }

        Item { Layout.fillWidth: true }

        // État du moteur de calcul.
        Rectangle {
            Layout.preferredHeight: 36
            Layout.preferredWidth: engineRow.implicitWidth + 28
            radius: 18
            color: Qt.rgba(1, 1, 1, 0.04)
            border.width: 1
            border.color: Theme.stroke
            Row {
                id: engineRow
                anchors.centerIn: parent
                spacing: 9
                Rectangle {
                    width: 8; height: 8; radius: 4
                    anchors.verticalCenter: parent.verticalCenter
                    color: backend.engineReady ? Theme.accent : Theme.warning
                    SequentialAnimation on opacity {
                        running: !backend.engineReady
                        loops: Animation.Infinite
                        NumberAnimation { to: 0.3; duration: 600 }
                        NumberAnimation { to: 1; duration: 600 }
                    }
                }
                Icon { name: "cpu"; size: 15; color: Theme.textDim; anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: backend.engineLabel
                    color: Theme.textDim
                    font.pixelSize: 12
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }

        // Version : clic = vérifier les mises à jour (ou rouvrir la carte).
        Rectangle {
            id: versionChip
            readonly property var upd: backend.updateInfo
            readonly property bool hasUpdate: ["available", "progress", "ready", "manual"].indexOf(upd.state) >= 0
            Layout.preferredHeight: 36
            Layout.preferredWidth: verRow.implicitWidth + 26
            radius: 18
            color: verHover.hovered ? Qt.rgba(1, 1, 1, 0.07) : Qt.rgba(1, 1, 1, 0.04)
            border.width: 1
            border.color: hasUpdate ? Theme.alpha(Theme.accent, 0.6) : Theme.stroke
            HoverHandler { id: verHover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.versionClicked(versionChip.hasUpdate) }
            Row {
                id: verRow
                anchors.centerIn: parent
                spacing: 8
                Rectangle {
                    visible: versionChip.hasUpdate
                    width: 7; height: 7; radius: 3.5
                    color: Theme.accent
                    anchors.verticalCenter: parent.verticalCenter
                    SequentialAnimation on opacity {
                        running: versionChip.hasUpdate
                        loops: Animation.Infinite
                        NumberAnimation { to: 0.25; duration: 800 }
                        NumberAnimation { to: 1; duration: 800 }
                    }
                }
                Text {
                    text: "v" + backend.version
                    color: versionChip.hasUpdate ? Theme.text : Theme.textDim
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }

        GlassButton {
            iconName: "settings"
            onClicked: root.settingsRequested()
        }
    }
}
