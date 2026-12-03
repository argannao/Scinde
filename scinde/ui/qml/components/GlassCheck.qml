import QtQuick
import QtQuick.Templates as T

// Case à cocher en pilule (comme « Select » de la référence), teintée par piste.
T.AbstractButton {
    id: control
    property color accent: Theme.accent
    checkable: true
    hoverEnabled: true
    implicitHeight: 44
    implicitWidth: 200

    background: Rectangle {
        radius: height / 2
        border.width: 1
        border.color: control.checked ? Theme.alpha(control.accent, 0.75) : control.hovered ? Theme.strokeStrong : Theme.stroke
        gradient: Gradient {
            GradientStop { position: 0; color: control.checked ? Theme.alpha(control.accent, 0.16) : Qt.rgba(1, 1, 1, 0.03) }
            GradientStop { position: 1; color: control.checked ? Theme.alpha(control.accent, 0.05) : Qt.rgba(1, 1, 1, 0.01) }
        }
        Behavior on border.color { ColorAnimation { duration: 120 } }
    }

    contentItem: Item {
        Rectangle {
            id: dot
            width: 10; height: 10; radius: 5
            color: control.accent
            opacity: control.checked ? 1 : 0.35
            anchors.left: parent.left
            anchors.leftMargin: 8
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: control.text
            color: control.checked ? Theme.text : Theme.textDim
            font.pixelSize: 14
            font.weight: Font.DemiBold
            anchors.left: dot.right
            anchors.leftMargin: 12
            anchors.verticalCenter: parent.verticalCenter
        }
        Rectangle {
            width: 28; height: 28; radius: 9
            anchors.right: parent.right
            anchors.rightMargin: 4
            anchors.verticalCenter: parent.verticalCenter
            color: control.checked ? Theme.alpha(control.accent, 0.22) : Qt.rgba(1, 1, 1, 0.05)
            border.width: 1
            border.color: control.checked ? Theme.alpha(control.accent, 0.6) : Theme.stroke
            Icon {
                anchors.centerIn: parent
                name: "check"
                size: 16
                color: Theme.text
                visible: control.checked
            }
        }
    }
}
