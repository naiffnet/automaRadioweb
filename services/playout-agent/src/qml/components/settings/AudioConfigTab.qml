import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Item {
    id: root
    
    // Propriedades vinculadas ao SettingsDialog
    property string audioMode: "auto"
    property var eqBands: []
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

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: audioCol.height + 40
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
        
        ColumnLayout {
            id: audioCol
            width: parent.width - 30
            x: 15
            spacing: 16
            
            Text {
                text: "Central de Processamento Broadcast"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 18
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                Layout.topMargin: 10
                Layout.bottomMargin: 5
            }

            // 1. MODO DE OPERAÇÃO
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 10
                Layout.bottomMargin: 10
                Text { text: "MODO DE OPERAÇÃO"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                Text { text: "Selecione como o áudio será processado."; color: Theme.deskTextDim; font.pixelSize: 12 }
                RowLayout {
                    spacing: 12
                    Rectangle {
                        Layout.preferredWidth: 160
                        height: 32
                        radius: 4
                        color: root.audioMode === "auto" ? Theme.nextUp : Theme.deskBase
                        Text { anchors.centerIn: parent; text: "Inteligente (AUTO)"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                        MouseArea { 
                            anchors.fill: parent
                            onClicked: root.audioMode = "auto"
                        }
                    }
                    Rectangle {
                        Layout.preferredWidth: 160
                        height: 32
                        radius: 4
                        color: root.audioMode === "manual" ? Theme.info : Theme.deskBase
                        Text { anchors.centerIn: parent; text: "Profissional (MANUAL)"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                        MouseArea { 
                            anchors.fill: parent
                            onClicked: root.audioMode = "manual"
                        }
                    }
                }
                Text { 
                    text: root.audioMode === "auto" ? "O sistema gerencia ganho e compressão automaticamente." : "Controle total ativado. O processamento de fábrica foi neutralizado."
                    color: Theme.deskTextDim; font.pixelSize: 12 
                }
            }

            // 2. EQUALIZADOR
            ColumnLayout {
                id: eqCol
                Layout.fillWidth: true
                spacing: 15
                opacity: root.audioMode === "manual" ? 1.0 : 0.4
                enabled: root.audioMode === "manual"
                Layout.topMargin: 15; Layout.bottomMargin: 15
                
                RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        ColumnLayout {
                            spacing: 2
                            Text { text: "1. EQUALIZADOR GRÁFICO"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                            Text { text: "Ajuste fino das frequências do som (16 bandas)."; color: Theme.deskTextDim; font.pixelSize: 12 }
                        }
                        Item { Layout.fillWidth: true }
                        ComboBox {
                            id: eqPresetCombo
                            model: ["Flat", "Rock", "Pop", "Jazz", "Classical", "Bass Boost", "Treble Boost", "Vocal", "Loudness"]
                            Layout.preferredWidth: 140
                            Layout.preferredHeight: 28
                            indicator: Item {}
                            contentItem: Text {
                                leftPadding: 10; rightPadding: 10
                                text: eqPresetCombo.displayText
                                font.pixelSize: 11; color: Theme.deskText
                                verticalAlignment: Text.AlignVCenter
                            }
                            background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                            popup: Popup {
                                y: eqPresetCombo.height; width: eqPresetCombo.width
                                implicitHeight: contentItem.implicitHeight
                                padding: 1
                                contentItem: ListView {
                                    clip: true; implicitHeight: contentHeight
                                    model: eqPresetCombo.popup.visible ? eqPresetCombo.delegateModel : null
                                    currentIndex: eqPresetCombo.highlightedIndex
                                    ScrollIndicator.vertical: ScrollIndicator { }
                                }
                                background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                            }
                            delegate: ItemDelegate {
                                width: eqPresetCombo.width
                                contentItem: Text { text: modelData; color: Theme.deskText; font: eqPresetCombo.font; elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter }
                                background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
                            }
                            onActivated: {
                                var p = currentText.toLowerCase().replace(" ", "_")
                                var presets = { 
                                    "flat": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 
                                    "rock": [4, 5, 4, 3, 1, -2, -3, -2, 0, 2, 3, 4, 3, 4, 3, 2], 
                                    "pop": [2, 3, 3, 2, 0, -1, -1, 0, 1, 2, 3, 3, 2, 3, 4, 3], 
                                    "jazz": [3, 4, 3, 2, 1, 0, -1, 1, 2, 1, 0, 1, 2, 3, 4, 5], 
                                    "classical": [3, 4, 3, 2, 1, 0, 0, 0, 0, 1, 1, 2, 3, 4, 5, 5], 
                                    "bass_boost": [8, 7, 6, 5, 4, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 
                                    "treble_boost": [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8], 
                                    "vocal": [-3, -3, -2, 0, -2, -4, -3, -1, 3, 4, 5, 4, 2, 4, 5, 4], 
                                    "loudness": [6, 5, 4, 3, 1, -1, -2, -2, -1, 0, 1, 2, 3, 5, 6, 6] 
                                }

                                if (presets[p]) {
                                    root.eqBands = presets[p].slice()
                                    if(Backend) Backend.setManualEqBands(root.eqBands)
                                }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true; Layout.preferredHeight: 250; spacing: 2
                        layoutDirection: Qt.LeftToRight
                        Repeater {
                            model: 16
                            ColumnLayout {
                                Layout.fillHeight: true; Layout.fillWidth: true; spacing: 2
                                Slider {
                                    id: s; orientation: Qt.Vertical; Layout.fillHeight: true; Layout.fillWidth: true
                                    from: 20; to: -20; value: root.eqBands[index] !== undefined ? root.eqBands[index] : 0
                                    onMoved: { 
                                        if (root.eqBands[index] !== value) {
                                            var newBands = root.eqBands.slice()
                                            newBands[index] = value
                                            root.eqBands = newBands
                                            if(Backend) Backend.setEqBand(index, value) 
                                        }
                                    }
                                    background: Rectangle {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        width: 6; height: parent.height; color: Theme.deskBase; radius: 3
                                        Rectangle {
                                            anchors.bottom: parent.bottom; width: parent.width; height: (1.0-s.visualPosition)*parent.height
                                            radius: 3; color: index < 4 ? Theme.accentRed : (index < 11 ? Theme.nextUp : Theme.deskText)
                                        }
                                    }
                                    handle: Rectangle {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        y: s.visualPosition * (s.height - height)
                                        width: 10; height: 10; radius: 5; color: Theme.deskText; border.color: Theme.deskBorder; border.width: 1
                                    }
                                }
                                Text { 
                                    text: ["25","40","63","100","160","250","400","630","1K","1.6K","2.5K","4K","6.3K","10K","12K","16K"][index]
                                    color: Theme.deskTextDim
                                    font.pixelSize: 11
                                    Layout.alignment: Qt.AlignHCenter 
                                }
                            }
                        }
                    }

                }

            // 3. COMPRESSOR
            ColumnLayout {
                id: compCol
                Layout.fillWidth: true
                spacing: 12
                opacity: root.audioMode === "manual" ? 1.0 : 0.4
                enabled: root.audioMode === "manual"
                Layout.topMargin: 15; Layout.bottomMargin: 15
                
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: "2. COMPRESSÃO & LIMITER"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                    Text { text: "Controle a dinâmica sonora e o volume final."; color: Theme.deskTextDim; font.pixelSize: 12 }
                }
                    
                    // Threshold
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Threshold"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Nível de atuação."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: compSld; Layout.fillWidth: true; from: 0; to: -40; value: root.compressorThreshold
                            onMoved: root.compressorThreshold = value
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: compSld.visualPosition * parent.width; color: Theme.accentRed; radius: 2 } }
                            handle: Rectangle { x: compSld.leftPadding + compSld.visualPosition * (compSld.availableWidth - width); y: compSld.topPadding + compSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: root.compressorThreshold.toFixed(1) + " dB"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }

                    // Ratio
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Compresson Ratio"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Intensidade da compressão."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: ratioSld; Layout.fillWidth: true; from: 1; to: 20; value: root.compressorRatio
                            onMoved: root.compressorRatio = value
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: ratioSld.visualPosition * parent.width; color: Theme.accentRed; radius: 2 } }
                            handle: Rectangle { x: ratioSld.leftPadding + ratioSld.visualPosition * (ratioSld.availableWidth - width); y: ratioSld.topPadding + ratioSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: root.compressorRatio.toFixed(1) + ":1"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }
                    
                    // Makeup Gain
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Makeup Gain"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Compensação de volume."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: pSld; Layout.fillWidth: true; from: 0; to: 20; value: root.audioPreamp
                            onMoved: { root.audioPreamp = value; if(Backend) Backend.setPreamp(value) }
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: pSld.visualPosition * parent.width; color: Theme.deskText; radius: 2 } }
                            handle: Rectangle { x: pSld.leftPadding + pSld.visualPosition * (pSld.availableWidth - width); y: pSld.topPadding + pSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: "+" + root.audioPreamp.toFixed(1) + " dB"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }
                }

            // 4. STEREO & SPATIALIZER
            ColumnLayout {
                id: stereoCol
                Layout.fillWidth: true
                spacing: 12
                opacity: root.audioMode === "manual" ? 1.0 : 0.4
                enabled: root.audioMode === "manual"
                Layout.topMargin: 15; Layout.bottomMargin: 15
                
                    Text { text: "3. LARGURA ESTÉREO & AMBIÊNCIA"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                    
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Stereo Width"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Expansão do palco sonoro."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: widthSld; Layout.fillWidth: true; from: 0; to: 2; value: root.spatialWidth
                            onMoved: root.spatialWidth = value
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: widthSld.visualPosition * parent.width; color: Theme.nextUp; radius: 2 } }
                            handle: Rectangle { x: widthSld.leftPadding + widthSld.visualPosition * (widthSld.availableWidth - width); y: widthSld.topPadding + widthSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: (root.spatialWidth * 100).toFixed(0) + "%"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }

                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Room Size"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Tamanho da sala/reverberação."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: roomSld; Layout.fillWidth: true; from: 0; to: 1; value: root.spatialRoom
                            onMoved: root.spatialRoom = value
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: roomSld.visualPosition * parent.width; color: Theme.nextUp; radius: 2 } }
                            handle: Rectangle { x: roomSld.leftPadding + roomSld.visualPosition * (roomSld.availableWidth - width); y: roomSld.topPadding + roomSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: (root.spatialRoom * 100).toFixed(0) + "%"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }

                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Wet Mix"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Nível de efeito aplicado."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: wetSld; Layout.fillWidth: true; from: 0; to: 1; value: root.spatialWetMix
                            onMoved: root.spatialWetMix = value
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: wetSld.visualPosition * parent.width; color: Theme.nextUp; radius: 2 } }
                            handle: Rectangle { x: wetSld.leftPadding + wetSld.visualPosition * (wetSld.availableWidth - width); y: wetSld.topPadding + wetSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: (root.spatialWetMix * 100).toFixed(0) + "%"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }
                }

            // 5. FERRAMENTAS ESPECIAIS
            ColumnLayout {
                id: macroCol
                Layout.fillWidth: true
                spacing: 12
                opacity: root.audioMode === "manual" ? 1.0 : 0.4
                enabled: root.audioMode === "manual"
                Layout.topMargin: 15; Layout.bottomMargin: 20
                
                    Text { text: "4. FERRAMENTAS ESPECIAIS (MACROS)"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                    
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Harmonic Enhancer"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Brilho e presença em agudos."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: enhSld; Layout.fillWidth: true; from: 0; to: 15; value: root.enhancerLevel
                            onMoved: { root.enhancerLevel = value; if(Backend) Backend.setEnhancer(value) }
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: enhSld.visualPosition * parent.width; color: Theme.deskText; radius: 2 } }
                            handle: Rectangle { x: enhSld.leftPadding + enhSld.visualPosition * (enhSld.availableWidth - width); y: enhSld.topPadding + enhSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: (root.enhancerLevel).toFixed(1); color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }

                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "De-Esser (Corte Sibilância)"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Redução de chiados nas vozes."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Slider { 
                            id: dssSld; Layout.fillWidth: true; from: 0; to: 15; value: root.desserLevel
                            onMoved: { root.desserLevel = value; if(Backend) Backend.setDesser(value) }
                            background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: dssSld.visualPosition * parent.width; color: Theme.deskText; radius: 2 } }
                            handle: Rectangle { x: dssSld.leftPadding + dssSld.visualPosition * (dssSld.availableWidth - width); y: dssSld.topPadding + dssSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                        }
                        Text { text: (root.desserLevel).toFixed(1); color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 45; horizontalAlignment: Text.AlignRight }
                    }
                    
                    RowLayout {
                        Layout.fillWidth: true; spacing: 15
                        ColumnLayout {
                            Layout.preferredWidth: 150; spacing: 2
                            Text { text: "Low-Cut (80Hz)"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: "Corte de frequências sub-graves."; color: Theme.deskTextDim; font.pixelSize: 11 }
                        }
                        Item { Layout.fillWidth: true }
                        Switch { 
                            id: lcSwitch; checked: root.lowCutEnabled
                            onToggled: { root.lowCutEnabled = checked; if(Backend) Backend.setLowCut(checked) }
                            indicator: Rectangle {
                                implicitWidth: 32; implicitHeight: 18; x: lcSwitch.leftPadding; y: parent.height / 2 - height / 2; radius: 9; color: lcSwitch.checked ? Theme.nextUp : Theme.deskBase
                                border.color: lcSwitch.checked ? Theme.nextUp : Theme.deskBorder
                                Rectangle { x: lcSwitch.checked ? parent.width - width - 2 : 2; y: 2; width: 14; height: 14; radius: 7; color: Theme.deskText; Behavior on x { NumberAnimation { duration: 100 } } }
                            }
                        }
                    }
                }
            
            // 6. TRANSIÇÕES SUAVES (v25.0)
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 12
                Layout.topMargin: 15; Layout.bottomMargin: 20
                
                Text { 
                    text: "Transições Suaves (Precision Fading v37)"; 
                    color: Theme.deskText; 
                    font.bold: true; 
                    font.pixelSize: 13 
                }
                
                // Fade-In
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "Fade-In (Início)"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                        Item { Layout.fillWidth: true }
                        Text { 
                            text: root.fadeInDuration > 0 ? root.fadeInDuration.toFixed(1) + "s" : "Desativado"
                            color: root.fadeInDuration > 0 ? "#33ff33" : Theme.deskTextDim; font.bold: true; font.pixelSize: 11 
                        }
                    }
                    Slider {
                        id: fadeInSld; Layout.fillWidth: true; from: 0; to: 10; stepSize: 0.5; value: root.fadeInDuration
                        onMoved: root.fadeInDuration = value
                        background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: fadeInSld.visualPosition * parent.width; color: "#22aa22"; radius: 2 } }
                        handle: Rectangle { x: fadeInSld.leftPadding + fadeInSld.visualPosition * (fadeInSld.availableWidth - width); y: fadeInSld.topPadding + fadeInSld.availableHeight / 2 - height / 2; width: 14; height: 14; radius: 7; color: "white"; border.color: "#22aa22"; border.width: 2 }
                    }
                }

                // Fade-Out
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "Fade-Out (Final)"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                        Item { Layout.fillWidth: true }
                        Text { 
                            text: root.fadeOutDuration > 0 ? root.fadeOutDuration.toFixed(1) + "s" : "Desativado"
                            color: root.fadeOutDuration > 0 ? "#ffcc00" : Theme.deskTextDim; font.bold: true; font.pixelSize: 11 
                        }
                    }
                    Slider {
                        id: fadeOutSld; Layout.fillWidth: true; from: 0; to: 10; stepSize: 0.5; value: root.fadeOutDuration
                        onMoved: root.fadeOutDuration = value
                        background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: fadeOutSld.visualPosition * parent.width; color: "#cc9900"; radius: 2 } }
                        handle: Rectangle { x: fadeOutSld.leftPadding + fadeOutSld.visualPosition * (fadeOutSld.availableWidth - width); y: fadeOutSld.topPadding + fadeOutSld.availableHeight / 2 - height / 2; width: 14; height: 14; radius: 7; color: "white"; border.color: "#cc9900"; border.width: 2 }
                    }
                }

                Text {
                    text: "💡 Curva de ganho quadrática para transições naturais ao ouvido humano."
                    color: Theme.deskTextDim; font.pixelSize: 11; font.italic: true
                }
            }
            
            Item { height: 20 } // Spacer final
        }
    }
}
