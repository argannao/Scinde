import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "components"

// Premier lancement : installation du moteur IA (PyTorch), GPU ou processeur.
C.Popup {
    id: root
    property Item backdrop: null
    property string choice: backend.hasNvidia ? "gpu" : "cpu"
    readonly property bool installing: backend.runtimeState === "installing"

    parent: C.Overlay.overlay
    anchors.centerIn: parent
    width: 560
    modal: true
    padding: 28
    closePolicy: installing ? C.Popup.NoAutoClose : C.Popup.CloseOnEscape
    C.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 180 }
        NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 220; easing.type: Easing.OutCubic }
    }

    Connections {
        target: backend
        function onRuntimeChanged() { if (backend.runtimeState === "ready") root.close() }
    }

    background: GlassPanel {
        backdrop: root.backdrop
        tint: Qt.rgba(0.06, 0.07, 0.085, 0.86)
    }

    component Choice: Rectangle {
        id: card
        property string value
        property string title
        property string size
        property string detail
        property bool recommended: false
        readonly property bool selected: root.choice === value
        Layout.fillWidth: true
        implicitHeight: cardCol.implicitHeight + 28
        radius: 16
        color: selected ? Theme.alpha(Theme.accent, 0.10) : hover.hovered ? Theme.cardHover : Theme.card
        border.width: 1
        border.color: selected ? Theme.alpha(Theme.accent, 0.7) : Theme.stroke
        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: if (!root.installing) root.choice = card.value }
        ColumnLayout {
            id: cardCol
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            spacing: 4
            RowLayout {
                Layout.fillWidth: true
                Rectangle {
                    width: 16; height: 16; radius: 8
                    color: "transparent"
                    border.width: 1.5
                    border.color: card.selected ? Theme.accent : Theme.strokeStrong
                    Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 4; color: Theme.accent; visible: card.selected }
                }
                Text { text: card.title; color: Theme.text; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.leftMargin: 6 }
                Rectangle {
                    visible: card.recommended
                    Layout.leftMargin: 6
                    implicitWidth: recText.implicitWidth + 14; implicitHeight: 20; radius: 10
                    color: Theme.alpha(Theme.accent, 0.18)
                    Text { id: recText; anchors.centerIn: parent; text: "Recommandé"; color: Theme.accent; font.pixelSize: 10; font.weight: Font.DemiBold }
                }
                Item { Layout.fillWidth: true }
                Text { text: card.size; color: Theme.textDim; font.pixelSize: 12 }
            }
            Text {
                Layout.fillWidth: true
                Layout.leftMargin: 28
                text: card.detail
                color: Theme.textDim
                font.pixelSize: 12
                wrapMode: Text.WordWrap
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: 14

        Row {
            spacing: 14
            Rectangle {
                width: 46; height: 46; radius: 23
                color: Theme.alpha(Theme.accent, 0.12)
                border.width: 1
                border.color: Theme.alpha(Theme.accent, 0.45)
                Icon { anchors.centerIn: parent; name: "cpu"; size: 22; color: Theme.accent }
            }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2
                SectionLabel { text: "Première utilisation" }
                Text { text: "Installer le moteur IA"; color: Theme.text; font.pixelSize: 19; font.weight: Font.DemiBold }
            }
        }
        Text {
            Layout.fillWidth: true
            text: "Scinde sépare les pistes avec Demucs, qui tourne sur PyTorch. PyTorch est trop lourd pour être inclus dans l'application : il se télécharge une seule fois depuis les serveurs officiels, et reste installé lors des mises à jour."
            color: Theme.textDim
            font.pixelSize: 12
            wrapMode: Text.WordWrap
            lineHeight: 1.2
        }

        Choice {
            value: "gpu"
            title: "Carte graphique NVIDIA"
            size: "≈ 3 Go"
            recommended: backend.hasNvidia
            detail: backend.gpuLabel ? backend.gpuLabel + "\nLa version de PyTorch est choisie pour cette carte et ce pilote. Séparation en quelques secondes."
                  : backend.hasNvidia ? "Carte NVIDIA détectée. Séparation en quelques secondes."
                  : "Aucune carte NVIDIA détectée sur ce PC."
        }
        Choice {
            value: "cpu"
            title: "Processeur seulement"
            size: "≈ 250 Mo"
            recommended: !backend.hasNvidia
            detail: "Fonctionne partout, mais une séparation prend plusieurs minutes."
        }

        // Progression.
        ColumnLayout {
            visible: root.installing || backend.runtimeState === "error" || backend.runtimeMessage !== ""
            Layout.fillWidth: true
            spacing: 6
            GlowBar {
                visible: root.installing
                Layout.fillWidth: true
                implicitHeight: 6
                value: backend.runtimeProgress
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: backend.runtimeMessage
                    color: backend.runtimeState === "error" ? Theme.danger : Theme.textDim
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                Text {
                    visible: root.installing
                    text: backend.runtimeDetail || Math.round(backend.runtimeProgress * 100) + " %"
                    color: Theme.textFaint
                    font.pixelSize: 11
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 6
            spacing: 10
            Text {
                Layout.fillWidth: true
                text: root.installing ? "Tu peux laisser la fenêtre ouverte, ça peut prendre quelques minutes."
                                      : "Modifiable plus tard dans les réglages."
                color: Theme.textFaint
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }
            GlassButton {
                text: root.installing ? "Annuler" : "Plus tard"
                onClicked: root.installing ? backend.cancelRuntime() : root.close()
            }
            GlassButton {
                visible: !root.installing
                primary: true
                iconName: "download"
                text: "Installer"
                onClicked: backend.installRuntime(root.choice)
            }
        }
    }
}
