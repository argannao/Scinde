import QtQuick
import QtQuick.Templates as T

// Champ texte en pilule de verre (comme « Text field » de la référence).
T.TextField {
    id: control
    property string iconName: ""
    property real actionWidth: 0
    implicitHeight: 44
    implicitWidth: 260
    leftPadding: iconName ? 42 : 18
    rightPadding: 18 + actionWidth
    color: Theme.text
    placeholderTextColor: Theme.textFaint
    selectionColor: Theme.alpha(Theme.accent, 0.4)
    selectedTextColor: Theme.text
    font.pixelSize: 13
    verticalAlignment: TextInput.AlignVCenter
    hoverEnabled: true

    background: Rectangle {
        radius: height / 2
        border.width: 1
        border.color: control.activeFocus ? Theme.alpha(Theme.accent, 0.7) : control.hovered ? Theme.strokeStrong : Theme.stroke
        gradient: Gradient {
            GradientStop { position: 0; color: "#0a0c0f" }
            GradientStop { position: 1; color: "#14171c" }
        }
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
            height: 1
            color: Qt.rgba(1, 1, 1, 0.07)
        }
        Text {
            visible: control.text.length === 0 && !control.preeditText
            text: control.placeholderText
            color: control.placeholderTextColor
            font: control.font
            x: control.leftPadding
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - control.leftPadding - control.rightPadding
            elide: Text.ElideRight
        }
        Icon {
            visible: control.iconName !== ""
            name: control.iconName
            size: 16
            color: Theme.textDim
            anchors.left: parent.left
            anchors.leftMargin: 16
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
