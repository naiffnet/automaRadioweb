import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import ".."

// Using Popup instead of Window for better Windows compatibility
Popup {
    id: overlayPopup
    
    // ═══════════════════════════════════════════════════════════
    // CONFIGURAÇÃO
    // ═══════════════════════════════════════════════════════════
    width: 500
    height: 450
    modal: true
    closePolicy: Popup.NoAutoClose
    anchors.centerIn: parent
    padding: 0
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES
    // ═══════════════════════════════════════════════════════════
    property string category: "comercial"
    property var filesList: []
    property string ttsText: ""
    property int currentIndex: 0
    property bool isPlaying: false
    property real progress: 0
    property string currentTitle: ""
    property bool isClosing: false
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal finished()
    signal playbackStarted()
    signal playbackStopped()
    
    // ═══════════════════════════════════════════════════════════
    // FUNÇÕES
    // ═══════════════════════════════════════════════════════════
    function start(cat, files, tts) {
        isClosing = false
        category = cat
        filesList = files || []
        ttsText = tts || ""
        currentIndex = 0
        currentTitle = ""
        progress = 0
        isPlaying = false
        
        console.log("[OverlayPopup] Starting. Category:", category, "Files:", filesList.length, "TTS length:", ttsText.length)
        
        open()
        playbackStarted()
        
        // Iniciar reprodução
        if (category === "noticias") {
            if (filesList.length > 0) {
                playFile(0)
            } else {
                currentTitle = "Gerando locução..."
                Backend.generateOverlayTTS(ttsText)
            }
        } else if (filesList.length > 0) {
            playFile(currentIndex)
        }
    }
    
    function playFile(index) {
        if (index >= 0 && index < filesList.length) {
            currentIndex = index
            var path = filesList[index]
            currentTitle = path.split(/[/\\]/).pop()
            Backend.playOverlayFile(path)
            isPlaying = true
        }
    }
    
    function playNext() {
        if (currentIndex < filesList.length - 1) {
            playFile(currentIndex + 1)
        } else {
            stop()
        }
    }
    
    function stop() {
        if (isClosing) return
        isClosing = true
        Backend.stopOverlay()
        isPlaying = false
        close()
    }
    
    function togglePause() {
        if (isPlaying) {
            Backend.pauseOverlay()
            isPlaying = false
        } else {
            Backend.resumeOverlay()
            isPlaying = true
        }
    }
    
    // ═══════════════════════════════════════════════════════════
    // BACKGROUND
    // ═══════════════════════════════════════════════════════════
    background: Rectangle {
        color: "#1e1e1e"
        radius: 12
        border.color: "#444"
        border.width: 1
        
        // Sombra
        layer.enabled: true
        layer.effect: null
    }
    
    // ═══════════════════════════════════════════════════════════
    // CONTEÚDO
    // ═══════════════════════════════════════════════════════════
    contentItem: ColumnLayout {
        spacing: 0
        
        // Header
        Rectangle {
            Layout.fillWidth: true
            height: 50
            color: "#2a2a2a"
            radius: 12
            
            // Arredondar apenas topo
            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: parent.radius
                color: parent.color
            }
            
            RowLayout {
                anchors.fill: parent
                anchors.margins: 15
                
                Text {
                    text: {
                        switch(category) {
                            case "comercial": return "📢"
                            case "noticias": return "📰"
                            case "vinhetas": return "🎵"
                            default: return "🎧"
                        }
                    }
                    font.pixelSize: 24
                }
                
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Text {
                        text: currentTitle || "Aguardando..."
                        color: "#ffffff"
                        font.bold: true
                        font.pixelSize: 14
                        elide: Text.ElideMiddle
                        Layout.fillWidth: true
                    }
                    Text {
                        text: category === "noticias" ? "Radio IA" : (currentIndex + 1) + " de " + filesList.length
                        color: "#888888"
                        font.pixelSize: 12
                    }
                }
                
                // Botão fechar no header
                Rectangle {
                    width: 28
                    height: 28
                    radius: 14
                    color: closeHeaderBtn.containsMouse ? "#d44" : "#444"
                    
                    Text {
                        anchors.centerIn: parent
                        text: "✕"
                        color: "#fff"
                        font.pixelSize: 12
                    }
                    
                    MouseArea {
                        id: closeHeaderBtn
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: stop()
                    }
                }
            }
        }
        
        // Conteúdo principal
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#1e1e1e"
            
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 15
                spacing: 12
                
                // Ícone e status
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 10
                    Text { text: "🎙️"; font.pixelSize: 28 }
                    Text {
                        text: isPlaying ? "Reproduzindo locução..." : "Aguardando áudio..."
                        color: "#ffffff"
                        font.pixelSize: 14
                        font.bold: true
                    }
                }
                
                // Caixa de texto do TTS
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: "#2a2a2a"
                    radius: 8
                    border.color: "#444"
                    
                    ScrollView {
                        anchors.fill: parent
                        anchors.margins: 10
                        clip: true
                        
                        TextArea {
                            text: ttsText || "Nenhum script disponível."
                            color: "#e0e0e0"
                            font.pixelSize: 13
                            font.family: "Segoe UI, Roboto"
                            wrapMode: Text.WordWrap
                            readOnly: true
                            background: null
                        }
                    }
                }
            }
        }
        
        // Barra de progresso
        Rectangle {
            Layout.fillWidth: true
            height: 4
            color: "#333"
            
            Rectangle {
                width: parent.width * progress
                height: parent.height
                color: "#cc0000"
                
                Behavior on width { NumberAnimation { duration: 200 } }
            }
        }
        
        // Controles
        Rectangle {
            Layout.fillWidth: true
            height: 60
            color: "#2a2a2a"
            radius: 12
            
            // Arredondar apenas base
            Rectangle {
                anchors.top: parent.top
                width: parent.width
                height: parent.radius
                color: parent.color
            }
            
            RowLayout {
                anchors.centerIn: parent
                spacing: 20
                
                // Play/Pause
                Button {
                    text: isPlaying ? "⏸" : "▶"
                    Layout.preferredWidth: 50
                    Layout.preferredHeight: 50
                    background: Rectangle { color: "#cc0000"; radius: 25 }
                    contentItem: Text { 
                        text: parent.text
                        color: "#fff"
                        font.pixelSize: 20
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter 
                    }
                    onClicked: togglePause()
                }
                
                // Separador
                Rectangle { width: 1; height: 30; color: "#444" }
                
                // Fechar
                Button {
                    text: "✕ Fechar"
                    Layout.preferredWidth: 100
                    Layout.preferredHeight: 40
                    background: Rectangle { 
                        color: parent.hovered ? "#d44" : "transparent"
                        border.color: "#555"
                        radius: 6 
                    }
                    contentItem: Text { 
                        text: parent.text
                        color: parent.hovered ? "#fff" : "#ccc"
                        font.pixelSize: 12
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter 
                    }
                    onClicked: stop()
                }
            }
        }
    }
    
    // ═══════════════════════════════════════════════════════════
    // CONEXÕES
    // ═══════════════════════════════════════════════════════════
    Connections {
        target: Backend
        
        function onOverlayProgress(value) {
            progress = value
        }
        
        function onOverlayTrackFinished() {
            playNext()
        }
        
        function onOverlayTTSReady(path) {
            console.log("[OverlayPopup] TTS Ready:", path)
            filesList = [path]
            currentTitle = "Locução Radio IA"
            playFile(0)
        }
    }
    
    onClosed: {
        isClosing = true
        Backend.stopOverlay()
        playbackStopped()
        finished()
    }
}
