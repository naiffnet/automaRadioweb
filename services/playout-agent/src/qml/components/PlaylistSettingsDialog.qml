import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."

Popup {
    id: dialog
    width: 400
    height: 250
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    enter: Transition { 
        ParallelAnimation { 
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200 } 
            NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 200 } 
        } 
    }
    exit: Transition { 
        ParallelAnimation { 
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } 
            NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: 150 } 
        } 
    }
    
    background: Rectangle { 
        color: Theme.deskBase
        border.color: Theme.deskBorder
        radius: 6
    }
    
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        
        // Cabeçalho
        Rectangle {
            Layout.fillWidth: true
            height: 45
            color: Theme.deskPanelDark
            radius: 4
            
            Text { 
                anchors.centerIn: parent
                text: "📜 CONFIGURAÇÕES DA PLAYLIST"
                color: Theme.deskText
                font.bold: true 
                font.pixelSize: 12
            }
            Text { 
                anchors.right: parent.right
                anchors.rightMargin: 15
                anchors.verticalCenter: parent.verticalCenter
                text: "✕"
                color: Theme.deskTextDim
                font.pixelSize: 14
                MouseArea { 
                    anchors.fill: parent
                    onClicked: dialog.close() 
                } 
            }
        }
        
        // Conteúdo
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Text {
                anchors.centerIn: parent
                text: "Playlist (Em breve)"
                color: Theme.deskTextDim
                font.pixelSize: 13
                font.italic: true
            }
        }
        
        Rectangle { 
            Layout.fillWidth: true
            height: 1
            color: Theme.deskBorder 
        }
        
        // Rodapé de Ações
        RowLayout {
            Layout.fillWidth: true
            height: 50
            Layout.margins: 10
            spacing: 10
            Item { Layout.fillWidth: true }
            Rectangle { 
                width: 100
                height: 32
                radius: 3
                color: Theme.nextUp
                Text { anchors.centerIn: parent; text: "Concluir"; color: "#ffffff"; font.bold: true; font.pixelSize: 11 } 
                MouseArea { anchors.fill: parent; onClicked: dialog.close() } 
            }
        }
    }
}
