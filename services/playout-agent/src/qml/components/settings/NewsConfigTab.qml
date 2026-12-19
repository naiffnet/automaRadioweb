import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Flickable {
    id: newsConfigTab
    clip: true
    contentWidth: width
    contentHeight: mainLayout.height + 60
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { 
        policy: ScrollBar.AlwaysOn 
    }
    
    // Propriedades para sincronização
    property bool newsEnabled: true
    property string newsSource: "g1"
    property int newsMax: 5
    property int newsCacheInterval: 6
    property var newsCategories: ["geral", "politica", "economia", "esportes", "tecnologia", "entretenimento", "internacional", "ciencia", "natureza", "educacao", "turismo", "loterias", "curiosidades", "jogos_do_dia", "gov", "agronegocio", "previsao_do_tempo"]
    
    property bool showNewsTab: true
    
    property bool newsAudioEnabled: false
    property int newsAudioMaxDuration: 300
    
    property int historyChance: 20
    
    property bool weatherEnabled: true
    property string weatherCity: "São Paulo"
    property string userState: "PR"
    property string newsTeams: ""   // times da rádio, separados por vírgula

    // Helper functions for categories
    function toggleCategory(cat) {
        let cats = [...newsCategories];
        let idx = cats.indexOf(cat);
        if (idx >= 0) {
            cats.splice(idx, 1);
        } else {
            cats.push(cat);
        }
        newsCategories = cats;
    }

    function isCategoryActive(cat) {
        return newsCategories.indexOf(cat) >= 0;
    }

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
                text: "CONFIGURACOES DE NOTICIAS"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 18
                Layout.alignment: Qt.AlignHCenter
            }
            Text {
                text: "Gerencie fontes, categorias e boletins de audio externos."
                color: Theme.deskTextDim
                font.pixelSize: 11
                Layout.alignment: Qt.AlignHCenter
            }
        }

        // --- PORTAL PERSONALIZADO: TIMES DA RÁDIO ---
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            Text { text: "TIMES DA RÁDIO"; color: Theme.deskText; font.bold: true; font.pixelSize: 13 }
            Text {
                text: "Separe por vírgula (ex.: Grêmio, Internacional). As notícias da cidade cadastrada e destes times aparecem nas seções \"Minha Cidade\" e \"Meus Times\"."
                color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true
            }
            TextField {
                Layout.fillWidth: true; Layout.preferredHeight: 34
                text: newsConfigTab.newsTeams
                placeholderText: "Grêmio, Internacional"
                onEditingFinished: newsConfigTab.newsTeams = text.trim()
            }
        }

        // --- ABA DE NOTÍCIAS (INTERFACE) ---
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 8
            
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    spacing: 2
                    Text { text: "ABA DE NOTÍCIAS (INTERFACE)"; color: Theme.nextUp; font.bold: true; font.pixelSize: 11 }
                    Text { text: "Exibir a aba de notícias no painel central do Playout."; color: Theme.deskTextDim; font.pixelSize: 12 }
                }
                Item { Layout.fillWidth: true }
                Switch { 
                    id: showNewsTabSwitch
                    checked: newsConfigTab.showNewsTab
                    onToggled: newsConfigTab.showNewsTab = checked
                    indicator: Rectangle {
                        implicitWidth: 32; implicitHeight: 18; radius: 9
                        color: showNewsTabSwitch.checked ? Theme.success : Theme.deskBase
                        Rectangle { x: showNewsTabSwitch.checked ? 16 : 2; y: 2; width: 14; height: 14; radius: 7; color: Theme.deskText }
                    }
                }
            }
            
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }
        }

        // 1. NOTICIAS EM TEXTO (RSS)
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 15
            
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    spacing: 2
                    Text { text: "1. NOTICIAS EM TEXTO (RSS)"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                    Text { text: "Fontes de manchetes para o locutor IA."; color: Theme.deskTextDim; font.pixelSize: 12 }
                }
                Item { Layout.fillWidth: true }
                Switch { 
                    id: newsTextSwitch
                    checked: newsConfigTab.newsEnabled
                    onToggled: newsConfigTab.newsEnabled = checked
                    indicator: Rectangle {
                        implicitWidth: 32; implicitHeight: 18; radius: 9
                        color: newsTextSwitch.checked ? Theme.info : Theme.deskBase
                        Rectangle { x: newsTextSwitch.checked ? 16 : 2; y: 2; width: 14; height: 14; radius: 7; color: Theme.deskText }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 12
                visible: newsConfigTab.newsEnabled
                opacity: newsConfigTab.newsEnabled ? 1.0 : 0.4
                enabled: newsConfigTab.newsEnabled

                // Fonte
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout {
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { text: "Agencia Principal"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                        Text { text: "Fonte de conteúdo prioritária."; color: Theme.deskTextDim; font.pixelSize: 11 }
                    }
                    ComboBox {
                        id: newsSourceCombo
                        Layout.fillWidth: true
                        Layout.preferredHeight: 28
                        model: [
                            { text: "G1 - Noticias Brasil", value: "g1" }, 
                            { text: "CNN Brasil - News", value: "cnn" }, 
                            { text: "UOL Noticias", value: "uol" },
                            { text: "Brasil 61 (Agencia do Radio)", value: "brasil61" },
                            { text: "Gazeta Esportiva", value: "gazeta" },
                            { text: "Google News", value: "google" }
                        ]
                        textRole: "text"
                        currentIndex: {
                            for(var i=0; i<model.length; i++) {
                                if(model[i].value === newsSource) return i;
                            }
                            return 0;
                        }
                        onActivated: newsConfigTab.newsSource = model[currentIndex].value
                        
                        delegate: ItemDelegate {
                            width: newsSourceCombo.width
                            contentItem: Text { 
                                text: modelData.text
                                color: Theme.deskText
                                font.pixelSize: 11
                                verticalAlignment: Text.AlignVCenter 
                            }
                            background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
                        }
                        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                        contentItem: Text { 
                            text: newsSourceCombo.displayText
                            color: Theme.deskText
                            font.pixelSize: 11
                            verticalAlignment: Text.AlignVCenter
                            leftPadding: 10 
                        }
                        popup: Popup {
                            y: newsSourceCombo.height
                            width: newsSourceCombo.width
                            implicitHeight: contentItem.implicitHeight
                            padding: 1
                            contentItem: ListView {
                                clip: true
                                implicitHeight: contentHeight
                                model: newsSourceCombo.popup.visible ? newsSourceCombo.delegateModel : null
                                currentIndex: newsSourceCombo.highlightedIndex
                                ScrollIndicator.vertical: ScrollIndicator { }
                            }
                            background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                        }
                    }
                }

                // Categorias
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Layout.topMargin: 5
                    Text { text: "Categorias Habilitadas"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                    
                    Flow {
                        Layout.fillWidth: true
                        spacing: 10
                        
                        Repeater {
                            model: [
                                { key: "geral", label: "Geral" },
                                { key: "politica", label: "Politica" },
                                { key: "economia", label: "Economia" },
                                { key: "esportes", label: "Esportes" },
                                { key: "tecnologia", label: "Tecnologia" },
                                { key: "entretenimento", label: "Entretenimento" },
                                { key: "internacional", label: "Mundo" },
                                { key: "ciencia", label: "Ciência" },
                                { key: "natureza", label: "Natureza" },
                                { key: "educacao", label: "Educação" },
                                { key: "turismo", label: "Turismo" },
                                { key: "loterias", label: "Loterias" },
                                { key: "curiosidades", label: "Curiosidades" },
                                { key: "jogos_do_dia", label: "⚽ Jogos do Dia" },
                                { key: "gov", label: "🏛️ .GOV" },
                                { key: "agronegocio", label: "Agronegócio" },
                                { key: "previsao_do_tempo", label: "⛅ Previsão do Tempo" }
                            ]
                            
                            Rectangle {
                                width: catLabel.implicitWidth + 30
                                height: 26
                                radius: 13
                                color: newsConfigTab.isCategoryActive(modelData.key) ? Theme.info : Theme.deskBase
                                border.color: newsConfigTab.isCategoryActive(modelData.key) ? Qt.lighter(Theme.info, 1.2) : Theme.deskBorder
                                
                                Text {
                                    id: catLabel
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: newsConfigTab.isCategoryActive(modelData.key) ? Theme.deskText : Theme.deskTextDim
                                    font.pixelSize: 12
                                    font.bold: newsConfigTab.isCategoryActive(modelData.key)
                                }
                                
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: newsConfigTab.toggleCategory(modelData.key)
                                }
                            }
                        }
                    }
                }

                // Intervalo de Cache
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout {
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { text: "Intervalo de Cache"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                        Text { text: "Frequencia de busca."; color: Theme.deskTextDim; font.pixelSize: 11 }
                    }
                    Slider { 
                        id: cacheSld; Layout.fillWidth: true; from: 1; to: 12; stepSize: 1; value: newsConfigTab.newsCacheInterval
                        onMoved: newsConfigTab.newsCacheInterval = value
                        background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: cacheSld.visualPosition * parent.width; color: Theme.info; radius: 2 } }
                        handle: Rectangle { x: cacheSld.leftPadding + cacheSld.visualPosition * (cacheSld.availableWidth - width); y: cacheSld.topPadding + cacheSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                    }
                    Text { text: newsConfigTab.newsCacheInterval + "h"; color: Theme.info; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                }

                // Botão Atualizar
                Button {
                    text: "ATUALIZAR CACHE AGORA"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32
                    background: Rectangle {
                        color: Theme.deskBase
                        border.color: Theme.info
                        radius: 4
                    }
                    contentItem: Text {
                        text: parent.text
                        color: Theme.info
                        font.bold: true
                        font.pixelSize: 12
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: if (Backend) Backend.updateNewsCache()
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }

        // 2. BOLETIM DE AUDIO (EXTERNO)
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 15
            
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    spacing: 2
                    Text { text: "2. BOLETIM DE AUDIO (EXTERNO)"; color: Theme.deskText; font.bold: true; font.pixelSize: 11 }
                    Text { text: "Baixar e tocar boletins prontos (MP3)."; color: Theme.deskTextDim; font.pixelSize: 12 }
                }
                Item { Layout.fillWidth: true }
                Switch { 
                    id: newsAudioSwitch
                    checked: newsConfigTab.newsAudioEnabled
                    onToggled: newsConfigTab.newsAudioEnabled = checked
                    indicator: Rectangle {
                        implicitWidth: 32; implicitHeight: 18; radius: 9
                        color: newsAudioSwitch.checked ? Theme.accentGreen : Theme.deskBase
                        Rectangle { x: newsAudioSwitch.checked ? 16 : 2; y: 2; width: 14; height: 14; radius: 7; color: Theme.deskText }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 12
                visible: newsConfigTab.newsAudioEnabled
                
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout {
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { text: "Limite de Duracao"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                        Text { text: "Descartar audios longos."; color: Theme.deskTextDim; font.pixelSize: 11 }
                    }
                    Slider { 
                        id: durSld; Layout.fillWidth: true; from: 60; to: 600; stepSize: 30; value: newsConfigTab.newsAudioMaxDuration
                        onMoved: newsConfigTab.newsAudioMaxDuration = value
                        background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: durSld.visualPosition * parent.width; color: Theme.accentGreen; radius: 2 } }
                        handle: Rectangle { x: durSld.leftPadding + durSld.visualPosition * (durSld.availableWidth - width); y: durSld.topPadding + durSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                    }
                    Text { text: Math.floor(newsConfigTab.newsAudioMaxDuration / 60) + " min"; color: Theme.accentGreen; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout {
                        Layout.preferredWidth: 150
                        spacing: 2
                        Text { text: "Fatos Historicos"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                        Text { text: "Chance de insercao curiosa."; color: Theme.deskTextDim; font.pixelSize: 11 }
                    }
                    Slider { 
                        id: hSld; Layout.fillWidth: true; from: 0; to: 100; stepSize: 5; value: newsConfigTab.historyChance
                        onMoved: newsConfigTab.historyChance = value
                        background: Rectangle { height: 4; width: parent.width; anchors.verticalCenter: parent.verticalCenter; color: Theme.deskBase; radius: 2; Rectangle { height: parent.height; width: hSld.visualPosition * parent.width; color: Theme.deskText; radius: 2 } }
                        handle: Rectangle { x: hSld.leftPadding + hSld.visualPosition * (hSld.availableWidth - width); y: hSld.topPadding + hSld.availableHeight / 2 - height / 2; width: 10; height: 10; radius: 5; color: Theme.deskText }
                    }
                    Text { text: newsConfigTab.historyChance + "%"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                }

                Text {
                    text: "Audios sao salvos em: data/audionoticias/"
                    color: Theme.deskTextDim
                    font.pixelSize: 11
                    font.italic: true
                }
            }
        }
        
        Item { height: 20 }
    }
}
