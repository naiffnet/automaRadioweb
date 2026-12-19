/*
═══════════════════════════════════════════════════════════════════════════════
                         HEADER - Modernized Layout (Glassmorphism)
═══════════════════════════════════════════════════════════════════════════════
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Shapes
import ".."

Rectangle {
    id: header
    
    property string currentTrack: ""
    property string currentArtist: ""
    property string nextTrackName: "" 
    property bool isPlaying: false
    property bool isPaused: false
    property int position: 0
    property int duration: 0
    property int volume: 100
    property bool isDarkTheme: true
    property real leftLevel: 0.0
    property real rightLevel: 0.0
    
    // Timer para atualizar VU Meter (Real)
    Timer {
        interval: 30
        running: true
        repeat: true
        onTriggered: {
            try {
                if (typeof Backend !== "undefined" && Backend !== null) {
                    var levels = Backend.getLiveLevels()
                    if (levels && typeof levels.length !== "undefined" && levels.length >= 2) {
                        var targetL = levels[0]
                        var targetR = levels[1]
                        
                        // Física profissional: Instant Attack, Smooth Decay
                        if (targetL > header.leftLevel) {
                            header.leftLevel = targetL
                        } else {
                            header.leftLevel = Math.max(0.0, header.leftLevel - 0.08)
                        }
                        
                        if (targetR > header.rightLevel) {
                            header.rightLevel = targetR
                        } else {
                            header.rightLevel = Math.max(0.0, header.rightLevel - 0.08)
                        }
                        return
                    }
                }
            } catch (e) {
                // Silencia erros de tipo durante inicialização/transição
            }
            // Decaimento suave como fallback
            header.leftLevel = Math.max(0.0, header.leftLevel - 0.1)
            header.rightLevel = Math.max(0.0, header.rightLevel - 0.1)
        }
    }
    
    signal playRequested()
    signal pauseRequested()
    signal stopRequested()
    signal nextRequested()
    signal previousRequested()
    signal requestSeek(int position)
    signal requestVolume(int value)
    
    color: "transparent"
    
    // Fundo Glassmorphism
    Rectangle {
        anchors.fill: parent
        color: Theme.deskPanel
        radius: 4
        border.color: Theme.deskBorder
        border.width: 1
        
        // Glow interno sutil
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            color: "transparent"
            radius: 4
            border.color: Qt.rgba(1, 1, 1, 0.05)
            border.width: 1
        }
    }

    RowLayout {
        id: mainLayout
        anchors.fill: parent
        anchors.margins: 12
        spacing: 15
        
        // 1. LOGO (Oculta se estreito)
        Rectangle {
            Layout.preferredWidth: 100
            Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3
            visible: header.width > 1200
            
            Image {
                anchors.centerIn: parent
                source: (Backend && Backend.stationService && Backend.stationService.profile.identidade.logo_principal)
                        ? Theme.formatImagePath(Backend.stationService.profile.identidade.logo_principal)
                        : ""
                sourceSize.width: 60; sourceSize.height: 60
                fillMode: Image.PreserveAspectFit
                visible: !!source
            }

            // Ouvinte para mudanças no perfil da estação
            Connections {
                target: Backend && Backend.stationService ? Backend.stationService : null
                function onProfileChanged() {
                    // Força o QML a reavaliar as propriedades vinculadas ao perfil
                    // No QML, as vinculações já cuidam disso, mas as conexões garantem o trigger
                }
            }
        }
        
        // 2. AUDIO CONTROL (VU Profissional + Volume)
        Rectangle {
            Layout.preferredWidth: 100
            Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3
            visible: header.width > 950
            
            RowLayout {
                anchors.centerIn: parent
                height: parent.height * 0.8
                spacing: 8
                
                // CANAL ESQUERDO (L)
                ColumnLayout {
                    Layout.preferredWidth: 14
                    Layout.fillHeight: true
                    spacing: 4
                    
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 2
                        
                        Repeater {
                            model: 12
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: 1
                                
                                property int blockPos: 12 - index
                                property bool isActive: blockPos <= Math.round(header.leftLevel * 12)
                                
                                color: {
                                    if (index === 0) return "#ffffff"
                                    if (index >= 1 && index <= 2) return "#ff2a3a"
                                    if (index >= 3 && index <= 5) return "#ffdd33"
                                    return "#3cd070"
                                }
                                
                                opacity: {
                                    if (isActive) return 1.0
                                    var isDark = (Theme.currentTheme !== "arctic")
                                    return isDark ? 0.08 : 0.18
                                }
                            }
                        }
                    }
                    
                    Text {
                        text: "L"
                        color: Theme.deskTextDim
                        font.pixelSize: 12
                        font.bold: true
                        font.family: "Courier New"
                        Layout.alignment: Qt.AlignHCenter
                    }
                }
                
                // CANAL DIREITO (R)
                ColumnLayout {
                    Layout.preferredWidth: 14
                    Layout.fillHeight: true
                    spacing: 4
                    
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 2
                        
                        Repeater {
                            model: 12
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                radius: 1
                                
                                property int blockPos: 12 - index
                                property bool isActive: blockPos <= Math.round(header.rightLevel * 12)
                                
                                color: {
                                    if (index === 0) return "#ffffff"
                                    if (index >= 1 && index <= 2) return "#ff2a3a"
                                    if (index >= 3 && index <= 5) return "#ffdd33"
                                    return "#3cd070"
                                }
                                
                                opacity: {
                                    if (isActive) return 1.0
                                    var isDark = (Theme.currentTheme !== "arctic")
                                    return isDark ? 0.08 : 0.18
                                }
                            }
                        }
                    }
                    
                    Text {
                        text: "R"
                        color: Theme.deskTextDim
                        font.pixelSize: 12
                        font.bold: true
                        font.family: "Courier New"
                        Layout.alignment: Qt.AlignHCenter
                    }
                }
                
                // Espaçador sutil antes do slider de volume
                Item { Layout.preferredWidth: 4 }
                
                // Slider de Volume Customizado
                Slider {
                    id: volSlider
    orientation: Qt.Vertical; Layout.fillHeight: true; Layout.preferredWidth: 22
                    from: 0; to: 100; value: volume
                    onMoved: if(pressed) header.requestVolume(value)
                    
                    background: Rectangle { 
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 5; height: parent.height; color: "#080808"; radius: 3
                        
                        // Trilha Ativa (Highlight)
                        Rectangle {
                            anchors.bottom: parent.bottom; width: parent.width
                            height: (1.0 - volSlider.visualPosition) * parent.height
                            color: Theme.nextUp; radius: 3
                        }
                    }
                    
                    handle: Item {
                        width: 18; height: 18
                        x: (volSlider.width - width) / 2
                        y: volSlider.visualPosition * (volSlider.height - height)
                        
                        // Glow do Handle
                        Rectangle {
                            anchors.centerIn: parent; width: 22; height: 22; radius: 11
                            color: Theme.nextUp; opacity: volSlider.hovered ? 0.3 : 0.1
                        }
                        
                        // Corpo do Handle
                        Rectangle {
                            anchors.centerIn: parent; width: 14; height: 14; radius: 7
                            color: "white"
                            border.color: Theme.nextUp; border.width: 2
                            
                            Rectangle {
                                anchors.centerIn: parent; width: 4; height: 4; radius: 2; color: Theme.nextUp
                            }
                        }
                    }
                }
            }
        }
        
        // (Modo locutor, relógio e previsão foram para a OperatorToolbar.)

        // 3.1 BOTÃO DE SINCRONIZAÇÃO (RaaS SYNC)
        Rectangle {
            Layout.preferredWidth: 60
            Layout.fillHeight: true
            color: (Backend && Backend.currentMode === "remote") ? Qt.rgba(0.2, 1, 0.2, 0.1) : Theme.deskBase
            radius: 3
            border.color: (Backend && Backend.currentMode === "remote") ? "#44FF44" : "transparent"
            border.width: 1
            
            ColumnLayout {
                anchors.centerIn: parent
                spacing: 2
                
                Text {
                    text: (Backend && Backend.currentMode === "remote") ? "🌐" : "🏠"
                    font.pixelSize: 24
                    Layout.alignment: Qt.AlignHCenter
                    opacity: (Backend && Backend.currentMode === "remote") ? 1.0 : 0.4
                }
                
                Text {
                    text: (Backend && Backend.currentMode === "remote") ? "SYNC" : "LOCAL"
                    color: (Backend && Backend.currentMode === "remote") ? "#44FF44" : Theme.deskTextDim
                    font.pixelSize: 11
                    font.bold: true
                    Layout.alignment: Qt.AlignHCenter
                }
            }
            
            MouseArea {
                id: syncMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (Backend.currentMode === "local") {
                        Backend.switchToRemote("http://localhost:5000")
                    } else {
                        Backend.switchToLocal()
                    }
                }
                
                ToolTip {
                    visible: syncMouse.containsMouse
                    text: Backend && Backend.currentMode === "remote" ? "Conectado ao Servidor (Modo Remoto)" : "Modo Local (Clique para Sincronizar com o Servidor)"
                    delay: 500
                }
            }
        }

        // 3.2 BOTÃO DE LINK (MASTER TRANSMITTER)
        Rectangle {
            Layout.preferredWidth: 60
            Layout.fillHeight: true
            color: (Backend && Backend.syncService && Backend.syncService.is_active) ? Qt.rgba(1, 0.5, 0, 0.2) : Theme.deskBase
            radius: 3
            border.color: (Backend && Backend.syncService && Backend.syncService.is_active) ? "#FF8800" : "transparent"
            border.width: 1
            visible: Backend && Backend.currentMode === "local"
            
            ColumnLayout {
                anchors.centerIn: parent
                spacing: 2
                
                Text {
                    text: "🔗"
                    font.pixelSize: 24
                    Layout.alignment: Qt.AlignHCenter
                    opacity: (Backend && Backend.syncService && Backend.syncService.is_active) ? 1.0 : 0.4
                }
                
                Text {
                    text: "LINK"
                    color: (Backend && Backend.syncService && Backend.syncService.is_active) ? "#FF8800" : Theme.deskTextDim
                    font.pixelSize: 11
                    font.bold: true
                    Layout.alignment: Qt.AlignHCenter
                }
            }
            
            MouseArea {
                id: linkMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (Backend.syncService.is_active) {
                        Backend.syncService.stop_master()
                    } else {
                        // Por enquanto usando localhost, mas poderia vir de um input ou settings
                        Backend.syncService.start_master("http://localhost:5000")
                    }
                }
                
                ToolTip {
                    visible: linkMouse.containsMouse
                    text: Backend && Backend.syncService && Backend.syncService.is_active ? "Enviando dados para o servidor..." : "Vincular Estúdio ao Servidor VPS"
                    delay: 500
                }
            }
        }

        // 4. MUSIC INFO (Central)
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true; color: "transparent"; clip: true
            
            ColumnLayout {
                anchors.fill: parent; spacing: 2
                
                // Info superior: Badge + Artista + Timers GRANDES
                RowLayout {
                    Layout.fillWidth: true
                    
                    Rectangle {
                        width: 45; height: 16; radius: 4; color: isPlaying ? Theme.statusPlaying : Theme.deskBase
                        border.color: isPlaying ? "transparent" : Theme.deskBorder
                        Text { 
                            anchors.centerIn: parent
                            text: isPlaying ? "NO AR" : "OFF"
                            color: "white"; font.bold: true; font.pixelSize: 11 
                        }
                    }

                    Text {
                        text: currentArtist || "Estação MediaPlayout"
                        color: Theme.deskText; font.pixelSize: 11
                        elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    
                    Text { 
                        text: {
                            // VLC reports -1 when no media is loaded: show 00:00, never "0-1:0-1"
                            var p = Math.max(0, position || 0), d = Math.max(0, duration || 0)
                            var m = Math.floor(p / 60000), s = Math.floor((p % 60000) / 1000)
                            var t_m = Math.floor(d / 60000), t_s = Math.floor((d % 60000) / 1000)
                            return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s + " / " + 
                                   (t_m < 10 ? "0" : "") + t_m + ":" + (t_s < 10 ? "0" : "") + t_s
                        }
                        color: Theme.deskText; font.pixelSize: 16; font.bold: true; font.family: "Consolas" // Aumentado e Bold
                    }
                }
                
                // Área Principal: Controles + Título
                RowLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; spacing: 15
                    
                    // Transporte (Play/Pause/Next) - Compacto para caber
                    RowLayout {
                        spacing: 8
                        Rectangle {
                            id: playBtn
                            width: 44; height: 44; radius: 22; color: Theme.deskBase
                            border.color: Theme.nextUp; border.width: 2
                            // ... (resto do comportamento mantido)
                            scale: playMouse.containsMouse ? 1.05 : 1.0
                            Behavior on scale { NumberAnimation { duration: 150 } }
                            Rectangle {
                                anchors.fill: parent; radius: 22
                                color: Theme.nextUp; opacity: isPlaying && !isPaused ? (playMouse.containsMouse ? 0.3 : 0.1) : 0
                                Behavior on opacity { NumberAnimation { duration: 300 } }
                            }
                            // Ícone Play/Pause customizado e preciso
                            Item {
                                anchors.centerIn: parent
                                width: 20; height: 20
                                
                                // Ícone PLAY
                                Text { 
                                    anchors.centerIn: parent; anchors.horizontalCenterOffset: 2
                                    text: "▶"; color: Theme.nextUp; font.pixelSize: 20
                                    visible: !isPlaying || isPaused
                                }
                                
                                // Ícone PAUSE (Gráfico para controle total do espaçamento)
                                Row {
                                    anchors.centerIn: parent
                                    spacing: 5 // ESPAÇAMENTO CURTO conforme pedido
                                    visible: isPlaying && !isPaused
                                    Rectangle { width: 4; height: 16; color: Theme.nextUp; radius: 1 }
                                    Rectangle { width: 4; height: 16; color: Theme.nextUp; radius: 1 }
                                }
                            }
                            
                            MouseArea { 
                                id: playMouse
    anchors.fill: parent; hoverEnabled: true
                                onClicked: !isPlaying || isPaused ? header.playRequested() : header.pauseRequested()
                            }
                        }
                        
                        Text { 
                            text: "⏭"; color: nextM.containsMouse ? Theme.deskText : Theme.deskTextDim; font.pixelSize: 26
                            MouseArea { id: nextM
    anchors.fill: parent; hoverEnabled: true; onClicked: header.nextRequested() }
                        }
                    }
                    
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        
                        Text {
                            text: currentTrack || "AGUARDANDO..."
                            color: Theme.deskText; font.pixelSize: 20; font.bold: true
                            elide: Text.ElideRight; Layout.fillWidth: true
                            verticalAlignment: Text.AlignVCenter
                        }

                        // Rating simplificado no Header (Estático) 🌟
                        RatingBar {
                            rating: (Backend && Backend.currentTrackPath) ? Backend.getRating(Backend.currentTrackPath) : 0
                            starSize: 14
                            interactive: false // No header é apenas visual
                            visible: rating > 0
                        }
                    }
                }
                
                // Timeline/Seeker PREMIUM (Corrigido Gap)
                Slider {
                    id: progressSlider
                    Layout.fillWidth: true; Layout.preferredHeight: 20
                    from: 0; to: Math.max(1, duration);
                    
                    Binding on value {
                        value: position
                        when: !progressSlider.pressed
                    }
                    
                    onMoved: header.requestSeek(value)
                    
                    background: Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width; height: 6; radius: 3; color: Qt.rgba(1, 1, 1, 0.05)
                        border.color: Qt.rgba(1, 1, 1, 0.1); border.width: 1
                        
                        // Barra de Progresso - AGORA SINCRONIZADA COM O HANDLE
                        Rectangle {
                            // Sincroniza o final da barra exatamente com o centro da bolinha
                            width: progressSlider.handle.x + progressSlider.handle.width / 2
                            height: parent.height; radius: 3
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0.0; color: Theme.nextUp }
                                GradientStop { position: 1.0; color: Qt.lighter(Theme.nextUp, 1.3) }
                            }
                            
                            Rectangle {
                                anchors.fill: parent; radius: 3
                                color: Theme.nextUp; opacity: 0.3
                                visible: isPlaying
                            }
                        }
                    }
                    
                    handle: Item {
                        id: sliderHandle
                        width: 20; height: 20
                        x: progressSlider.visualPosition * (progressSlider.width - width)
                        anchors.verticalCenter: parent.verticalCenter
                        
                        Rectangle {
                            anchors.centerIn: parent
                            width: progressSlider.pressed ? 14 : (progressSlider.hovered ? 12 : 6)
                            height: progressSlider.pressed ? 14 : (progressSlider.hovered ? 12 : 6)
                            radius: 7; color: "white"
                            border.color: Theme.nextUp; border.width: 2
                            Behavior on width { NumberAnimation { duration: 150 } }
                            Behavior on height { NumberAnimation { duration: 150 } }
                            
                            Rectangle {
                                anchors.centerIn: parent; width: 4; height: 4; radius: 2; color: Theme.nextUp
                                visible: progressSlider.hovered || progressSlider.pressed
                            }
                        }
                        
                        Rectangle {
                            anchors.centerIn: parent; width: parent.width; height: parent.height; radius: 10
                            color: Theme.nextUp; opacity: progressSlider.pressed ? 0.4 : (progressSlider.hovered ? 0.2 : 0)
                            visible: opacity > 0
                        }
                    }
                }
            }
        }
        
        // 4. PRÓXIMA (Oculta se estreito)
        Rectangle {
            Layout.preferredWidth: 220
            Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3
            visible: header.width > 1250
            clip: true
            
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 12; spacing: 4
                Text { text: "PRÓXIMA"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                Text {
                    text: nextTrackName || "Fim da lista"
                    color: Theme.deskText; font.pixelSize: 12; font.bold: true
                    elide: Text.ElideRight; Layout.fillWidth: true; Layout.fillHeight: true
                    verticalAlignment: Text.AlignVCenter; wrapMode: Text.Wrap
                }
            }
        }
        
    }
}
