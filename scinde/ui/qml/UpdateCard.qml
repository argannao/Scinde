import QtQuick
import QtQuick.Layouts
import "components"

// Carte de mise à jour (comme dans Orbit) : téléchargement en fond, puis redémarrage.
GlassPanel {
    id: root
    readonly property var upd: backend.updateInfo
    readonly property bool ready: upd.state === "ready"
    readonly property bool manual: upd.state === "manual"
    readonly property bool shown: ["available", "progress", "ready", "manual"].indexOf(upd.state) >= 0
    property bool hiddenByUser: false
    property string lastKey: ""

    function mb(b) { return ((b || 0) / 1048576).toFixed(1).replace(".", ",") + " Mo" }
    function reopen() { hiddenByUser = false }

    // Une nouvelle étape (prête, ou nouvelle version) réaffiche la carte.
    onUpdChanged: {
        const key = upd.state + "/" + upd.version
        if (key !== lastKey && (upd.state === "ready" || upd.state === "manual")) hiddenByUser = false
        lastKey = key
    }

    visible: shown && !hiddenByUser
    width: 360
    height: col.implicitHeight + padding * 2 + 4
    tint: Qt.rgba(0.06, 0.07, 0.085, 0.86)
    padding: 18

    // Bande de couleur en haut, comme la référence d'Orbit.
    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        anchors.leftMargin: root.radius - root.padding
        anchors.rightMargin: root.radius - root.padding
        anchors.topMargin: -root.padding + 1
        height: 3
        radius: 1.5
        color: root.ready ? Theme.accent : Theme.info
        opacity: 0.9
    }

    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top }
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            SectionLabel {
                Layout.fillWidth: true
                text: root.ready ? "Mise à jour prête" : root.manual ? "Nouvelle version disponible" : "Téléchargement de la mise à jour"
                color: root.ready ? Theme.accent : Theme.textDim
            }
            Item {
                implicitWidth: 22; implicitHeight: 22
                Icon { anchors.centerIn: parent; name: "close"; size: 14; color: closeHover.hovered ? Theme.text : Theme.textDim }
                HoverHandler { id: closeHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.hiddenByUser = true }
            }
        }
        Row {
            spacing: 12
            Text {
                text: "v" + (root.upd.version || "?")
                color: Theme.text
                font.pixelSize: 34
                font.weight: Font.Light
            }
            Text {
                text: "tu as la v" + backend.version
                color: Theme.textFaint
                font.pixelSize: 11
                anchors.baseline: parent.children[0].baseline
            }
        }
        Text {
            visible: !!root.upd.notes
            Layout.fillWidth: true
            text: root.upd.notes || ""
            color: Theme.textDim
            font.pixelSize: 12
            wrapMode: Text.WordWrap
            maximumLineCount: 4
            elide: Text.ElideRight
            leftPadding: 10
            Rectangle { width: 2; height: parent.height; color: Theme.strokeStrong }
        }

        // Version portable : pas d'installation automatique.
        Text {
            visible: root.manual
            Layout.fillWidth: true
            text: "Cette version de Scinde ne se met pas à jour toute seule : récupère la nouvelle sur GitHub."
            color: Theme.text
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }

        // Progression.
        ColumnLayout {
            visible: !root.manual
            Layout.fillWidth: true
            spacing: 6
            GlowBar {
                Layout.fillWidth: true
                implicitHeight: 6
                value: root.ready ? 1 : (root.upd.percent || 0) / 100
                color: root.ready ? Theme.accent : Theme.info
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: root.ready ? "Téléchargée" : Math.round(root.upd.percent || 0) + " %"
                    color: Theme.textDim
                    font.pixelSize: 11
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: root.ready ? "Installation au redémarrage"
                        : root.upd.total ? root.mb(root.upd.transferred) + " / " + root.mb(root.upd.total)
                                           + (root.upd.bps ? " · " + root.mb(root.upd.bps) + "/s" : "")
                        : "Préparation…"
                    color: Theme.textFaint
                    font.pixelSize: 11
                }
            }
            Text {
                visible: !root.ready
                text: "Tu peux continuer à utiliser Scinde pendant le téléchargement."
                color: Theme.textFaint
                font.pixelSize: 11
            }
        }

        RowLayout {
            visible: root.ready || root.manual
            Layout.fillWidth: true
            Layout.topMargin: 4
            spacing: 8
            Item { Layout.fillWidth: true }
            GlassButton {
                compact: true
                text: "Plus tard"
                onClicked: {
                    root.hiddenByUser = true
                    backend.toast(root.ready ? "Elle s'installera à la prochaine fermeture de Scinde."
                                             : "Clique sur la version en haut pour la retrouver.", "info", "")
                }
            }
            GlassButton {
                compact: true
                primary: true
                iconName: root.manual ? "download" : "reset"
                iconSize: 14
                text: root.manual ? "Télécharger" : "Redémarrer maintenant"
                onClicked: {
                    if (root.manual) backend.openUrl(root.upd.url)
                    else { enabled = false; text = "Redémarrage…"; backend.installUpdate() }
                }
            }
        }
    }
}
