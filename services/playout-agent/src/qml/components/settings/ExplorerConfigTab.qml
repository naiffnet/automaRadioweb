import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "../.."

Item {
    id: root
    
    property string masterFolder: ""
    
    // Sinal para abrir o diálogo de pasta (já que o diálogo fica no SettingsDialog original ou aqui)
    // Para simplificar, vamos manter o diálogo aqui ou disparar um sinal.
    // Vamos colocar o FolderDialog aqui para ser autossuficiente.
    
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 20
        
        Text {
            text: "Configurações do Explorador"
            color: Theme.deskText
            font.bold: true
            font.pixelSize: 14
        }
        
        ColumnLayout {
            spacing: 8
            Layout.fillWidth: true
            
            Text { text: "Pasta Mestra (Início da busca)"; color: Theme.deskTextDim; font.pixelSize: 11 }
            
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                
                Rectangle {
                    Layout.fillWidth: true
                    height: 30
                    color: Theme.deskBase
                    radius: 4
                    border.color: Theme.deskBorder
                    
                    TextInput {
                        id: masterPathInput
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        verticalAlignment: Text.AlignVCenter
                        text: root.masterFolder
                        color: Theme.deskText
                        font.pixelSize: 11
                        clip: true
                        onTextChanged: root.masterFolder = text
                    }
                }
                
                Rectangle {
                    width: 80; height: 30
                    color: Theme.info
                    radius: 4
                    Text { anchors.centerIn: parent; text: "Procurar..."; color: Theme.deskText; font.pixelSize: 11; font.bold: true }
                    MouseArea {
                        anchors.fill: parent
                        onClicked: { if (Backend) Backend.openMasterFolderDialog() }
                    }
                }
            }
            
            Text { 
                text: "Esta pasta será carregada automaticamente ao abrir o explorador."
                color: Theme.deskTextDim
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
        }
        
        Item { Layout.fillHeight: true }
    }

    Connections {
        target: Backend
        function onMasterFolderSelected(path) {
            root.masterFolder = path
        }
    }
}
