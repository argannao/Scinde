import QtQuick
import QtQuick.Effects
import QtQuick.Templates as T

T.Slider {
    id: control
    property color accent: Theme.accent
    property bool showHandle: true
    property real trackHeight: 6
    hoverEnabled: true
    implicitWidth: 200
    implicitHeight: 22

    background: Item {
        x: control.leftPadding
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: control.availableWidth
        height: control.trackHeight

        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: "#0a0c0f"
            border.width: 1
            border.color: Theme.stroke
        }
        Rectangle {
            id: fill
            width: Math.max(height, control.visualPosition * parent.width)
            height: parent.height
            radius: height / 2
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.darker(control.accent, 1.5) }
                GradientStop { position: 1; color: control.accent }
            }
            layer.enabled: true
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: control.accent
                shadowBlur: 0.6
                shadowOpacity: 0.7
                shadowHorizontalOffset: 0
                shadowVerticalOffset: 0
            }
        }
    }

    handle: Rectangle {
        visible: control.showHandle
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: control.pressed || control.hovered ? 18 : 15
        height: width
        radius: width / 2
        Behavior on width { NumberAnimation { duration: 100 } }
        gradient: Gradient {
            GradientStop { position: 0; color: "#ffffff" }
            GradientStop { position: 1; color: "#c9d1da" }
        }
        border.width: 1
        border.color: Qt.rgba(0, 0, 0, 0.3)
    }
}
