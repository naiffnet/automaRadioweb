import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Item {
    id: root
    readonly property var s: (Backend && Backend.settings) ? Backend.settings : ({})
    property var mics: Backend ? Backend.getMicConfig() : []
    property var inputs: Backend ? Backend.getInputDeviceNames() : []
    property var levels: []
    property bool speaking: false
    function save(k, v) { if (!Backend) return; var d = {}; d[k] = v; Backend.updateSettings(d) }
    function saveMics(m) { mics = m; save("mics", m) }
    Timer {   // medidores dos microfones (só gasta enquanto a aba está visível)
        interval: 150; repeat: true; running: root.visible && !!Backend
        onTriggered: { root.levels = Backend.getMicLevels(); root.speaking = Backend.isMicSpeaking() }
    }

    component DeskCombo: ComboBox {
        id: dc
        implicitHeight: 32
        contentItem: Text { leftPadding: 10; text: dc.displayText; font.pixelSize: 11; color: Theme.deskText; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
        delegate: ItemDelegate {
            width: dc.width
            contentItem: Text { text: dc.textRole ? (modelData[dc.textRole] || "") : modelData; color: Theme.deskText; font.pixelSize: 11; verticalAlignment: Text.AlignVCenter; leftPadding: 10; elide: Text.ElideRight }
            background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
        }
        popup: Popup {
            y: dc.height; width: dc.width; implicitHeight: Math.min(contentItem.implicitHeight, 260); padding: 1
            contentItem: ListView { clip: true; implicitHeight: contentHeight; model: dc.popup.visible ? dc.delegateModel : null; currentIndex: dc.highlightedIndex }
            background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
        }
    }

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: outputsCol.implicitHeight + 40
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        
        ScrollBar.vertical: ScrollBar { 
            policy: ScrollBar.AsNeeded
            active: true
        }

        ColumnLayout {
            id: outputsCol
            width: parent.width - 40
            x: 20; y: 20
            spacing: 20
            
            Text {
                text: "Configurações de Saída de Áudio"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 14
            }
            
            Text {
                text: "Configure os dispositivos de áudio para a playlist principal e para pré-escuta."
                color: Theme.deskTextDim
                font.pixelSize: 11
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            
            // Separador
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder; Layout.topMargin: 5 }
            
            // --- SAÍDA DA PLAYLIST ---
            ColumnLayout {
                spacing: 10
                Layout.fillWidth: true
                
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "🔊 Saída Principal (Playlist)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                    
                    Button {
                        text: "🔄 Atualizar"
                        flat: true
                        font.pixelSize: 12
                        padding: 5
                        onClicked: if(Backend) Backend.refreshAudioDevices()
                    }
                }
                
                Text { text: "Dispositivo onde o áudio da playlist será reproduzido."; color: Theme.deskTextDim; font.pixelSize: 12 }
                
                ComboBox {
                    id: playlistDeviceCombo; Layout.fillWidth: true; Layout.preferredHeight: 36
                    model: (Backend && typeof Backend !== "undefined") ? Backend.getAudioDevices() : [{"id": "", "name": "Padrão"}]
                    textRole: "name"; valueRole: "id"
                    currentIndex: {
                        if (Backend && typeof Backend !== "undefined") {
                            let saved = Backend.getPlaylistOutputDevice()
                            for (let i = 0; i < model.length; i++) if (model[i].id === saved) return i
                        }
                        return 0
                    }
                    onActivated: if(Backend) Backend.setPlaylistOutputDevice(currentValue)
                    
                    contentItem: Text {
                        leftPadding: 10
                        text: playlistDeviceCombo.displayText
                        font.pixelSize: 11; color: Theme.deskText
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        color: Theme.deskBase
                        border.color: Theme.deskBorder
                        radius: 4
                    }
                    delegate: ItemDelegate {
                        width: playlistDeviceCombo.width
                        contentItem: Text {
                            text: modelData[playlistDeviceCombo.textRole] || ""
                            color: Theme.deskText
                            font.pixelSize: 11
                            verticalAlignment: Text.AlignVCenter
                            leftPadding: 10
                        }
                        background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
                    }
                    popup: Popup {
                        y: playlistDeviceCombo.height; width: playlistDeviceCombo.width
                        implicitHeight: contentItem.implicitHeight
                        padding: 1
                        contentItem: ListView {
                            clip: true; implicitHeight: contentHeight
                            model: playlistDeviceCombo.popup.visible ? playlistDeviceCombo.delegateModel : null
                            currentIndex: playlistDeviceCombo.highlightedIndex
                            ScrollIndicator.vertical: ScrollIndicator { }
                        }
                        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                    }
                }
            }
            
            // Separador
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }
            
            // --- PRÉ-ESCUTA ---
            ColumnLayout {
                spacing: 10; Layout.fillWidth: true
                
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "🎧 Pré-Escuta (Headphones)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                    
                    Button {
                        text: "🔄 Atualizar"
                        flat: true
                        font.pixelSize: 12
                        padding: 5
                        onClicked: if(Backend) Backend.refreshAudioDevices()
                    }
                }
                
                Text { text: "Dispositivo para ouvir faixas antes de colocar no ar."; color: Theme.deskTextDim; font.pixelSize: 12 }
                
                ComboBox {
                    id: prelistenDeviceCombo; Layout.fillWidth: true; Layout.preferredHeight: 36
                    model: (Backend && typeof Backend !== "undefined") ? Backend.getPrelistenDevices() : [{"id": -1, "name": "Padrão"}]
                    textRole: "name"; valueRole: "id"
                    currentIndex: {
                        if (Backend && typeof Backend !== "undefined") {
                            let saved = Backend.getPrelistenDeviceId()
                            for (let i = 0; i < model.length; i++) if (model[i].id === saved) return i
                        }
                        return 0
                    }
                    onActivated: if(Backend) Backend.setPrelistenDevice(currentValue)
                    
                    contentItem: Text {
                        leftPadding: 10
                        text: prelistenDeviceCombo.displayText
                        font.pixelSize: 11; color: Theme.deskText
                        verticalAlignment: Text.AlignVCenter
                    }
                    background: Rectangle {
                        color: Theme.deskBase
                        border.color: Theme.deskBorder
                        radius: 4
                    }
                    delegate: ItemDelegate {
                        width: prelistenDeviceCombo.width
                        contentItem: Text {
                            text: modelData[prelistenDeviceCombo.textRole] || ""
                            color: Theme.deskText
                            font.pixelSize: 11
                            verticalAlignment: Text.AlignVCenter
                            leftPadding: 10
                        }
                        background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
                    }
                    popup: Popup {
                        y: prelistenDeviceCombo.height; width: prelistenDeviceCombo.width
                        implicitHeight: contentItem.implicitHeight
                        padding: 1
                        contentItem: ListView {
                            clip: true; implicitHeight: contentHeight
                            model: prelistenDeviceCombo.popup.visible ? prelistenDeviceCombo.delegateModel : null
                            currentIndex: prelistenDeviceCombo.highlightedIndex
                            ScrollIndicator.vertical: ScrollIndicator { }
                        }
                        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                    }
                }
            }


            // --- PRÉ-ESCUTA 2 + FONE ATIVO ---
            ColumnLayout {
                spacing: 8; Layout.fillWidth: true
                Text { text: "🎧 Pré-Escuta 2"; color: Theme.deskText; font.pixelSize: 12; font.bold: true }
                Text { text: "Segundo fone ou caixa. Escolha na barra da pré-escuta (FONE 1 / FONE 2) onde ela toca."; color: Theme.deskTextDim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                DeskCombo {
                    Layout.fillWidth: true
                    model: Backend ? Backend.getPrelistenDevices() : []
                    textRole: "name"; valueRole: "id"
                    currentIndex: { var v = root.s.prelisten2DeviceId; for (var i = 0; i < model.length; i++) if (model[i].id === v) return i; return 0 }
                    onActivated: root.save("prelisten2DeviceId", currentValue)
                }
                RowLayout {
                    spacing: 6
                    Text { text: "A pré-escuta toca em:"; color: Theme.deskTextDim; font.pixelSize: 12 }
                    Repeater {
                        model: [1, 2]
                        delegate: Rectangle {
                            readonly property bool sel: (root.s.prelistenTarget === 2 ? 2 : 1) === modelData
                            implicitWidth: 70; implicitHeight: 26; radius: 3
                            color: sel ? Theme.nextUp : Theme.deskButton; border.color: sel ? Theme.nextUp : Theme.deskBorder
                            Text { anchors.centerIn: parent; text: "FONE " + modelData; color: parent.sel ? "#FFFFFF" : Theme.deskText; font.pixelSize: 11; font.bold: true }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.save("prelistenTarget", modelData) }
                        }
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }

            // --- MICROFONES ---
            ColumnLayout {
                spacing: 8; Layout.fillWidth: true
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "🎙️ Microfones (entrada)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                    Button { text: "+ Adicionar microfone"; flat: true; font.pixelSize: 12
                             onClicked: { var m = root.mics.slice(); m.push({ name: "", volume: 100, enabled: true }); root.saveMics(m) } }
                }
                Text { text: "Todos os ligados entram juntos quando o LOCUTOR é aberto, saindo na Saída Principal. A música abaixa só enquanto alguém fala."
                       color: Theme.deskTextDim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }

                Repeater {
                    model: root.mics
                    delegate: Rectangle {
                        id: micRow
                        required property var modelData
                        required property int index
                        readonly property int liveIdx: { var n = 0; for (var i = 0; i < index; i++) if (root.mics[i].enabled !== false) n++; return modelData.enabled !== false ? n : -1 }
                        readonly property real level: liveIdx >= 0 && liveIdx < root.levels.length ? root.levels[liveIdx] : -90
                        Layout.fillWidth: true; implicitHeight: 74; radius: 4
                        color: Theme.deskPanelDark; border.color: Theme.deskBorder
                        function upd(k, v) { var m = root.mics.slice(); var o = Object.assign({}, m[index]); o[k] = v; m[index] = o; root.saveMics(m) }
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 8; spacing: 6
                            RowLayout {
                                Layout.fillWidth: true; spacing: 8
                                Text { text: "MIC " + (micRow.index + 1); color: Theme.deskText; font.bold: true; font.pixelSize: 12; Layout.preferredWidth: 44 }
                                DeskCombo {
                                    Layout.fillWidth: true
                                    model: ["Padrão do sistema"].concat(root.inputs)
                                    currentIndex: Math.max(0, model.indexOf(micRow.modelData.name || "Padrão do sistema"))
                                    onActivated: (i) => micRow.upd("name", i === 0 ? "" : model[i])
                                }
                                Switch { checked: micRow.modelData.enabled !== false; onToggled: micRow.upd("enabled", checked) }
                                Text { text: "✕"; color: Theme.deskTextDim; font.pixelSize: 14; visible: root.mics.length > 1
                                       MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                                   onClicked: { var m = root.mics.slice(); m.splice(micRow.index, 1); root.saveMics(m) } } }
                            }
                            RowLayout {
                                Layout.fillWidth: true; spacing: 8
                                Text { text: "Volume"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 44 }
                                Slider { id: mv; Layout.fillWidth: true; from: 0; to: 150; stepSize: 5; value: micRow.modelData.volume !== undefined ? micRow.modelData.volume : 100
                                         onPressedChanged: if (!pressed) micRow.upd("volume", Math.round(value)) }
                                Text { text: Math.round(mv.value) + "%"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 38 }
                                // Medidor (só com o LOCUTOR aberto)
                                Rectangle {
                                    Layout.preferredWidth: 90; implicitHeight: 8; radius: 2; color: Theme.deskBase; border.color: Theme.deskBorder
                                    Rectangle { height: parent.height; radius: 2; width: parent.width * Math.max(0, Math.min(1, (micRow.level + 60) / 60))
                                                color: micRow.level > -6 ? Theme.onAir : (micRow.level > -20 ? Theme.warn : Theme.ledOn) }
                                }
                            }
                        }
                    }
                }

                // Tratamento
                RowLayout {
                    Layout.fillWidth: true; Layout.topMargin: 4
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 1
                        Text { text: "Tratamento de voz (básico de rádio)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true }
                        Text { text: "Corta graves de ruído (80 Hz), silencia o chiado quando ninguém fala, comprime e limita a voz."; color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Switch { checked: root.s.micClean !== false; onToggled: root.save("micClean", checked) }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 8; enabled: root.s.micClean !== false; opacity: enabled ? 1 : 0.45
                    Text { text: "Portão de ruído"; color: Theme.deskText; font.pixelSize: 12; Layout.preferredWidth: 140 }
                    Slider { id: gate; Layout.fillWidth: true; from: -70; to: -25; stepSize: 1; value: root.s.micGateDb !== undefined ? root.s.micGateDb : -45
                             onPressedChanged: if (!pressed) root.save("micGateDb", Math.round(value)) }
                    Text { text: Math.round(gate.value) + " dB"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 48 }
                }
                Text { text: "Portão: mais à esquerda abre com voz baixa; mais à direita corta mais ruído (ventilador, rua)."
                       color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    spacing: 8
                    Rectangle { width: 10; height: 10; radius: 5; color: root.speaking ? Theme.onAir : Theme.ledOff }
                    Text { text: root.speaking ? "Voz detectada: música abaixada" : (root.levels.length ? "Microfones abertos, em silêncio" : "Microfones fechados (abra o LOCUTOR para ver os medidores)")
                           color: Theme.deskTextDim; font.pixelSize: 11 }
                }
            }

            // Dica
            Rectangle {
                Layout.fillWidth: true; Layout.topMargin: 20; height: 60; color: Theme.deskPanelDark; radius: 3; border.color: Theme.deskBorder
                RowLayout { anchors.fill: parent; anchors.margins: 12; spacing: 10
                    Text { text: "💡"; font.pixelSize: 20 }
                    Text { text: "Dica: Mantenha as configurações de hardware aqui para que sirvam em qualquer rádio."; color: Theme.deskTextDim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
            }
            
            Item { Layout.fillHeight: true; Layout.preferredHeight: 20 }
        }
    }
}
