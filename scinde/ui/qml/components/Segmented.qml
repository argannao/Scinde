import QtQuick
import QtQuick.Layouts

// Sélecteur à pilules : model = [{value, label}], value = valeur courante.
Item {
    id: root
    property var model: []
    property var value
    property color accent: Theme.accent
    property int columns: model.length
    signal activated(var value)

    implicitHeight: grid.implicitHeight
    implicitWidth: grid.implicitWidth

    GridLayout {
        id: grid
        anchors.fill: parent
        columns: root.columns
        columnSpacing: 8
        rowSpacing: 8
        Repeater {
            model: root.model
            GlassButton {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 10  // largeurs égales
                compact: true
                text: modelData.label
                checkable: false
                checked: root.value === modelData.value
                accent: root.accent
                onClicked: root.activated(modelData.value)
            }
        }
    }
}
