import QtQuick
import QtQuick.Effects
import QtQuick.Templates as T

T.Switch {
    id: control
    property color accent: Theme.accent
    hoverEnabled: true
    implicitWidth: indicator.width + (text ? spacing + label.implicitWidth : 0)
    implicitHeight: 30
    spacing: 12

    indicator: Item {
        width: 54
        height: 30
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter

        Rectangle {
            id: glow
            anchors.centerIn: track
            width: track.width - 8
            height: track.height - 8
            radius: height / 2
            color: control.accent
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            source: glow
            anchors.fill: glow
            blurEnabled: true
            blur: 1
            blurMax: 24
            autoPaddingEnabled: true
            opacity: control.checked ? 0.7 : 0
            Behavior on opacity { NumberAnimation { duration: 180 } }
        }
        Rectangle {
            id: track
            anchors.fill: parent
            radius: height / 2
            border.width: 1
            border.color: control.checked ? Theme.alpha(Qt.lighter(control.accent, 1.3), 0.8) : Theme.strokeStrong
            gradient: Gradient {
                GradientStop { position: 0; color: control.checked ? Qt.darker(control.accent, 1.6) : "#0b0d10" }
                GradientStop { position: 1; color: control.checked ? Qt.darker(control.accent, 1.1) : "#171a1f" }
            }
        }
        Rectangle {
            id: knob
            width: 24
            height: 24
            radius: 12
            y: 3
            x: control.checked ? parent.width - width - 3 : 3
            Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            gradient: Gradient {
                GradientStop { position: 0; color: "#ffffff" }
                GradientStop { position: 1; color: "#cfd6de" }
            }
            border.width: 1
            border.color: Qt.rgba(0, 0, 0, 0.25)
        }
    }

    contentItem: Text {
        id: label
        text: control.text
        color: Theme.text
        font.pixelSize: 13
        verticalAlignment: Text.AlignVCenter
        rightPadding: control.indicator.width + control.spacing
        elide: Text.ElideRight
    }
}
