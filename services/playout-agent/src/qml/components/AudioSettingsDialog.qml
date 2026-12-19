import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "settings"

Popup {
    id: dialog
    width: 800
    height: 560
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
    property real fadeInDuration: 0
    property real fadeOutDuration: 0

    onAboutToShow: {
        if (Backend) {
            var s = Backend.settings
            audioMode = s.audioMode || "auto"
            audioPreamp = s.audioPreamp || 0.0
            eqBands = s.eqBands || Array(16).fill(0.0)
            compressorThreshold = s.compressorThreshold || -20.0
            compressorRatio = s.compressorRatio || 4.0
            spatialWidth = s.spatialWidth || 1.0
            spatialRoom = s.spatialRoom || 0.2
            spatialWetMix = s.spatialWetMix || 0.1
            enhancerLevel = s.enhancerLevel || 0.0
            desserLevel = s.desserLevel || 0.0
            lowCutEnabled = s.lowCutEnabled || false
            fadeInDuration = s.fadeInDuration || 0.0
            fadeOutDuration = s.fadeOutDuration || 0.0
        }
    }
    
    function saveAndClose() {
        if (Backend) {
            Backend.updateSettings({
                "audioMode": audioMode,
                "audioPreamp": audioPreamp,
                "eqBands": eqBands,
                "compressorThreshold": compressorThreshold,
                "compressorRatio": compressorRatio,
                "spatialWidth": spatialWidth,
                "spatialRoom": spatialRoom,
                "spatialWetMix": spatialWetMix,
                "enhancerLevel": enhancerLevel,
                "desserLevel": desserLevel,
                "lowCutEnabled": lowCutEnabled,
                "fadeInDuration": fadeInDuration,
                "fadeOutDuration": fadeOutDuration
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
                text: "🔊 PROCESSADOR E EFEITOS DE ÁUDIO"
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
        AudioConfigTab {
            Layout.fillWidth: true
            Layout.fillHeight: true
            
            audioMode: dialog.audioMode
            onAudioModeChanged: dialog.audioMode = audioMode
            eqBands: dialog.eqBands
            onEqBandsChanged: {
                if (JSON.stringify(dialog.eqBands) !== JSON.stringify(eqBands)) {
                    dialog.eqBands = eqBands
                }
            }
            audioPreamp: dialog.audioPreamp
            onAudioPreampChanged: dialog.audioPreamp = audioPreamp
            compressorThreshold: dialog.compressorThreshold
            onCompressorThresholdChanged: dialog.compressorThreshold = compressorThreshold
            compressorRatio: dialog.compressorRatio
            onCompressorRatioChanged: dialog.compressorRatio = compressorRatio
            spatialWidth: dialog.spatialWidth
            onSpatialWidthChanged: dialog.spatialWidth = spatialWidth
            spatialRoom: dialog.spatialRoom
            onSpatialRoomChanged: dialog.spatialRoom = spatialRoom
            spatialWetMix: dialog.spatialWetMix
            onSpatialWetMixChanged: dialog.spatialWetMix = spatialWetMix
            enhancerLevel: dialog.enhancerLevel
            onEnhancerLevelChanged: dialog.enhancerLevel = enhancerLevel
            desserLevel: dialog.desserLevel
            onDesserLevelChanged: dialog.desserLevel = desserLevel
            lowCutEnabled: dialog.lowCutEnabled
            onLowCutEnabledChanged: dialog.lowCutEnabled = lowCutEnabled
            
            fadeInDuration: dialog.fadeInDuration
            onFadeInDurationChanged: dialog.fadeInDuration = fadeInDuration
            fadeOutDuration: dialog.fadeOutDuration
            onFadeOutDurationChanged: dialog.fadeOutDuration = fadeOutDuration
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
