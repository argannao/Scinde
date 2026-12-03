import QtQuick
import QtQuick.Effects
import QtQuick.Templates as T

// Bouton « verre liquide » : corps sombre translucide, arête brillante,
// reflet en haut et halo coloré qui diffuse sous le bouton.
T.AbstractButton {
    id: control
    property color accent: Theme.accent
    property bool primary: false
    property string iconName: ""
    property int iconSize: 18
    property real radius: height / 2
    property bool compact: false
    readonly property bool on: primary || checked
    readonly property bool lit: on || hovered

    implicitHeight: compact ? 34 : 44
    implicitWidth: text === "" ? implicitHeight : Math.max(implicitHeight, content.implicitWidth + (compact ? 26 : 38))
    hoverEnabled: true
    focusPolicy: Qt.TabFocus
    opacity: enabled ? 1 : 0.4

    scale: down ? 0.965 : 1
    Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }

    background: Item {
        // Halo coloré sous le bouton.
        Rectangle {
            id: glowShape
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height * 0.42
            width: parent.width * 0.86
            height: parent.height * 0.62
            radius: height / 2
            color: control.accent
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            source: glowShape
            anchors.fill: glowShape
            blurEnabled: true
            blur: 1.0
            blurMax: 40
            autoPaddingEnabled: true
            opacity: !control.enabled ? 0 : control.down ? 0.9 : control.on ? 0.8 : control.hovered ? 0.35 : 0
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
        // Arête : claire en haut, teintée en bas.
        Rectangle {
            id: rim
            anchors.fill: parent
            radius: control.radius
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.55) }
                GradientStop { position: 0.38; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 0.72; color: Qt.rgba(1, 1, 1, 0.05) }
                GradientStop { position: 1.0; color: control.on ? Theme.alpha(Qt.lighter(control.accent, 1.3), 0.95) : Qt.rgba(1, 1, 1, control.hovered ? 0.22 : 0.12) }
            }
        }
        // Corps.
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1.4
            radius: Math.max(control.radius - 1.4, 0)
            gradient: Gradient {
                GradientStop { position: 0.0; color: control.primary || control.checked ? Qt.darker(control.accent, 2.6) : "#20242b" }
                GradientStop { position: 0.55; color: "#0b0d10" }
                GradientStop { position: 1.0; color: control.on ? Qt.darker(control.accent, 1.9) : "#121418" }
            }
        }
        // Lueur interne en bas.
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 3 }
            height: parent.height * 0.5
            radius: Math.max(control.radius - 3, 0)
            gradient: Gradient {
                GradientStop { position: 0.0; color: Theme.alpha(control.accent, 0.0) }
                GradientStop { position: 1.0; color: control.on ? Theme.alpha(control.accent, 0.45) : Qt.rgba(1, 1, 1, control.hovered ? 0.05 : 0.0) }
            }
        }
        // Reflet spéculaire.
        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 3 }
            height: parent.height * 0.42
            radius: Math.max(control.radius - 3, 0)
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, control.hovered ? 0.26 : 0.18) }
                GradientStop { position: 1.0; color: Qt.rgba(1, 1, 1, 0.0) }
            }
        }
    }

    contentItem: Item {
        implicitWidth: content.implicitWidth
        implicitHeight: content.implicitHeight
        Row {
            id: content
            anchors.centerIn: parent
            spacing: 9
            Icon {
                visible: control.iconName !== ""
                name: control.iconName
                size: control.iconSize
                color: Theme.text
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                visible: control.text !== ""
                text: control.text
                color: control.on || control.hovered ? Theme.text : Theme.textDim
                font.pixelSize: control.compact ? 13 : 14
                font.weight: Font.DemiBold
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
