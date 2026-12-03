import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import Scinde.Visual
import "components"

// Fond 3D : la fosse en terrasses, une couleur par source, qui tourne lentement.
View3D {
    id: root
    property var player: null
    property real offsetX: 0
    property real distance: 1.0  // < 1 : caméra plus proche

    camera: camera
    renderMode: View3D.Offscreen  // nécessaire pour que les panneaux de verre puissent la flouter

    environment: ExtendedSceneEnvironment {
        backgroundMode: SceneEnvironment.Color
        clearColor: Theme.bg
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        glowEnabled: true
        glowStrength: 1.0
        glowIntensity: 0.8
        glowBloom: 0.12
        glowBlendMode: ExtendedSceneEnvironment.GlowBlendMode.Additive
        glowLevel: ExtendedSceneEnvironment.GlowLevel.One | ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three | ExtendedSceneEnvironment.GlowLevel.Four
        vignetteEnabled: true
        vignetteStrength: 1.2
        vignetteRadius: 0.45
        vignetteColor: "#000000"
    }

    PerspectiveCamera {
        id: camera
        position: Qt.vector3d(root.offsetX, 820 * root.distance, 1180 * root.distance)
        eulerRotation.x: -35
        fieldOfView: 44
        clipNear: 10
        clipFar: 6000
    }

    Node {
        id: pit
        position: Qt.vector3d(0, 0, 40)
        NumberAnimation on eulerRotation.y {
            from: 0; to: 360
            duration: 160000
            loops: Animation.Infinite
        }
        Model {
            source: "#Cube"
            instancing: StemField { player: root.player }
            materials: PrincipledMaterial {
                baseColor: "#ffffff"
                lighting: PrincipledMaterial.NoLighting
            }
        }
    }
}
