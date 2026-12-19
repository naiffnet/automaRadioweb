import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "sidepanel"
import "settings"

Popup {
    id: settingsDialog
    width: 850
    height: 580
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    onClosed: {
        if (Backend) {
            Backend.discardThemePreview()
        }
    }
    
    function openTab(tabIndex) {
        stackLayout.currentIndex = tabIndex
        open()
    }
    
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
    
    // PROPRIEDADES (ESTADO)
    property string masterFolder: ""
    property string stationLogo: ""
    property string audioMode: "auto"
    property var eqBands: [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]
    property real audioPreamp: 0
    property real compressorThreshold: -20
    property real compressorRatio: 4
    property real spatialWidth: 1.0
    property real spatialRoom: 0.2
    property real spatialWetMix: 0.1
    property real enhancerLevel: 0
    property real desserLevel: 0
    property bool lowCutEnabled: false
    property string weatherCity: "São Paulo"
    property string newsTeams: ""
    
    // AI / News Settings
    property bool aiEnabled: true
    property bool songAnnouncerEnabled: true
    property int songAnnouncerFrequency: 3
    property bool showNewsTab: true
    property string songAnnouncerVoice: "locutor1"
    property string songAnnouncerStyle: "natural"
    property bool newsHourEnabled: true
    property string newsHourSource: "g1"
    property int newsHourMaxNews: 5
    property int newsCacheInterval: 6
    property var newsCategories: ["geral", "politica", "economia"]
    property bool newsAudioEnabled: false
    property int newsAudioMaxDuration: 300
    property string userState: "PR"
    property bool weatherEnabled: true
    property string weatherApiKey: ""
    property bool musicBlockEnabled: true
    property int musicBlockThreshold: 3
    property bool historyNarratorEnabled: true
    property int historyNarratorChance: 20
    property bool whatsappReaderEnabled: true
    property bool whatsappAutoRead: true
    property real aiSpeechSpeed: 1.0
    
    // Granular AI Settings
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
    
    property bool schedulerEnabled: true
    property bool deadAirProtection: true
    property real fadeInDuration: 0
    property real fadeOutDuration: 0
    
    // Startup
    property string startupMode: "resume"
    property int startupDelay: 5
    property string defaultPlaylist: ""
    
    property var eventsModel: null

    onAboutToShow: {
        if (Backend) {
            var s = Backend.settings
            masterFolder = s.masterFolder || ""
            stationLogo = s.stationLogo || ""
            audioMode = s.audioMode || "auto"
            audioPreamp = s.audioPreamp || 0.0
            eqBands = s.eqBands || Array(16).fill(0.0)
            compressorThreshold = s.compressorThreshold || -20.0
            compressorRatio = s.compressorRatio || 4.0
            spatialWidth = s.spatialWidth || 1.0
            spatialRoom = s.spatialRoom || 0.2
            enhancerLevel = s.enhancerLevel || 0.0
            desserLevel = s.desserLevel || 0.0
            lowCutEnabled = s.lowCutEnabled || false
            weatherCity = s.weatherCity || "São Paulo"
            newsTeams = s.newsTeams || ""
            aiEnabled = s.aiEnabled !== undefined ? s.aiEnabled : true
            songAnnouncerEnabled = s.songAnnouncerEnabled !== undefined ? s.songAnnouncerEnabled : true
            songAnnouncerFrequency = s.songAnnouncerFrequency || 3
            songAnnouncerVoice = s.songAnnouncerVoice || "locutor1"
            songAnnouncerStyle = s.songAnnouncerStyle || "natural"
            newsHourEnabled = s.newsHourEnabled !== undefined ? s.newsHourEnabled : true
            showNewsTab = s.showNewsTab !== undefined ? s.showNewsTab : true
            newsHourSource = s.newsHourSource || "g1"
            newsHourMaxNews = s.newsHourMaxNews || 5
            weatherEnabled = s.weatherEnabled !== undefined ? s.weatherEnabled : true
            musicBlockEnabled = s.musicBlockEnabled !== undefined ? s.musicBlockEnabled : true
            whatsappReaderEnabled = s.whatsappReaderEnabled !== undefined ? s.whatsappReaderEnabled : true
            startupMode = s.startupMode || "resume"
            startupDelay = s.startupDelay !== undefined ? s.startupDelay : 5
            defaultPlaylist = s.defaultPlaylist || ""
            aiSpeechSpeed = s.aiSpeechSpeed || 1.0
            newsCategories = s.newsCategories || ["geral", "politica", "economia"]
            
            weatherVoice = s.weatherVoice || "locutor1"
            weatherSpeed = s.weatherSpeed || 0.0
            newsVoice = s.newsVoice || "locutor1"
            newsSpeed = s.newsSpeed || 0.0
            songsVoice = s.songsVoice || "locutor1"
            songsSpeed = s.songsSpeed || 0.0
            whatsappVoice = s.whatsappVoice || "locutor1"
            whatsappSpeed = s.whatsappSpeed || 0.0
            historyVoice = s.historyVoice || "locutor1"
            historySpeed = s.historySpeed || 0.0
            deadAirProtection = s.deadAirProtection !== undefined ? s.deadAirProtection : true
            fadeInDuration = s.fadeInDuration || 0.0
            fadeOutDuration = s.fadeOutDuration || 0.0
        }
    }
    
    function saveAndClose() {
        if (Backend) {
            Backend.updateSettings({
                "masterFolder": masterFolder, "stationLogo": stationLogo, "audioMode": audioMode,
                "audioPreamp": audioPreamp, "eqBands": eqBands, "compressorThreshold": compressorThreshold,
                "compressorRatio": compressorRatio, "spatialWidth": spatialWidth, "spatialRoom": spatialRoom,
                "lowCutEnabled": lowCutEnabled,
                "weatherCity": weatherCity, "newsTeams": newsTeams, "aiEnabled": aiEnabled, "songAnnouncerEnabled": songAnnouncerEnabled,
                "songAnnouncerFrequency": songAnnouncerFrequency, "songAnnouncerVoice": songAnnouncerVoice,
                "songAnnouncerStyle": songAnnouncerStyle, "newsHourEnabled": newsHourEnabled,
                "newsHourSource": newsHourSource, "newsHourMaxNews": newsHourMaxNews, "weatherEnabled": weatherEnabled,
                "whatsappReaderEnabled": whatsappReaderEnabled, "startupMode": startupMode,
                "startupDelay": startupDelay, "defaultPlaylist": defaultPlaylist,
                "aiSpeechSpeed": aiSpeechSpeed, "deadAirProtection": deadAirProtection,
                "newsCategories": newsCategories,
                "showNewsTab": showNewsTab,
                "weatherVoice": weatherVoice, "weatherSpeed": weatherSpeed,
                "newsVoice": newsVoice, "newsSpeed": newsSpeed,
                "songsVoice": songsVoice, "songsSpeed": songsSpeed,
                "whatsappVoice": whatsappVoice, "whatsappSpeed": whatsappSpeed,
                "historyVoice": historyVoice, "historySpeed": historySpeed,
                "fadeInDuration": fadeInDuration, "fadeOutDuration": fadeOutDuration,
                "themeName": Theme.currentTheme
            })
        }
        settingsDialog.close()
    }
    
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        
        // Header
        Rectangle {
            Layout.fillWidth: true
            height: 40
            color: Theme.deskPanelDark
            radius: 4
            Text { 
                anchors.centerIn: parent
                text: "⚙️ CONFIGURAÇÕES"
                color: Theme.deskText
                font.bold: true 
            }
            Text { 
                anchors.right: parent.right
                anchors.rightMargin: 15
                anchors.verticalCenter: parent.verticalCenter
                text: "✕"
                color: Theme.deskTextDim
                MouseArea { 
                    anchors.fill: parent
                    onClicked: settingsDialog.close() 
                } 
            }
        }
        
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            
            // Sidebar
            Rectangle {
                Layout.preferredWidth: 150
                Layout.fillHeight: true
                color: Theme.deskBase
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 5
                    Repeater {
                        model: [
                            { icon: "🖥️", label: "Geral" },
                            { icon: "🔌", label: "Saídas" },
                            { icon: "🔊", label: "Áudio" },
                            { icon: "📁", label: "Explorador" },
                            { icon: "🤖", label: "Rádio IA" },
                            { icon: "📰", label: "Notícias" },
                            { icon: "📅", label: "Agenda" },
                            { icon: "📜", label: "Playlist" }
                        ]
                        Rectangle {
                            Layout.fillWidth: true
                            height: 38
                            radius: 3
                            color: stackLayout.currentIndex === index ? Theme.deskHover : "transparent"
                            
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 15
                                spacing: 12
                                Text { 
                                    text: modelData.icon
                                    font.pixelSize: 14
                                    Layout.preferredWidth: 20
                                    horizontalAlignment: Text.AlignHCenter 
                                }
                                Text { 
                                    text: modelData.label
                                    color: stackLayout.currentIndex === index ? Theme.deskText : Theme.deskTextDim
                                    font.pixelSize: 11
                                    Layout.fillWidth: true 
                                }
                            }
                            MouseArea { 
                                anchors.fill: parent
                                onClicked: stackLayout.currentIndex = index 
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
            }
            
            Rectangle { 
                width: 1
                Layout.fillHeight: true
                color: Theme.deskBorder 
            }
            
            StackLayout {
                id: stackLayout
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: 0
                
                // 0. Geral
                GeneralConfigTab {
                    startupMode: settingsDialog.startupMode
                    onStartupModeChanged: settingsDialog.startupMode = startupMode
                    startupDelay: settingsDialog.startupDelay
                    onStartupDelayChanged: settingsDialog.startupDelay = startupDelay
                    defaultPlaylist: settingsDialog.defaultPlaylist
                    onDefaultPlaylistChanged: settingsDialog.defaultPlaylist = defaultPlaylist
                    deadAirProtection: settingsDialog.deadAirProtection
                    onDeadAirProtectionChanged: settingsDialog.deadAirProtection = deadAirProtection
                }

                // 1. Saídas
                OutputsConfigTab {}

                // 2. Áudio
                AudioConfigTab {
                    id: audioTab
                    audioMode: settingsDialog.audioMode
                    onAudioModeChanged: settingsDialog.audioMode = audioMode
                    eqBands: settingsDialog.eqBands
                    onEqBandsChanged: {
                        if (JSON.stringify(settingsDialog.eqBands) !== JSON.stringify(eqBands)) {
                            settingsDialog.eqBands = eqBands
                        }
                    }
                    audioPreamp: settingsDialog.audioPreamp
                    onAudioPreampChanged: settingsDialog.audioPreamp = audioPreamp
                    compressorThreshold: settingsDialog.compressorThreshold
                    onCompressorThresholdChanged: settingsDialog.compressorThreshold = compressorThreshold
                    compressorRatio: settingsDialog.compressorRatio
                    onCompressorRatioChanged: settingsDialog.compressorRatio = compressorRatio
                    spatialWidth: settingsDialog.spatialWidth
                    onSpatialWidthChanged: settingsDialog.spatialWidth = spatialWidth
                    spatialRoom: settingsDialog.spatialRoom
                    onSpatialRoomChanged: settingsDialog.spatialRoom = spatialRoom
                    spatialWetMix: settingsDialog.spatialWetMix
                    onSpatialWetMixChanged: settingsDialog.spatialWetMix = spatialWetMix
                    enhancerLevel: settingsDialog.enhancerLevel
                    onEnhancerLevelChanged: settingsDialog.enhancerLevel = enhancerLevel
                    desserLevel: settingsDialog.desserLevel
                    onDesserLevelChanged: settingsDialog.desserLevel = desserLevel
                    lowCutEnabled: settingsDialog.lowCutEnabled
                    onLowCutEnabledChanged: settingsDialog.lowCutEnabled = lowCutEnabled
                    
                    fadeInDuration: settingsDialog.fadeInDuration
                    onFadeInDurationChanged: settingsDialog.fadeInDuration = fadeInDuration
                    fadeOutDuration: settingsDialog.fadeOutDuration
                    onFadeOutDurationChanged: settingsDialog.fadeOutDuration = fadeOutDuration
                    
                }

                // 3. Explorador
                ExplorerConfigTab { 
                    masterFolder: settingsDialog.masterFolder
                    onMasterFolderChanged: settingsDialog.masterFolder = masterFolder
                }

                // 4. Rádio IA
                AIConfigTab {
                    aiEnabled: settingsDialog.aiEnabled
                    onAiEnabledChanged: settingsDialog.aiEnabled = aiEnabled
                    announcerEnabled: settingsDialog.songAnnouncerEnabled
                    onAnnouncerEnabledChanged: settingsDialog.songAnnouncerEnabled = announcerEnabled
                    announcerFrequency: settingsDialog.songAnnouncerFrequency
                    onAnnouncerFrequencyChanged: settingsDialog.songAnnouncerFrequency = announcerFrequency
                    
                    songsVoice: settingsDialog.songsVoice
                    onSongsVoiceChanged: settingsDialog.songsVoice = songsVoice
                    songsSpeed: settingsDialog.songsSpeed
                    onSongsSpeedChanged: settingsDialog.songsSpeed = songsSpeed
                    
                    weatherVoice: settingsDialog.weatherVoice
                    onWeatherVoiceChanged: settingsDialog.weatherVoice = weatherVoice
                    weatherSpeed: settingsDialog.weatherSpeed
                    onWeatherSpeedChanged: settingsDialog.weatherSpeed = weatherSpeed
                    
                    newsVoice: settingsDialog.newsVoice
                    onNewsVoiceChanged: settingsDialog.newsVoice = newsVoice
                    newsSpeed: settingsDialog.newsSpeed
                    onNewsSpeedChanged: settingsDialog.newsSpeed = newsSpeed
                    
                    whatsappVoice: settingsDialog.whatsappVoice
                    onWhatsappVoiceChanged: settingsDialog.whatsappVoice = whatsappVoice
                    whatsappSpeed: settingsDialog.whatsappSpeed
                    onWhatsappSpeedChanged: settingsDialog.whatsappSpeed = whatsappSpeed
                    
                    historyVoice: settingsDialog.historyVoice
                    onHistoryVoiceChanged: settingsDialog.historyVoice = historyVoice
                    historySpeed: settingsDialog.historySpeed
                    onHistorySpeedChanged: settingsDialog.historySpeed = historySpeed
                    
                    weatherCity: settingsDialog.weatherCity
                    onWeatherCityChanged: settingsDialog.weatherCity = weatherCity
                    userState: settingsDialog.userState
                    onUserStateChanged: settingsDialog.userState = userState
                    
                    whatsappEnabled: settingsDialog.whatsappReaderEnabled
                    onWhatsappEnabledChanged: settingsDialog.whatsappReaderEnabled = whatsappEnabled
                    whatsappAutoRead: settingsDialog.whatsappAutoRead
                    onWhatsappAutoReadChanged: settingsDialog.whatsappAutoRead = whatsappAutoRead
                    aiSpeechSpeed: settingsDialog.aiSpeechSpeed
                    onAiSpeechSpeedChanged: settingsDialog.aiSpeechSpeed = aiSpeechSpeed
                }

                // 5. Notícias
                NewsConfigTab {
                    newsTeams: settingsDialog.newsTeams
                    onNewsTeamsChanged: settingsDialog.newsTeams = newsTeams
                    showNewsTab: settingsDialog.showNewsTab
                    onShowNewsTabChanged: settingsDialog.showNewsTab = showNewsTab
                    newsEnabled: settingsDialog.newsHourEnabled
                    onNewsEnabledChanged: settingsDialog.newsHourEnabled = newsEnabled
                    newsSource: settingsDialog.newsHourSource
                    onNewsSourceChanged: settingsDialog.newsHourSource = newsSource
                    newsMax: settingsDialog.newsHourMaxNews
                    onNewsMaxChanged: settingsDialog.newsHourMaxNews = newsMax
                    newsCacheInterval: settingsDialog.newsCacheInterval
                    onNewsCacheIntervalChanged: settingsDialog.newsCacheInterval = newsCacheInterval
                    newsCategories: settingsDialog.newsCategories
                    onNewsCategoriesChanged: {
                        if (JSON.stringify(settingsDialog.newsCategories) !== JSON.stringify(newsCategories)) {
                            settingsDialog.newsCategories = newsCategories
                        }
                    }
                    newsAudioEnabled: settingsDialog.newsAudioEnabled
                    onNewsAudioEnabledChanged: settingsDialog.newsAudioEnabled = newsAudioEnabled
                    newsAudioMaxDuration: settingsDialog.newsAudioMaxDuration
                    onNewsAudioMaxDurationChanged: settingsDialog.newsAudioMaxDuration = newsAudioMaxDuration
                    historyChance: settingsDialog.historyNarratorChance
                    onHistoryChanceChanged: settingsDialog.historyNarratorChance = historyChance
                }

                // 6. Agenda
                EventsTab { 
                    viewMode: "rules"
                    model: settingsDialog.eventsModel 
                }

                // 7. Playlist
                Item { 
                    Text { 
                        anchors.centerIn: parent
                        text: "Playlist (Em breve)"
                        color: Theme.deskTextDim 
                    } 
                }
            }
        }
        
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
                MouseArea { anchors.fill: parent; onClicked: settingsDialog.close() } 
            }
            Rectangle { 
                width: 120
                height: 32
                radius: 3
                color: Theme.nextUp
                Text { anchors.centerIn: parent; text: "Salvar"; color: "#ffffff"; font.bold: true } 
                MouseArea { anchors.fill: parent; onClicked: settingsDialog.saveAndClose() } 
            }
        }
    }
}
