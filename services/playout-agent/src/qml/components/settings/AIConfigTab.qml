/*
🎨 DESIGN: PRO-BROADCAST ALIGNMENT (V4.3 - FINAL STABILITY)
- Corrigido: Substituído Theme.accentCyan (inexistente) por Theme.nextUp.
- Corrigido: Sincronização de sinais usando nomes de argumentos explícitos.
- Validado: Sem wrappers 'function(v)' para evitar undefined em propriedades.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Flickable {
    id: aiConfigTab
    clip: true
    contentWidth: width
    contentHeight: mainLayout.height + 60
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { 
        policy: ScrollBar.AlwaysOn 
    }
    
    // Propriedades herdadas/sincronizadas
    property bool aiEnabled: true
    property bool announcerEnabled: true
    property int announcerFrequency: 3
    property real aiSpeechSpeed: 1.0
    property real aiSpeechPitch: 1.0
    
    // Regionalismo
    property string weatherCity: "São Paulo"
    property string userState: "SP"
    
    // Granular AI Settings
    property string songsVoice: "locutor1"
    property real songsSpeed: 0.0
    property real songsPitch: 0.0
    property string weatherVoice: "locutor1"
    property real weatherSpeed: 0.0
    property real weatherPitch: 0.0
    property string newsVoice: "locutor1"
    property real newsSpeed: 0.0
    property real newsPitch: 0.0
    property string whatsappVoice: "locutor1"
    property real whatsappSpeed: 0.0
    property real whatsappPitch: 0.0
    property string historyVoice: "locutor1"
    property real historySpeed: 0.0
    property real historyPitch: 0.0
    
    property bool whatsappEnabled: true
    property bool whatsappAutoRead: true
    
    property var voicesList: Backend ? Backend.getAiVoices() : []

    ColumnLayout {
        id: mainLayout
        width: parent.width - 40
        x: 20
        spacing: 25
        anchors.topMargin: 20
        
        // --- HEADER PRINCIPAL ---
        ColumnLayout {
            spacing: 8
            Layout.fillWidth: true
            Text { 
                text: "CONFIGURAÇÕES DE RÁDIO IA"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 18
                Layout.alignment: Qt.AlignHCenter 
            }
            Text { 
                text: "Controle granular de vozes, ritmos e tons por módulo."
                color: Theme.deskTextDim
                font.pixelSize: 11
                Layout.alignment: Qt.AlignHCenter 
            }
        }

        // 0. MODO GLOBAL
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 12
            Text { 
                text: "MODO DE OPERAÇÃO IA"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 11 
            }
            RowLayout {
                spacing: 12
                Rectangle {
                    Layout.preferredWidth: 160
                    height: 32
                    radius: 4
                    color: aiConfigTab.aiEnabled ? Theme.nextUp : Theme.deskBase
                    border.color: aiConfigTab.aiEnabled ? Qt.lighter(Theme.nextUp, 1.2) : Theme.deskBorder
                    Text { 
                        anchors.centerIn: parent
                        text: "PROCESSADOR ATIVO"
                        color: Theme.deskText
                        font.bold: true
                        font.pixelSize: 12 
                    }
                    MouseArea { 
                        anchors.fill: parent
                        onClicked: aiConfigTab.aiEnabled = true 
                    }
                }
                Rectangle {
                    Layout.preferredWidth: 160
                    height: 32
                    radius: 4
                    color: !aiConfigTab.aiEnabled ? Theme.info : Theme.deskBase
                    border.color: !aiConfigTab.aiEnabled ? Qt.lighter(Theme.info, 1.2) : Theme.deskBorder
                    Text { 
                        anchors.centerIn: parent
                        text: "STANDBY (OFF)"
                        color: Theme.deskText
                        font.bold: true
                        font.pixelSize: 12 
                    }
                    MouseArea { 
                        anchors.fill: parent
                        onClicked: aiConfigTab.aiEnabled = false 
                    }
                }
            }
            Text { 
                text: aiConfigTab.aiEnabled ? "O motor está processando vozes conforme configurações abaixo." : "O motor de IA está em standby."
                color: Theme.deskTextDim
                font.pixelSize: 12 
            }
        }

        Rectangle { 
            Layout.fillWidth: true
            height: 1
            color: Theme.deskBorder 
        }

        // Módulos (Opacity control)
        ColumnLayout {
            id: modulesCol
            Layout.fillWidth: true
            spacing: 30
            opacity: aiConfigTab.aiEnabled ? 1.0 : 0.4
            enabled: aiConfigTab.aiEnabled
            Behavior on opacity { 
                NumberAnimation { duration: 250 } 
            }

            // 1. LOCUTOR DE MÚSICAS
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 15
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { 
                        spacing: 2
                        Text { 
                            text: "1. LOCUTOR DE MÚSICAS"
                            color: Theme.deskText
                            font.bold: true
                            font.pixelSize: 11 
                        }
                        Text { 
                            text: "Locução automática entre faixas."
                            color: Theme.deskTextDim
                            font.pixelSize: 12 
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Switch { 
                        id: annSwitch
                        checked: aiConfigTab.announcerEnabled
                        onToggled: aiConfigTab.announcerEnabled = checked 
                        indicator: Rectangle { 
                            implicitWidth: 32
                            implicitHeight: 18
                            radius: 9
                            color: annSwitch.checked ? Theme.nextUp : Theme.deskBase
                            Rectangle { 
                                x: annSwitch.checked ? 16 : 2
                                y: 2
                                width: 14
                                height: 14
                                radius: 7
                                color: Theme.deskText 
                            } 
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    visible: aiConfigTab.announcerEnabled
                    VoiceSettingsBlock { 
                        title: "Voz do Locutor"
                        voicesModel: aiConfigTab.voicesList
                        voiceValue: aiConfigTab.songsVoice
                        speedValue: aiConfigTab.songsSpeed
                        pitchValue: aiConfigTab.songsPitch === 0 ? aiConfigTab.aiSpeechPitch : aiConfigTab.songsPitch
                        accentColor: Theme.nextUp
                        onVoiceChanged: function(v) { aiConfigTab.songsVoice = v }
                        onSpeedChanged: function(s) { aiConfigTab.songsSpeed = s }
                        onPitchChanged: function(p) { aiConfigTab.songsPitch = p }
                        onTestClicked: function(v, s, p) { if(Backend) Backend.testVoice(v, s, p) }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 15
                        ColumnLayout { 
                            Layout.preferredWidth: 150
                            spacing: 2
                            Text { 
                                text: "Frequência"
                                color: Theme.deskTextDim
                                font.pixelSize: 11
                                font.bold: true 
                            }
                            Text { 
                                text: "Intervalo de músicas."
                                color: Theme.deskTextDim
                                font.pixelSize: 11 
                            }
                        }
                        Slider { 
                            id: freqSld
                            Layout.fillWidth: true
                            from: 1
                            to: 10
                            stepSize: 1
                            value: aiConfigTab.announcerFrequency
                            onMoved: aiConfigTab.announcerFrequency = value
                            background: Rectangle { 
                                height: 4
                                width: parent.width
                                anchors.verticalCenter: parent.verticalCenter
                                color: Theme.deskBase
                                radius: 2
                                Rectangle { 
                                    height: parent.height
                                    width: freqSld.visualPosition * parent.width
                                    color: Theme.nextUp
                                    radius: 2 
                                } 
                            }
                            handle: Rectangle { 
                                x: freqSld.leftPadding + freqSld.visualPosition * (freqSld.availableWidth - width)
                                y: freqSld.topPadding + freqSld.availableHeight / 2 - height / 2
                                width: 10
                                height: 10
                                radius: 5
                                color: Theme.deskText 
                            }
                        }
                        Text { 
                            text: "A cada " + aiConfigTab.announcerFrequency + " msc"
                            color: Theme.nextUp
                            font.pixelSize: 11
                            font.bold: true
                            Layout.preferredWidth: 60
                            horizontalAlignment: Text.AlignRight 
                        }
                    }
                }
            }

            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder
                visible: aiConfigTab.announcerEnabled 
            }

            // 2. PREVISÃO DO TEMPO
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 15
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { 
                        spacing: 2
                        Text { 
                            text: "2. PREVISÃO DO TEMPO"
                            color: Theme.deskText
                            font.bold: true
                            font.pixelSize: 11 
                        }
                        Text { 
                            text: "Informações meteorológicas locais."
                            color: Theme.deskTextDim
                            font.pixelSize: 12 
                        }
                    }
                }
                VoiceSettingsBlock { 
                    title: "Voz do Clima"
                    voicesModel: aiConfigTab.voicesList
                    voiceValue: aiConfigTab.weatherVoice
                    speedValue: aiConfigTab.weatherSpeed
                    pitchValue: aiConfigTab.weatherPitch === 0 ? aiConfigTab.aiSpeechPitch : aiConfigTab.weatherPitch
                    accentColor: Theme.nextUp
                    onVoiceChanged: function(v) { aiConfigTab.weatherVoice = v }
                    onSpeedChanged: function(s) { aiConfigTab.weatherSpeed = s }
                    onPitchChanged: function(p) { aiConfigTab.weatherPitch = p }
                    onTestClicked: function(v, s, p) { if(Backend) Backend.testVoice(v, s, p) }
                }
            }

            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder 
            }

            // 3. HORA DA NOTÍCIA
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 15
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { 
                        spacing: 2
                        Text { 
                            text: "3. HORA DA NOTÍCIA"
                            color: Theme.deskText
                            font.bold: true
                            font.pixelSize: 11 
                        }
                        Text { 
                            text: "Boletins informativos periódicos."
                            color: Theme.deskTextDim
                            font.pixelSize: 12 
                        }
                    }
                }
                VoiceSettingsBlock { 
                    title: "Voz das Notícias"
                    voicesModel: aiConfigTab.voicesList
                    voiceValue: aiConfigTab.newsVoice
                    speedValue: aiConfigTab.newsSpeed
                    pitchValue: aiConfigTab.newsPitch === 0 ? aiConfigTab.aiSpeechPitch : aiConfigTab.newsPitch
                    accentColor: Theme.deskText
                    onVoiceChanged: function(v) { aiConfigTab.newsVoice = v }
                    onSpeedChanged: function(s) { aiConfigTab.newsSpeed = s }
                    onPitchChanged: function(p) { aiConfigTab.newsPitch = p }
                    onTestClicked: function(v, s, p) { if(Backend) Backend.testVoice(v, s, p) }
                }
            }

            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder 
            }

            // 4. FATOS HISTÓRICOS
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 15
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout { 
                        spacing: 2
                        Text { 
                            text: "4. FATOS HISTÓRICOS"
                            color: Theme.deskText
                            font.bold: true
                            font.pixelSize: 11 
                        }
                        Text { 
                            text: "Curiosidades diárias na programação."
                            color: Theme.deskTextDim
                            font.pixelSize: 12 
                        }
                    }
                    Item { Layout.fillWidth: true }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    
                    VoiceSettingsBlock { 
                        title: "Voz do Histórico"
                        voicesModel: aiConfigTab.voicesList
                        voiceValue: aiConfigTab.historyVoice
                        speedValue: aiConfigTab.historySpeed
                        pitchValue: aiConfigTab.historyPitch === 0 ? aiConfigTab.aiSpeechPitch : aiConfigTab.historyPitch
                        accentColor: Theme.nextUp
                        onVoiceChanged: function(v) { aiConfigTab.historyVoice = v }
                        onSpeedChanged: function(s) { aiConfigTab.historySpeed = s }
                        onPitchChanged: function(p) { aiConfigTab.historyPitch = p }
                        onTestClicked: function(v, s, p) { if(Backend) Backend.testVoice(v, s, p) }
                    }

                    Rectangle {
                        Layout.preferredWidth: 200
                        Layout.alignment: Qt.AlignRight
                        height: 32
                        radius: 4
                        color: Theme.deskBase
                        border.color: Theme.deskBorder
                        Text { 
                            anchors.centerIn: parent
                            text: "OUVIR FATO HISTÓRICO"
                            color: Theme.deskText
                            font.pixelSize: 12
                            font.bold: true 
                        }
                        MouseArea { 
                            anchors.fill: parent
                            onClicked: if(Backend) Backend.playHistoryFact() 
                        }
                    }
                }
            }
            
            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder 
            }

            // AJUSTE GLOBAL
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 15
                Text { 
                    text: "AJUSTE MESTRE DA RÁDIO IA"
                    color: Theme.deskText
                    font.bold: true
                    font.pixelSize: 11 
                }

                // Velocidade Mestre
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout { 
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { 
                            text: "Fator de Leitura"
                            color: Theme.deskTextDim
                            font.pixelSize: 11
                            font.bold: true 
                        }
                        Text { 
                            text: "Compasso global da rádio."
                            color: Theme.deskTextDim
                            font.pixelSize: 11 
                        }
                    }
                    Slider { 
                        id: globalSpeedSld
                        Layout.fillWidth: true
                        from: 0.5
                        to: 2.0
                        stepSize: 0.1
                        value: aiConfigTab.aiSpeechSpeed
                        onMoved: aiConfigTab.aiSpeechSpeed = value
                        background: Rectangle { 
                            height: 4
                            width: parent.width
                            anchors.verticalCenter: parent.verticalCenter
                            color: Theme.deskBase
                            radius: 2
                            Rectangle { 
                                height: parent.height
                                width: globalSpeedSld.visualPosition * parent.width
                                color: Theme.info
                                radius: 2 
                            } 
                        }
                        handle: Rectangle { 
                            x: globalSpeedSld.leftPadding + globalSpeedSld.visualPosition * (globalSpeedSld.availableWidth - width)
                            y: globalSpeedSld.topPadding + globalSpeedSld.availableHeight / 2 - height / 2
                            width: 10
                            height: 10
                            radius: 5
                            color: Theme.deskText 
                        } 
                    }
                    Text { 
                        text: aiConfigTab.aiSpeechSpeed.toFixed(1) + "x"
                        color: Theme.info
                        font.pixelSize: 11
                        font.bold: true
                        Layout.preferredWidth: 60
                        horizontalAlignment: Text.AlignRight 
                    }
                }

                // Tom Mestre (Pitch Global)
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout { 
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { 
                            text: "Tom Dominante"
                            color: Theme.deskTextDim
                            font.pixelSize: 11
                            font.bold: true 
                        }
                        Text { 
                            text: "Brilho e corpo das vozes."
                            color: Theme.deskTextDim
                            font.pixelSize: 11 
                        }
                    }
                    Slider { 
                        id: globalPitchSld
                        Layout.fillWidth: true
                        from: 0.8
                        to: 1.2
                        stepSize: 0.05
                        value: aiConfigTab.aiSpeechPitch
                        onMoved: aiConfigTab.aiSpeechPitch = value
                        background: Rectangle { 
                            height: 4
                            width: parent.width
                            anchors.verticalCenter: parent.verticalCenter
                            color: Theme.deskBase
                            radius: 2
                            Rectangle { 
                                height: parent.height
                                width: globalPitchSld.visualPosition * parent.width
                                color: Theme.deskText
                                radius: 2 
                            } 
                        }
                        handle: Rectangle { 
                            x: globalPitchSld.leftPadding + globalPitchSld.visualPosition * (globalPitchSld.availableWidth - width)
                            y: globalPitchSld.topPadding + globalPitchSld.availableHeight / 2 - height / 2
                            width: 10
                            height: 10
                            radius: 5
                            color: Theme.deskText 
                        } 
                    }
                    Text { 
                        text: aiConfigTab.aiSpeechPitch < 1.0 ? "Grave" : (aiConfigTab.aiSpeechPitch > 1.0 ? "Agudo" : "Natural")
                        color: Theme.deskText
                        font.pixelSize: 11
                        font.bold: true
                        Layout.preferredWidth: 60
                        horizontalAlignment: Text.AlignRight 
                    }
                }
            }
        }
    }
}
