import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "settings"

Popup {
    id: dialog
    width: 620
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
    property bool showNewsTab: true
    property bool newsHourEnabled: true
    property string newsHourSource: "g1"
    property int newsHourMaxNews: 5
    property int newsCacheInterval: 6
    property var newsCategories: ["geral", "politica", "economia"]
    property bool newsAudioEnabled: false
    property int newsAudioMaxDuration: 300
    property int historyNarratorChance: 20
    property string newsTeams: ""

    onAboutToShow: {
        if (Backend) {
            var s = Backend.settings
            showNewsTab = s.showNewsTab !== undefined ? s.showNewsTab : true
            newsHourEnabled = s.newsHourEnabled !== undefined ? s.newsHourEnabled : true
            newsHourSource = s.newsHourSource || "g1"
            newsHourMaxNews = s.newsHourMaxNews || 5
            newsCacheInterval = s.newsCacheInterval || 6
            newsCategories = s.newsCategories || ["geral", "politica", "economia"]
            newsAudioEnabled = s.newsAudioEnabled !== undefined ? s.newsAudioEnabled : false
            newsAudioMaxDuration = s.newsAudioMaxDuration || 300
            historyNarratorChance = s.historyNarratorChance !== undefined ? s.historyNarratorChance : 20
            newsTeams = s.newsTeams || ""
        }
    }
    
    function saveAndClose() {
        if (Backend) {
            Backend.updateSettings({
                "showNewsTab": showNewsTab,
                "newsHourEnabled": newsHourEnabled,
                "newsHourSource": newsHourSource,
                "newsHourMaxNews": newsHourMaxNews,
                "newsCacheInterval": newsCacheInterval,
                "newsCategories": newsCategories,
                "newsAudioEnabled": newsAudioEnabled,
                "newsAudioMaxDuration": newsAudioMaxDuration,
                "historyNarratorChance": historyNarratorChance,
                "newsTeams": newsTeams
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
                text: "📰 CONFIGURAÇÕES DE NOTÍCIAS"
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
        NewsConfigTab {
            Layout.fillWidth: true
            Layout.fillHeight: true
            
            newsTeams: dialog.newsTeams
            onNewsTeamsChanged: dialog.newsTeams = newsTeams
            showNewsTab: dialog.showNewsTab
            onShowNewsTabChanged: dialog.showNewsTab = showNewsTab
            newsEnabled: dialog.newsHourEnabled
            onNewsEnabledChanged: dialog.newsHourEnabled = newsEnabled
            newsSource: dialog.newsHourSource
            onNewsSourceChanged: dialog.newsHourSource = newsSource
            newsMax: dialog.newsHourMaxNews
            onNewsMaxChanged: dialog.newsHourMaxNews = newsMax
            newsCacheInterval: dialog.newsCacheInterval
            onNewsCacheIntervalChanged: dialog.newsCacheInterval = newsCacheInterval
            newsCategories: dialog.newsCategories
            onNewsCategoriesChanged: {
                if (JSON.stringify(dialog.newsCategories) !== JSON.stringify(newsCategories)) {
                    dialog.newsCategories = newsCategories
                }
            }
            newsAudioEnabled: dialog.newsAudioEnabled
            onNewsAudioEnabledChanged: dialog.newsAudioEnabled = newsAudioEnabled
            newsAudioMaxDuration: dialog.newsAudioMaxDuration
            onNewsAudioMaxDurationChanged: dialog.newsAudioMaxDuration = newsAudioMaxDuration
            historyChance: dialog.historyNarratorChance
            onHistoryChanceChanged: dialog.historyNarratorChance = historyChance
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
