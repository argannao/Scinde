import QtQuick
import QtQuick.Effects

// Panneau en verre dépoli : floute la scène 3D située derrière lui.
Item {
    id: root
    property Item backdrop: null
    property real radius: Theme.radius
    property color tint: Theme.panel
    property real padding: 18
    property real blurAmount: 1.0
    default property alias content: inner.data

    // Zone de la scène à flouter, recalculée quand le panneau bouge.
    readonly property rect area: {
        root.x; root.y; root.width; root.height
        if (!root.backdrop) return Qt.rect(0, 0, 0, 0)
        const p = root.mapToItem(root.backdrop, 0, 0)
        return Qt.rect(p.x, p.y, root.width, root.height)
    }

    ShaderEffectSource {
        id: snapshot
        anchors.fill: parent
        sourceItem: root.backdrop
        sourceRect: root.area
        live: true
        hideSource: false
        visible: false
    }
    Rectangle {
        id: mask
        anchors.fill: parent
        radius: root.radius
        visible: false
        layer.enabled: true
    }
    MultiEffect {
        anchors.fill: parent
        source: snapshot
        visible: root.backdrop !== null
        blurEnabled: true
        blur: root.blurAmount
        blurMax: 64
        saturation: 0.25
        brightness: -0.04
        maskEnabled: true
        maskSource: mask
    }

    // Teinte + liseré.
    Rectangle {
        anchors.fill: parent
        radius: root.radius
        color: root.tint
        border.width: 1
        border.color: Theme.stroke
    }
    // Reflet doux sur la moitié haute.
    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
        height: Math.min(parent.height * 0.45, 220)
        radius: root.radius - 1
        gradient: Gradient {
            GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.055) }
            GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0.0) }
        }
    }
    // Arête lumineuse en haut.
    Rectangle {
        x: root.radius
        width: parent.width - root.radius * 2
        height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.0) }
            GradientStop { position: 0.5; color: Qt.rgba(1, 1, 1, 0.28) }
            GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0.0) }
        }
    }

    Item {
        id: inner
        anchors.fill: parent
        anchors.margins: root.padding
    }
}
