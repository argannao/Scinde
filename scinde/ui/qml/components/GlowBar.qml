import QtQuick
import QtQuick.Effects

// Barre de progression / VU-mètre lumineuse.
Item {
    id: root
    property real value: 0
    property color color: Theme.accent
    property bool glow: true
    implicitHeight: 4

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Qt.rgba(1, 1, 1, 0.06)
    }
    Rectangle {
        width: Math.max(0, Math.min(1, root.value)) * parent.width
        height: parent.height
        radius: height / 2
        Behavior on width { enabled: root.glow; SmoothedAnimation { velocity: 600 } }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.darker(root.color, 1.6) }
            GradientStop { position: 1; color: Qt.lighter(root.color, 1.15) }
        }
        layer.enabled: root.glow && width > 2
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: root.color
            shadowBlur: 0.5
            shadowOpacity: 0.8
            shadowHorizontalOffset: 0
            shadowVerticalOffset: 0
        }
    }
}
