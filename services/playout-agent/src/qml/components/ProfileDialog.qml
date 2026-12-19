/*
═══════════════════════════════════════════════════════════════════════════════
                     Profile Dialog - Cadastro da Rádio/TV
═══════════════════════════════════════════════════════════════════════════════

Popup independente para gerenciar o cadastro da estação.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "settings"

Popup {
    id: profileDialog
    width: 800
    height: 540
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    // ANIMAÇÕES
    enter: Transition { 
        ParallelAnimation { 
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 250 } 
            NumberAnimation { property: "scale"; from: 0.9; to: 1; duration: 250 } 
        } 
    }
    exit: Transition { 
        ParallelAnimation { 
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 200 } 
            NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: 200 } 
        } 
    }
    
    background: Rectangle { 
        color: Theme.deskBase
        border.color: Theme.deskBorder
        radius: 6
        layer.enabled: true 
    }
    
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        
        // Header
        Rectangle {
            Layout.fillWidth: true
            height: 44
            color: Theme.deskPanelDark
            radius: 4
            
            Text { 
                anchors.centerIn: parent
                text: "📻 PERFIL DA RÁDIO/TV"
                color: Theme.deskText
                font.pixelSize: 14
                font.bold: true 
            }
            
            Text { 
                anchors.right: parent.right
                anchors.rightMargin: 15
                anchors.verticalCenter: parent.verticalCenter
                text: "✕"
                color: Theme.deskTextDim
                font.pixelSize: 16
                MouseArea { 
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: profileDialog.close() 
                } 
            }
        }
        
        // Content - StationRegistration
        StationRegistration {
            id: stationReg
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
        
        // Footer
        Rectangle { 
            Layout.fillWidth: true
            height: 1
            color: Theme.deskBorder 
        }
        
        RowLayout {
            Layout.fillWidth: true
            height: 50
            Layout.margins: 10
            
            Item { Layout.fillWidth: true }
            
            Rectangle { 
                width: 100
                height: 32
                radius: 4
                color: "transparent"
                border.color: Theme.deskBorder
                Text { anchors.centerIn: parent; text: "Cancelar"; color: Theme.deskText } 
                MouseArea { 
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: profileDialog.close() 
                } 
            }
            
            Rectangle { 
                width: 120
                height: 32
                radius: 3
                color: Theme.nextUp
                Text { anchors.centerIn: parent; text: "💾 Salvar"; color: "#ffffff"; font.bold: true } 
                MouseArea { 
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        stationReg.saveProfile()
                        profileDialog.close()
                    }
                } 
            }
        }
    }
}
