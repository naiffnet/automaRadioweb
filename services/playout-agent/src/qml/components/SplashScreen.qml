import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import ".."

Rectangle {
    id: splashRoot
    anchors.fill: parent
    color: "#000000" // Fundo preto puro para elegância
    z: 9999 // Sempre no topo
    
    property bool active: true
    property string logoSource: ""
    property string stationName: "MediaPlayout"
    
    // Animação de Fade Out
    Behavior on opacity {
        NumberAnimation { duration: 800; easing.type: Easing.InOutQuad }
    }
    
    opacity: active ? 1.0 : 0.0
    visible: opacity > 0
    
    ColumnLayout {
        anchors.centerIn: parent
        spacing: 30
        
        // Área do Logo
        Item {
            Layout.preferredWidth: 200
            Layout.preferredHeight: 200
            Layout.alignment: Qt.AlignHCenter
            
            Image {
                id: logoImage
                anchors.fill: parent
                source: Theme.formatImagePath(splashRoot.logoSource)
                fillMode: Image.PreserveAspectFit
                visible: splashRoot.logoSource !== ""
                smooth: true
            }
            
            // Fallback: Nome se não houver logo
            ColumnLayout {
                anchors.centerIn: parent
                visible: !logoImage.visible
                spacing: 10
                
                Text {
                    text: "📻"
                    font.pixelSize: 64
                    Layout.alignment: Qt.AlignHCenter
                }
                
                Text {
                    text: splashRoot.stationName
                    color: "#ffffff"
                    font.pixelSize: 24
                    font.bold: true
                    font.letterSpacing: 2
                    Layout.alignment: Qt.AlignHCenter
                }
            }
        }
        
        // Barra de Carregamento Animada
        ColumnLayout {
            Layout.preferredWidth: 300
            Layout.alignment: Qt.AlignHCenter
            spacing: 10
            
            // Trilho da barra
            Rectangle {
                Layout.fillWidth: true
                height: 4
                color: "#1a1a1a"
                radius: 2
                clip: true
                
                // Barra de progresso (Elite Red)
                Rectangle {
                    id: progressBar
                    height: parent.height
                    width: parent.width * (Backend ? Backend.initProgress / 100.0 : 0)
                    color: "#cc0000"
                    radius: 2
                    
                    // Suavização do movimento da barra real
                    Behavior on width {
                        NumberAnimation { duration: 300; easing.type: Easing.OutQuad }
                    }
                    
                    // Brilho pulsante na ponta
                    Rectangle {
                        anchors.right: parent.right
                        height: parent.height
                        width: 20
                        visible: progressBar.width > 0 && progressBar.width < 300
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.0; color: "transparent" }
                            GradientStop { position: 1.0; color: "#ff3333" }
                        }
                    }
                }
            }
            
            Text {
                text: (Backend && Backend.initProgress < 100) ? "INICIALIZANDO SISTEMAS..." : "SISTEMA PRONTO"
                color: "#444444"
                font.pixelSize: 11
                font.bold: true
                font.letterSpacing: 1
                Layout.alignment: Qt.AlignHCenter
            }
        }
    }
    
    // Método para fechar
    function dismiss() {
        active = false
    }
}
