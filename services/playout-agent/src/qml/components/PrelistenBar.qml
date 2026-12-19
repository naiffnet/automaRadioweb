/*
═══════════════════════════════════════════════════════════════════════════════
                      PRELISTEN BAR - Barra Integrada
═══════════════════════════════════════════════════════════════════════════════
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Rectangle {
    id: prelistenBar
    
    property string currentTrack: ""
    property int position: 0
    property int duration: 1
    property bool isPlaying: false
    property bool forceClosed: false
    property bool active: (isPlaying || position > 0) && !forceClosed
    
    height: active ? 65 : 0
    implicitHeight: height
    visible: height > 0
    clip: true
    
    color: Theme.deskBase
    radius: 10
    border.color: Theme.nextUp
    border.width: 2
    
    // Suporte para layouts
    Layout.fillWidth: true
    Layout.preferredHeight: height
    
    Behavior on height { NumberAnimation { duration: 250; easing.type: Easing.OutCubic } }

    // Conexão para abrir quando iniciado
    Connections {
        target: Backend
        function onPrelistenStarted(filename) {
            prelistenBar.forceClosed = false
            prelistenBar.isPlaying = true
            prelistenBar.currentTrack = filename.split("/").pop()
        }
        function onPrelistenEnded() {
            prelistenBar.isPlaying = false
            prelistenBar.position = 0
            // O popup se fecha sozinho porque 'active' depende de isPlaying e position
        }
    }

    // Timer de atualização
    Timer {
        interval: 250
        running: true
        repeat: true
        onTriggered: {
            if (Backend && !prelistenBar.forceClosed) {
                var playing = Backend.isPrelistenPlaying()
                prelistenBar.isPlaying = playing
                
                // Atualiza posição e duração se estiver ativo (tocando ou pausado)
                var pos = Backend.getPrelistenPosition()
                if (pos > 0 || playing) {
                    prelistenBar.position = pos
                    prelistenBar.duration = Math.max(1, Backend.getPrelistenDuration())
                    
                    // Só atualiza o nome se estiver tocando para evitar chamadas extras
                    if (playing) {
                        prelistenBar.currentTrack = Backend.getPrelistenFile().split("/").pop()
                    }
                } else if (!playing && pos === 0) {
                    // Realmente parou ou terminou
                    prelistenBar.isPlaying = false
                    prelistenBar.position = 0
                }
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 15

        // Botão Play/Pause
        Text {
            text: prelistenBar.isPlaying ? "⏸️" : "▶️"
            font.pixelSize: 18
            color: Theme.nextUp
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (prelistenBar.isPlaying) Backend.pausePrelisten()
                    else Backend.resumePrelisten()
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            
            Text {
                text: prelistenBar.currentTrack
                color: Theme.deskText
                font.pixelSize: 11
                font.bold: true
                elide: Text.ElideMiddle
                Layout.fillWidth: true
            }

            RowLayout {
                spacing: 8
                Text {
                    text: formatTime(prelistenBar.position)
                    color: Theme.deskTextDim
                    font.pixelSize: 11
                    font.family: "monospace"
                }

                Slider {
                    id: posSlider
                    Layout.fillWidth: true
                    height: 24
                    from: 0
                    to: prelistenBar.duration
                    value: prelistenBar.position
                    onMoved: if(Backend) Backend.seekPrelisten(value)
                    
                    background: Rectangle {
                        x: posSlider.leftPadding
                        y: posSlider.topPadding + posSlider.availableHeight / 2 - height / 2
                        implicitWidth: 200
                        implicitHeight: 4
                        width: posSlider.availableWidth
                        height: implicitHeight
                        radius: 2
                        color: Theme.deskPanelDark
                        
                        // Barra de Progresso Real (Ancorada ao handle)
                        Rectangle {
                            width: posSlider.handle.x + posSlider.handle.width / 2
                            height: parent.height
                            color: Theme.nextUp
                            radius: 2
                        }
                    }
                    
                    handle: Rectangle {
                        id: handleItem
                        x: posSlider.leftPadding + posSlider.visualPosition * (posSlider.availableWidth - width)
                        y: posSlider.topPadding + posSlider.availableHeight / 2 - height / 2
                        implicitWidth: 14
                        implicitHeight: 14
                        radius: 7
                        color: Theme.nextUp
                        border.color: Theme.deskText
                        border.width: 1
                    }
                }

                Text {
                    text: formatTime(prelistenBar.duration)
                    color: Theme.deskTextDim
                    font.pixelSize: 11
                    font.family: "monospace"
                }
            }
        }

        // FONE 1 / FONE 2: troca onde a pré-escuta toca, continuando do mesmo ponto
        Rectangle {
            readonly property int fone: (Backend && Backend.settings && Backend.settings.prelistenTarget === 2) ? 2 : 1
            width: 62; height: 24; radius: 3
            color: fone === 2 ? Theme.nextUp : Theme.deskButton; border.color: fone === 2 ? Theme.nextUp : Theme.deskBorder
            Text { anchors.centerIn: parent; text: "FONE " + parent.fone; color: parent.fone === 2 ? "#FFFFFF" : Theme.deskText; font.pixelSize: 11; font.bold: true }
            MouseArea {
                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (!Backend) return
                    var f = Backend.getPrelistenFile(), p = Backend.getPrelistenPosition()
                    Backend.updateSettings({ "prelistenTarget": parent.fone === 2 ? 1 : 2 })
                    if (f && prelistenBar.isPlaying) { Backend.playPrelisten(f); Backend.seekPrelisten(p) }
                }
            }
        }

        // Botão Fechar (✕)
        Rectangle {
            width: 28; height: 28; radius: 14
            color: closeM.containsMouse ? Theme.danger : "transparent"
            Text {
                anchors.centerIn: parent
                text: "✕"
                color: Theme.deskText
                font.pixelSize: 12
                font.bold: true
            }
            MouseArea {
                id: closeM
    anchors.fill: parent; hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    console.log("QML: Solicitando parada de pré-escuta...")
                    if(Backend) {
                        Backend.stopPrelisten()
                        console.log("QML: Backend.stopPrelisten() chamado")
                    } else {
                        console.log("QML: ERRO - Backend não encontrado!")
                    }
                    prelistenBar.forceClosed = true
                    prelistenBar.isPlaying = false
                    prelistenBar.position = 0
                }
            }
        }
    }

    function formatTime(ms) {
        var totalSeconds = Math.floor(ms / 1000)
        var minutes = Math.floor(totalSeconds / 60)
        var seconds = totalSeconds % 60
        return minutes.toString().padStart(2, '0') + ":" + seconds.toString().padStart(2, '0')
    }
}
