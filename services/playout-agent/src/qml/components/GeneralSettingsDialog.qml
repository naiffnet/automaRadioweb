import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "settings"

Popup {
    id: dialog
    width: 580
    height: 480
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    onClosed: {
        if (Backend) {
            Backend.discardThemePreview()
        }
    }
    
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
    
    property string startupMode: "resume"
    property int startupDelay: 5
    property string defaultPlaylist: ""
    property bool deadAirProtection: true

    onAboutToShow: {
        if (Backend) {
            var s = Backend.settings
            startupMode = s.startupMode || "resume"
            startupDelay = s.startupDelay !== undefined ? s.startupDelay : 5
            defaultPlaylist = s.defaultPlaylist || ""
            deadAirProtection = s.deadAirProtection !== undefined ? s.deadAirProtection : true
        }
    }
    
    function saveAndClose() {
        if (Backend) {
            Backend.updateSettings({
                "startupMode": startupMode,
                "startupDelay": startupDelay,
                "defaultPlaylist": defaultPlaylist,
                "deadAirProtection": deadAirProtection,
                "themeName": Theme.currentTheme
            })
        }
        dialog.close()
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
                text: "🖥️ CONFIGURAÇÕES GERAIS"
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
        GeneralConfigTab {
            Layout.fillWidth: true
            Layout.fillHeight: true
            
            startupMode: dialog.startupMode
            onStartupModeChanged: dialog.startupMode = startupMode
            startupDelay: dialog.startupDelay
            onStartupDelayChanged: dialog.startupDelay = startupDelay
            defaultPlaylist: dialog.defaultPlaylist
            onDefaultPlaylistChanged: dialog.defaultPlaylist = defaultPlaylist
            deadAirProtection: dialog.deadAirProtection
            onDeadAirProtectionChanged: dialog.deadAirProtection = deadAirProtection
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
                color: "transparent"
                border.color: Theme.deskBorder
                Text { anchors.centerIn: parent; text: "Cancelar"; color: Theme.deskText; font.pixelSize: 11 } 
                MouseArea { anchors.fill: parent; onClicked: dialog.close() } 
            }
            Rectangle { 
                width: 120
                height: 32
                radius: 3
                color: Theme.nextUp
                Text { anchors.centerIn: parent; text: "Salvar"; color: "#ffffff"; font.bold: true; font.pixelSize: 11 } 
                MouseArea { anchors.fill: parent; onClicked: dialog.saveAndClose() } 
            }
        }
    }
}
