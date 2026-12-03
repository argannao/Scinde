pragma Singleton
import QtQuick

QtObject {
    readonly property color bg: "#05070a"
    readonly property color panel: Qt.rgba(0.075, 0.09, 0.105, 0.58)
    readonly property color panelSolid: "#0e1116"
    readonly property color card: Qt.rgba(1, 1, 1, 0.035)
    readonly property color cardHover: Qt.rgba(1, 1, 1, 0.06)
    readonly property color stroke: Qt.rgba(1, 1, 1, 0.09)
    readonly property color strokeStrong: Qt.rgba(1, 1, 1, 0.16)

    readonly property color text: "#e9eef3"
    readonly property color textDim: "#98a2ad"
    readonly property color textFaint: "#5e6873"

    readonly property color accent: "#4ade80"
    readonly property color danger: "#f87171"
    readonly property color warning: "#fbbf24"
    readonly property color info: "#38bdf8"

    readonly property int radius: 20
    readonly property int radiusSmall: 12
    readonly property int gap: 16

    function alpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
}
