import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "settings"

Popup {
    id: dialog
    width: 680
    height: 520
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
    
    // PROPRIEDADES DE ESTADO
    property bool aiEnabled: true
    property bool songAnnouncerEnabled: true
    property int songAnnouncerFrequency: 3
    property string weatherVoice: "locutor1"
    property real weatherSpeed: 0.0
    property string newsVoice: "locutor1"
    property real newsSpeed: 0.0
    property string songsVoice: "locutor1"
    property real songsSpeed: 0.0
    property string whatsappVoice: "locutor1"
    property real whatsappSpeed: 0.0
    property string historyVoice: "locutor1"
    property real historySpeed: 0.0
    property string weatherCity: "São Paulo"
    property string userState: "PR"
    property bool whatsappReaderEnabled: true
    property bool whatsappAutoRead: true
    property real aiSpeechSpeed: 1.0

    onAboutToShow: {
        if (Backend) {
            var s = Backend.settings
            aiEnabled = s.aiEnabled !== undefined ? s.aiEnabled : true
            songAnnouncerEnabled = s.songAnnouncerEnabled !== undefined ? s.songAnnouncerEnabled : true
            songAnnouncerFrequency = s.songAnnouncerFrequency || 3
            songsVoice = s.songsVoice || "locutor1"
            songsSpeed = s.songsSpeed || 0.0
            weatherVoice = s.weatherVoice || "locutor1"
            weatherSpeed = s.weatherSpeed || 0.0
            newsVoice = s.newsVoice || "locutor1"
            newsSpeed = s.newsSpeed || 0.0
            whatsappVoice = s.whatsappVoice || "locutor1"
            whatsappSpeed = s.whatsappSpeed || 0.0
            historyVoice = s.historyVoice || "locutor1"
            historySpeed = s.historySpeed || 0.0
            weatherCity = s.weatherCity || "São Paulo"
            userState = s.userState || "PR"
            whatsappReaderEnabled = s.whatsappReaderEnabled !== undefined ? s.whatsappReaderEnabled : true
            whatsappAutoRead = s.whatsappAutoRead !== undefined ? s.whatsappAutoRead : true
            aiSpeechSpeed = s.aiSpeechSpeed || 1.0
        }
    }
    
    function saveAndClose() {
        if (Backend) {
            Backend.updateSettings({
                "aiEnabled": aiEnabled,
                "songAnnouncerEnabled": songAnnouncerEnabled,
                "songAnnouncerFrequency": songAnnouncerFrequency,
                "songsVoice": songsVoice,
                "songsSpeed": songsSpeed,
                "weatherVoice": weatherVoice,
                "weatherSpeed": weatherSpeed,
                "newsVoice": newsVoice,
                "newsSpeed": newsSpeed,
                "whatsappVoice": whatsappVoice,
                "whatsappSpeed": whatsappSpeed,
                "historyVoice": historyVoice,
                "historySpeed": historySpeed,
                "weatherCity": weatherCity,
                "userState": userState,
                "whatsappReaderEnabled": whatsappReaderEnabled,
                "whatsappAutoRead": whatsappAutoRead,
                "aiSpeechSpeed": aiSpeechSpeed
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
                text: "🤖 CONFIGURAÇÕES DA RÁDIO IA"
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
        AIConfigTab {
            Layout.fillWidth: true
            Layout.fillHeight: true
            
            aiEnabled: dialog.aiEnabled
            onAiEnabledChanged: dialog.aiEnabled = aiEnabled
            announcerEnabled: dialog.songAnnouncerEnabled
            onAnnouncerEnabledChanged: dialog.songAnnouncerEnabled = announcerEnabled
            announcerFrequency: dialog.songAnnouncerFrequency
            onAnnouncerFrequencyChanged: dialog.songAnnouncerFrequency = announcerFrequency
            
            songsVoice: dialog.songsVoice
            onSongsVoiceChanged: dialog.songsVoice = songsVoice
            songsSpeed: dialog.songsSpeed
            onSongsSpeedChanged: dialog.songsSpeed = songsSpeed
            
            weatherVoice: dialog.weatherVoice
            onWeatherVoiceChanged: dialog.weatherVoice = weatherVoice
            weatherSpeed: dialog.weatherSpeed
            onWeatherSpeedChanged: dialog.weatherSpeed = weatherSpeed
            
            newsVoice: dialog.newsVoice
            onNewsVoiceChanged: dialog.newsVoice = newsVoice
            newsSpeed: dialog.newsSpeed
            onNewsSpeedChanged: dialog.newsSpeed = newsSpeed
            
            whatsappVoice: dialog.whatsappVoice
            onWhatsappVoiceChanged: dialog.whatsappVoice = whatsappVoice
            whatsappSpeed: dialog.whatsappSpeed
            onWhatsappSpeedChanged: dialog.whatsappSpeed = whatsappSpeed
            
            historyVoice: dialog.historyVoice
            onHistoryVoiceChanged: dialog.historyVoice = historyVoice
            historySpeed: dialog.historySpeed
            onHistorySpeedChanged: dialog.historySpeed = historySpeed
            
            weatherCity: dialog.weatherCity
            onWeatherCityChanged: dialog.weatherCity = weatherCity
            userState: dialog.userState
            onUserStateChanged: dialog.userState = userState
            
            whatsappEnabled: dialog.whatsappReaderEnabled
            onWhatsappEnabledChanged: dialog.whatsappReaderEnabled = whatsappEnabled
            whatsappAutoRead: dialog.whatsappAutoRead
            onWhatsappAutoReadChanged: dialog.whatsappAutoRead = whatsappAutoRead
            aiSpeechSpeed: dialog.aiSpeechSpeed
            onAiSpeechSpeedChanged: dialog.aiSpeechSpeed = aiSpeechSpeed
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
