import QtQuick

// Statistique de la barre du haut : icône, libellé sur deux lignes, grande valeur.
Row {
    id: root
    property string iconName: ""
    property string label: ""
    property string value: ""
    property color valueColor: Theme.text
    property string detail: ""
    property color detailColor: Theme.accent
    spacing: 12

    Icon {
        name: root.iconName
        size: 18
        color: Theme.textDim
        anchors.verticalCenter: parent.verticalCenter
        visible: root.iconName !== ""
    }
    Text {
        text: root.label
        color: Theme.textDim
        font.pixelSize: 11
        font.weight: Font.DemiBold
        font.letterSpacing: 1.2
        font.capitalization: Font.AllUppercase
        lineHeight: 1.15
        anchors.verticalCenter: parent.verticalCenter
    }
    Text {
        text: root.value
        color: root.valueColor
        font.pixelSize: 26
        font.weight: Font.Light
        anchors.verticalCenter: parent.verticalCenter
    }
    Text {
        visible: root.detail !== ""
        text: root.detail
        color: root.detailColor
        font.pixelSize: 11
        anchors.verticalCenter: parent.verticalCenter
    }
}
