import QtQuick
import QtQuick.Effects

// Icône SVG blanche, recolorée à la volée.
Item {
    id: root
    property string name: ""
    property color color: Theme.text
    property int size: 18
    implicitWidth: size
    implicitHeight: size

    Image {
        id: img
        anchors.fill: parent
        source: root.name ? Qt.resolvedUrl("../icons/" + root.name + ".svg") : ""
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        smooth: true
        visible: false
    }
    MultiEffect {
        anchors.fill: img
        source: img
        colorization: 1.0
        colorizationColor: root.color
        brightness: 0.0
    }
}
