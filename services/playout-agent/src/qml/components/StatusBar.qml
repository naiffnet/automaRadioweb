/*
═══════════════════════════════════════════════════════════════════════════════
                STATUS BAR - Rodapé Broadcast (layout Pro 2, UI-6)
═══════════════════════════════════════════════════════════════════════════════
Exibe indicadores reais (transmissão web, gravação do ar, servidor LINK, IA)
e aviso clicável quando a pasta de emergência não está configurada.
(O modo AUTO / ASSIST / MANUAL fica na OperatorToolbar.)
*/

import QtQuick
import QtQuick.Layouts
import ".."

Rectangle {
    id: statusBar
    objectName: "statusBar"

    property bool isPlaying: false
    property string appVersion: "v2.0"
    property var sysStatus: ({})

    signal configureEmergencyRequested()

    function refreshStatus() {
        if (!Backend) return
        try {
            sysStatus = Backend.getSystemStatus() || {}
        } catch (e) {}
    }

    Component.onCompleted: refreshStatus()

    Timer {
        interval: 5000
        running: true
        repeat: true
        onTriggered: statusBar.refreshStatus()
    }

    height: 26
    color: Theme.deskBase

    Rectangle {
        width: parent.width
        height: 1
        color: Theme.deskBorder
        anchors.top: parent.top
    }

    component StatusDot: Row {
        property bool active: false
        property string label: ""
        property color onColor: Theme.ledOn
        spacing: 5
        Rectangle {
            width: 7; height: 7; radius: 4
            anchors.verticalCenter: parent.verticalCenter
            color: parent.active ? parent.onColor : Theme.ledOff
        }
        Text {
            text: parent.label
            color: parent.active ? Theme.deskText : Theme.deskTextDim
            font.pixelSize: 11
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 10
        anchors.rightMargin: 10
        spacing: 14

        StatusDot {
            active: !!statusBar.sysStatus.streamingActive
            label: active ? ("Transmissão web " + (statusBar.sysStatus.streamingBitrate || 128) + " kbps") : "Transmissão web parada"
        }
        StatusDot {
            active: !!statusBar.sysStatus.recordingActive
            label: active ? "Gravação do ar" : "Gravação inativa"
        }
        StatusDot {
            active: !!statusBar.sysStatus.linkActive
            label: active ? "Servidor (LINK) conectado" : "Modo local"
            onColor: "#5AA9FF"
        }
        StatusDot {
            active: !!statusBar.sysStatus.aiReady
            label: active ? "IA pronta" : "IA indisponível"
        }

        Item { Layout.fillWidth: true }

        // Aviso acionável: pasta de emergência não configurada
        Row {
            visible: statusBar.sysStatus.emergencyOk === false
            spacing: 6
            Text {
                text: statusBar.sysStatus.emergencyMessage || "Aviso: pasta de emergência não configurada"
                color: Theme.warn
                font.pixelSize: 11
                font.bold: true
            }
            Text {
                text: "· Configurar"
                color: "#7FB6FF"
                font.pixelSize: 11
                font.underline: true
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: statusBar.configureEmergencyRequested()
                }
            }
        }
    }
}
