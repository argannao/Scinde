import QtQuick
import QtQuick.Layouts
import "components"

// Notifications empilées en haut à droite.
Column {
    id: root
    property Item backdrop: null
    spacing: 10
    width: 360

    ListModel { id: toasts }

    function push(message, kind, path) {
        toasts.append({ message: message, kind: kind, path: path, uid: Date.now() + Math.random() })
        if (toasts.count > 4) toasts.remove(0)
    }

    Connections {
        target: backend
        function onToast(message, kind, path) { root.push(message, kind, path) }
    }

    Repeater {
        model: toasts
        GlassPanel {
            id: toast
            required property int index
            required property string message
            required property string kind
            required property string path
            readonly property color tone: kind === "error" ? Theme.danger : kind === "success" ? Theme.accent : Theme.info
            width: root.width
            height: row.implicitHeight + 28
            padding: 14
            radius: 16
            backdrop: root.backdrop
            tint: Qt.rgba(0.06, 0.07, 0.085, 0.78)
            opacity: 0
            Component.onCompleted: opacity = 1
            Behavior on opacity { NumberAnimation { duration: 180 } }

            Timer {
                interval: toast.kind === "error" ? 7000 : 4500
                running: !hover.hovered
                onTriggered: toasts.remove(toast.index)
            }
            HoverHandler { id: hover }

            Rectangle {
                width: 3
                radius: 1.5
                color: toast.tone
                anchors { left: parent.left; top: parent.top; bottom: parent.bottom; leftMargin: -6; topMargin: 2; bottomMargin: 2 }
            }
            RowLayout {
                id: row
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10
                Icon {
                    name: toast.kind === "error" ? "close" : "check"
                    size: 15
                    color: toast.tone
                }
                Text {
                    Layout.fillWidth: true
                    text: toast.message
                    color: Theme.text
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                }
                GlassButton {
                    visible: toast.path !== ""
                    compact: true
                    implicitHeight: 30
                    iconName: "folder"
                    iconSize: 14
                    text: "Ouvrir"
                    onClicked: backend.openFolder(toast.path)
                }
            }
        }
    }
}
