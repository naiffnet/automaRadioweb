import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

import ".."
import "../.."

/*
═══════════════════════════════════════════════════════════════════════════════
                    Station Registration - Cadastro da Rádio
═══════════════════════════════════════════════════════════════════════════════
*/

Rectangle {
    id: stationRoot
    color: "transparent"
    
    // Profile data
    property var profile: ({})
    property int currentSection: 0
    
    // Signals
    signal saveRequested()
    signal profileDataUpdated()
    
    Component.onCompleted: {
        if (Backend && Backend.stationService) {
            profile = Backend.stationService.getProfile()
        }
        if (Backend && Backend.player) {
            Backend.player.refresh_input_devices()
        }
    }
    
    // Conexão com o backend para atualizações assíncronas
    Connections {
        target: (Backend && Backend.stationService) ? Backend.stationService : null
        
        function onCepLoaded(address) {
            // Quando o CEP é carregado via serviço, forçamos o reload do objeto
            profile = Backend.stationService.getProfile()
        }

        function onProfileChanged() {
            // Reação automática: se o perfil mudou no backend, atualizamos aqui
            profile = Backend.stationService.getProfile()
        }
    }
    
    Connections {
        target: Backend || null
        function onInputDevicesChanged() {
            console.log("[StationRegistration] Dispositivos de microfone atualizados no Backend")
        }
        function onOutputDevicesChanged() {
            if (Backend && Backend.player) Backend.player.refresh_input_devices()
        }
        function onStreamingErrorChanged(error) {
            console.log("[StationRegistration] Novo erro/mensagem de streaming:", error)
        }
    }
    
    // ════════════════════════════════════════════════════════════════════════
    // SECTIONS MODEL
    // ════════════════════════════════════════════════════════════════════════
    
    ListModel {
        id: sectionsModel
        ListElement { icon: "🏢"; label: "Empresa"; section: "empresa" }
        ListElement { icon: "📍"; label: "Endereço"; section: "endereco" }
        ListElement { icon: "📞"; label: "Contatos"; section: "contatos" }
        ListElement { icon: "🌐"; label: "Redes Sociais"; section: "redes_sociais" }
        ListElement { icon: "📡"; label: "Streaming"; section: "streaming" }
        ListElement { icon: "📻"; label: "ANATEL"; section: "anatel" }
        ListElement { icon: "🎨"; label: "Visual"; section: "identidade" }
        ListElement { icon: "🎵"; label: "Programação"; section: "programacao" }
        ListElement { icon: "👥"; label: "Equipe"; section: "equipe" }
    }
    
    // ════════════════════════════════════════════════════════════════════════
    // HELPER FUNCTIONS
    // ════════════════════════════════════════════════════════════════════════
    
    // Timer para sincronização debounced (evita lag durante digitação)
    Timer {
        id: syncTimer
        interval: 1000 // 1 segundo de silêncio após digitação
        running: false
        repeat: false
        onTriggered: {
            if (Backend && Backend.stationService) {
                profile = Backend.stationService.getProfile()
                profileDataUpdated()
            }
        }
    }

    function updateField(section, field, value) {
        if (Backend && Backend.stationService) {
            var success = Backend.stationService.updateField(section, field, value)
            if (success) {
                // Para campos de imagem (logo), sincronizamos imediatamente
                if (field.includes("logo") || field.includes("banner")) {
                    profile = Backend.stationService.getProfile()
                    profileDataUpdated()
                } else {
                    // Para textos, usamos debounce para não atrapalhar o cursor
                    syncTimer.restart()
                }
            }
        }
    }
    
    function saveProfile() {
        if (Backend && Backend.stationService) {
            Backend.stationService.saveProfile()
            saveRequested()
        }
    }
    
    function fetchCEP(cep) {
        if (Backend && Backend.stationService) {
            Backend.stationService.fetchCEP(cep)
        }
    }
    
    // ════════════════════════════════════════════════════════════════════════
    // LAYOUT
    // ════════════════════════════════════════════════════════════════════════
    
    RowLayout {
        anchors.fill: parent
        spacing: 0
        
        // ════════════════════════════════════════════════════════════════════
        // SIDEBAR (Navegação de Seções)
        // ════════════════════════════════════════════════════════════════════
        
        Rectangle {
            Layout.preferredWidth: 160
            Layout.fillHeight: true
            color: Theme.deskBase
            
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 10
                spacing: 4
                
                // Header
                Text {
                    text: "📻 Cadastro"
                    font.pixelSize: 14
                    font.bold: true
                    color: Theme.deskText
                    Layout.bottomMargin: 10
                }
                
                // Section buttons
                Repeater {
                    model: sectionsModel
                    
                    Rectangle {
                        property bool isActive: stationRoot.currentSection === index
                        Layout.fillWidth: true
                        height: 36
                        radius: 3
                        color: isActive ? Theme.nextUp : (mouseArea.containsMouse ? Theme.deskPanelDark : "transparent")
                        
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            spacing: 8
                            
                            Text {
                                text: model.icon
                                font.pixelSize: 14
                            }
                            
                            Text {
                                text: model.label
                                font.pixelSize: 12
                                color: isActive ? "#ffffff" : Theme.deskText
                                Layout.fillWidth: true
                            }
                        }
                        
                        MouseArea {
                            id: mouseArea
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: stationRoot.currentSection = index
                        }
                        
                        Behavior on color { ColorAnimation { duration: 150 } }
                    }
                }
                
                Item { Layout.fillHeight: true }
            }
        }
        
        // Separator
        Rectangle {
            width: 1
            Layout.fillHeight: true
            color: Theme.deskBorder
        }
        
        // ════════════════════════════════════════════════════════════════════
        // CONTENT AREA
        // ════════════════════════════════════════════════════════════════════
        
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Theme.deskPanelDark
            
            StackLayout {
                id: contentStack
                anchors.fill: parent
                anchors.margins: 20
                currentIndex: stationRoot.currentSection
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 0: EMPRESA
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "🏢 Dados da Empresa"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // Nome Fantasia
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Nome Fantasia *"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "Ex: Rádio Cidade FM"
                                text: stationRoot.profile.empresa?.nome_fantasia || ""
                                onTextEdited: updateField("empresa", "nome_fantasia", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Razão Social
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Razão Social *"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "Ex: Rádio Cidade Ltda"
                                text: stationRoot.profile.empresa?.razao_social || ""
                                onTextEdited: updateField("empresa", "razao_social", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // CNPJ
                        ColumnLayout {
                            spacing: 4
                            Text { text: "CNPJ"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                Layout.preferredWidth: 200
                                placeholderText: "00.000.000/0000-00"
                                text: stationRoot.profile.empresa?.cnpj || ""
                                onTextEdited: updateField("empresa", "cnpj", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                                inputMask: "99.999.999/9999-99"
                            }
                        }
                        
                        // Tipo de Veículo
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Tipo de Veículo *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 200
                                    model: ["Web Rádio", "Rádio FM", "Rádio AM", "TV Web", "Podcast"]
                                    currentIndex: {
                                        var tipos = ["web_radio", "fm", "am", "tv_web", "podcast"]
                                        return tipos.indexOf(stationRoot.profile.empresa?.tipo_veiculo || "web_radio")
                                    }
                                    onActivated: {
                                        var tipos = ["web_radio", "fm", "am", "tv_web", "podcast"]
                                        updateField("empresa", "tipo_veiculo", tipos[currentIndex])
                                    }
                                    contentItem: Text {
                                        text: parent.displayText
                                        font: parent.font
                                        color: Theme.deskText
                                        verticalAlignment: Text.AlignVCenter
                                        leftPadding: 10
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Categoria *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 200
                                    model: ["Comercial", "Comunitária", "Educativa"]
                                    currentIndex: {
                                        var cats = ["comercial", "comunitaria", "educativa"]
                                        return cats.indexOf(stationRoot.profile.empresa?.categoria || "comercial")
                                    }
                                    onActivated: {
                                        var cats = ["comercial", "comunitaria", "educativa"]
                                        updateField("empresa", "categoria", cats[currentIndex])
                                    }
                                    contentItem: Text {
                                        text: parent.displayText
                                        font: parent.font
                                        color: Theme.deskText
                                        verticalAlignment: Text.AlignVCenter
                                        leftPadding: 10
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }
                        
                        // Data Fundação
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Data de Fundação"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.preferredWidth: 150
                                placeholderText: "DD/MM/AAAA"
                                text: stationRoot.profile.empresa?.data_fundacao || ""
                                onTextEdited: updateField("empresa", "data_fundacao", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 1: ENDEREÇO
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "📍 Endereço e Localização"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // CEP
                        RowLayout {
                            spacing: 10
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "CEP *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    id: cepField
                                    Layout.preferredWidth: 120
                                    placeholderText: "00000-000"
                                    text: stationRoot.profile.endereco?.cep || ""
                                    onTextEdited: {
                                        updateField("endereco", "cep", text)
                                        if (text.replace(/\D/g, '').length === 8) {
                                            fetchCEP(text)
                                        }
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            Rectangle {
                                Layout.preferredWidth: 100
                                height: 32
                                Layout.alignment: Qt.AlignBottom
                                radius: 4
                                color: Theme.nextUp
                                
                                Text {
                                    anchors.centerIn: parent
                                    text: "🔍 Buscar"
                                    font.pixelSize: 11
                                    color: "#ffffff"
                                }
                                
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: fetchCEP(cepField.text)
                                    cursorShape: Qt.PointingHandCursor
                                }
                            }
                        }
                        
                        // Logradouro
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Logradouro *"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "Rua, Avenida, etc"
                                text: stationRoot.profile.endereco?.logradouro || ""
                                onTextEdited: updateField("endereco", "logradouro", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Número + Complemento
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Número *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 100
                                    text: stationRoot.profile.endereco?.numero || ""
                                    onTextEdited: updateField("endereco", "numero", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Complemento"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 200
                                    placeholderText: "Sala, Andar, etc"
                                    text: stationRoot.profile.endereco?.complemento || ""
                                    onTextEdited: updateField("endereco", "complemento", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        // Bairro
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Bairro *"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                text: stationRoot.profile.endereco?.bairro || ""
                                onTextEdited: updateField("endereco", "bairro", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Cidade + Estado
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Cidade *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    text: stationRoot.profile.endereco?.cidade || ""
                                    onTextEdited: updateField("endereco", "cidade", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Estado *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 100
                                    model: ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA",
                                            "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN",
                                            "RS", "RO", "RR", "SC", "SP", "SE", "TO"]
                                    currentIndex: model.indexOf(stationRoot.profile.endereco?.estado || "SP")
                                    onActivated: updateField("endereco", "estado", currentText)
                                    contentItem: Text {
                                        text: parent.displayText
                                        font: parent.font
                                        color: Theme.deskText
                                        verticalAlignment: Text.AlignVCenter
                                        horizontalAlignment: Text.AlignHCenter
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 2: CONTATOS
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "📞 Contatos"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // Telefone + WhatsApp
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Telefone Principal *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 180
                                    placeholderText: "(00) 00000-0000"
                                    text: stationRoot.profile.contatos?.telefone_principal || ""
                                    onTextEdited: updateField("contatos", "telefone_principal", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "WhatsApp"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 180
                                    placeholderText: "(00) 00000-0000"
                                    text: stationRoot.profile.contatos?.whatsapp || ""
                                    onTextEdited: updateField("contatos", "whatsapp", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        // Emails
                        ColumnLayout {
                            spacing: 4
                            Text { text: "E-mail Comercial *"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "comercial@suaradio.com.br"
                                text: stationRoot.profile.contatos?.email_comercial || ""
                                onTextEdited: updateField("contatos", "email_comercial", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        ColumnLayout {
                            spacing: 4
                            Text { text: "E-mail Ouvintes"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "ouvinte@suaradio.com.br"
                                text: stationRoot.profile.contatos?.email_ouvintes || ""
                                onTextEdited: updateField("contatos", "email_ouvintes", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Site
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Site Oficial"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "https://www.suaradio.com.br"
                                text: stationRoot.profile.contatos?.site_oficial || ""
                                onTextEdited: updateField("contatos", "site_oficial", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Apps
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "App iOS (App Store)"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    placeholderText: "https://apps.apple.com/..."
                                    text: stationRoot.profile.contatos?.app_ios || ""
                                    onTextEdited: updateField("contatos", "app_ios", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "App Android (Play Store)"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    placeholderText: "https://play.google.com/..."
                                    text: stationRoot.profile.contatos?.app_android || ""
                                    onTextEdited: updateField("contatos", "app_android", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 3: REDES SOCIAIS
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "🌐 Redes Sociais"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        GridLayout {
                            columns: 2
                            columnSpacing: 20
                            rowSpacing: 15
                            Layout.fillWidth: true
                            
                            // Instagram
                            ColumnLayout {
                                spacing: 4
                                Text { text: "📸 Instagram"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "@suaradio"
                                    text: stationRoot.profile.redes_sociais?.instagram || ""
                                    onTextEdited: updateField("redes_sociais", "instagram", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            // Facebook
                            ColumnLayout {
                                spacing: 4
                                Text { text: "📘 Facebook"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "https://facebook.com/suaradio"
                                    text: stationRoot.profile.redes_sociais?.facebook || ""
                                    onTextEdited: updateField("redes_sociais", "facebook", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            // Twitter
                            ColumnLayout {
                                spacing: 4
                                Text { text: "🐦 Twitter/X"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "@suaradio"
                                    text: stationRoot.profile.redes_sociais?.twitter || ""
                                    onTextEdited: updateField("redes_sociais", "twitter", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            // YouTube
                            ColumnLayout {
                                spacing: 4
                                Text { text: "▶️ YouTube"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "https://youtube.com/@suaradio"
                                    text: stationRoot.profile.redes_sociais?.youtube || ""
                                    onTextEdited: updateField("redes_sociais", "youtube", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            // TikTok
                            ColumnLayout {
                                spacing: 4
                                Text { text: "🎵 TikTok"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "@suaradio"
                                    text: stationRoot.profile.redes_sociais?.tiktok || ""
                                    onTextEdited: updateField("redes_sociais", "tiktok", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            // Twitch
                            ColumnLayout {
                                spacing: 4
                                Text { text: "🎮 Twitch"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 250
                                    placeholderText: "https://twitch.tv/suaradio"
                                    text: stationRoot.profile.redes_sociais?.twitch || ""
                                    onTextEdited: updateField("redes_sociais", "twitch", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 4: STREAMING
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "📡 Dados Técnicos de Streaming"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // ════════════════════════════════════════════════════
                        // ENCODER SETTINGS (Basics)
                        // ════════════════════════════════════════════════════
                        RowLayout {
                            spacing: 20
                            Layout.fillWidth: true
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Endereço do Servidor *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    placeholderText: "ex: stream.suaradio.com.br"
                                    text: stationRoot.profile.streaming?.servidor_endereco || ""
                                    onTextEdited: updateField("streaming", "servidor_endereco", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Porta *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 100
                                    placeholderText: "8000"
                                    text: String(stationRoot.profile.streaming?.porta || 8000)
                                    onTextEdited: updateField("streaming", "porta", parseInt(text) || 0)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                    validator: IntValidator { bottom: 1; top: 65535 }
                                }
                            }
                        }
                        
                        // User + Mount
                        RowLayout {
                            spacing: 20
                            Layout.fillWidth: true
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.preferredWidth: 200
                                Text { text: "Usuário"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    placeholderText: "source"
                                    text: stationRoot.profile.streaming?.usuario || ""
                                    onTextEdited: updateField("streaming", "usuario", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Mount Point (Ponto de Montagem)"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.fillWidth: true
                                    placeholderText: "/live"
                                    text: stationRoot.profile.streaming?.mount_point || "/live"
                                    onTextEdited: updateField("streaming", "mount_point", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }

                        // Passwords
                        RowLayout {
                            spacing: 20
                            Layout.fillWidth: true
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Senha de Transmissão (Mount Password) *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    id: streamPassField
                                    property bool showPassword: false
                                    Layout.fillWidth: true
                                    echoMode: showPassword ? TextInput.Normal : TextInput.Password
                                    placeholderText: "Sua senha de stream"
                                    text: stationRoot.profile.streaming?.senha_stream || ""
                                    onTextEdited: updateField("streaming", "senha_stream", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                    rightPadding: 35

                                    Text {
                                        anchors.right: parent.right
                                        anchors.rightMargin: 10
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: streamPassField.showPassword ? "🙈" : "👁️"
                                        font.pixelSize: 14
                                        opacity: 0.7
                                        
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: streamPassField.showPassword = !streamPassField.showPassword
                                        }
                                    }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Senha Administrativa (Opcional)"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    id: adminPassField
                                    property bool showPassword: false
                                    Layout.fillWidth: true
                                    echoMode: showPassword ? TextInput.Normal : TextInput.Password
                                    placeholderText: "Senha do admin"
                                    text: stationRoot.profile.streaming?.senha_admin || ""
                                    onTextEdited: updateField("streaming", "senha_admin", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                    rightPadding: 35

                                    Text {
                                        anchors.right: parent.right
                                        anchors.rightMargin: 10
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: adminPassField.showPassword ? "🙈" : "👁️"
                                        font.pixelSize: 14
                                        opacity: 0.7
                                        
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: adminPassField.showPassword = !adminPassField.showPassword
                                        }
                                    }
                                }
                            }
                        }

                        // Configurações de Hardware (Override das Preferências)
                        RowLayout {
                            spacing: 15
                            Layout.fillWidth: true
                            

                            ColumnLayout {
                                spacing: 4; Layout.fillWidth: true
                                Text { text: "Captura Web *"; font.pixelSize: 11; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.fillWidth: true
                                    model: ["Padrão (Preferências)"].concat((Backend && Backend.streamingService) ? Backend.streamingService.availableDevices : [])
                                    currentIndex: {
                                        var dev = stationRoot.profile.streaming?.dispositivo_audio || ""
                                        var idx = model.indexOf(dev)
                                        return idx !== -1 ? idx : 0
                                    }
                                    onActivated: {
                                        var val = currentIndex === 0 ? "" : currentText
                                        updateField("streaming", "dispositivo_audio", val)
                                    }
                                    contentItem: Text { text: parent.displayText; color: Theme.deskText; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }

                            ColumnLayout {
                                spacing: 4; Layout.fillWidth: true
                                Text { text: "Microfone *"; font.pixelSize: 11; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.fillWidth: true
                                    model: ["Padrão (Preferências)"].concat(Backend ? Backend.inputDevices : [])
                                    currentIndex: {
                                        var dev = stationRoot.profile.streaming?.dispositivo_microfone || ""
                                        var idx = model.indexOf(dev)
                                        return idx !== -1 ? idx : 0
                                    }
                                    onActivated: {
                                        var val = currentIndex === 0 ? "" : currentText
                                        updateField("streaming", "dispositivo_microfone", val)
                                        if (Backend && Backend.player) {
                                            var finalDev = val !== "" ? val : Backend.getMicrophoneDevice()
                                            Backend.player.set_microphone_device(finalDev)
                                        }
                                    }
                                    contentItem: Text { text: parent.displayText; color: Theme.deskText; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }

                        // Encodings & Bitrate

                        // Encodings & Bitrate
                        RowLayout {
                            spacing: 20
                            Layout.fillWidth: true

                            ColumnLayout {
                                spacing: 4
                                Text { text: "Formato *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 120
                                    model: ["MP3", "AAC", "OGG", "FLAC"]
                                    currentIndex: {
                                        var fmts = ["mp3", "aac", "ogg", "flac"]
                                        return fmts.indexOf(stationRoot.profile.streaming?.formato || "mp3")
                                    }
                                    onActivated: {
                                        var fmts = ["mp3", "aac", "ogg", "flac"]
                                        updateField("streaming", "formato", fmts[currentIndex])
                                    }
                                    contentItem: Text { text: parent.displayText; color: Theme.deskText; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }

                        // Bitrate & Server Type
                        RowLayout {
                            spacing: 20
                            Layout.fillWidth: true
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Bitrate *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 120
                                    model: ["64", "96", "128", "192", "256", "320"]
                                    currentIndex: model.indexOf(String(stationRoot.profile.streaming?.bitrate || 128))
                                    onActivated: updateField("streaming", "bitrate", parseInt(currentText))
                                    contentItem: Text { text: parent.displayText; color: Theme.deskText; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Layout.fillWidth: true
                                Text { text: "Tipo de Servidor"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.fillWidth: true
                                    model: ["Icecast", "Shoutcast", "AzuraCast", "Outro"]
                                    currentIndex: {
                                        var srvs = ["icecast", "shoutcast", "azuracast", "outro"]
                                        return srvs.indexOf(stationRoot.profile.streaming?.servidor_tipo || "icecast")
                                    }
                                    onActivated: {
                                        var srvs = ["icecast", "shoutcast", "azuracast", "outro"]
                                        updateField("streaming", "servidor_tipo", srvs[currentIndex])
                                    }
                                    contentItem: Text { text: parent.displayText; color: Theme.deskText; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }

                        // URL Backup
                        ColumnLayout {
                            spacing: 4
                            Layout.fillWidth: true
                            Text { text: "URL Backup (Opcional)"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "http://backup.suaradio.com.br:8000/live"
                                text: stationRoot.profile.streaming?.url_backup || ""
                                onTextEdited: updateField("streaming", "url_backup", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }

                        // PREMIUM STREAMING CONTROL BAR
                        // ════════════════════════════════════════════════════
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 90
                            height: 90
                            radius: 16
                            color: Theme.deskBase
                            border.color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#40F44336" : Theme.deskBorder
                            border.width: 1
                            clip: true

                            // Background Glow when Live
                            Rectangle {
                                anchors.fill: parent
                                radius: 16
                                color: "#20F44336"
                                visible: (Backend && Backend.streamingService && Backend.streamingService.isConnected)
                                opacity: statusPulse.opacity
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 20
                                anchors.rightMargin: 20
                                spacing: 15

                                // Luz de Status
                                Rectangle {
                                    Layout.preferredWidth: 40
                                    Layout.preferredHeight: 40
                                    Layout.alignment: Qt.AlignVCenter
                                    radius: 20
                                    color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#30F44336" : "#20FFFFFF"
                                    border.color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#F44336" : "#40FFFFFF"
                                    border.width: 1
                                    
                                    Rectangle {
                                        id: statusPulse
                                        anchors.centerIn: parent
                                        width: 10; height: 10
                                        radius: 5
                                        color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#F44336" : "#666666"
                                        
                                        SequentialAnimation on opacity {
                                            id: pulseAnim
                                            running: (Backend && Backend.streamingService && Backend.streamingService.isConnected)
                                            loops: Animation.Infinite
                                            NumberAnimation { from: 1.0; to: 0.2; duration: 1000; easing.type: Easing.InOutQuad }
                                            NumberAnimation { from: 0.2; to: 1.0; duration: 1000; easing.type: Easing.InOutQuad }
                                        }
                                    }
                                }

                                ColumnLayout {
                                    spacing: -2
                                    Layout.alignment: Qt.AlignVCenter
                                    Layout.fillWidth: true
                                    Text { 
                                        text: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "NO AR" : "EM ESPERA"
                                        font.pixelSize: 12
                                        font.bold: true
                                        font.letterSpacing: 1.2
                                        color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#F44336" : Theme.deskTextDim
                                    }
                                    Text { 
                                        text: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? 
                                              "AO VIVO" : "OFFLINE"
                                        font.pixelSize: 20
                                        font.bold: true
                                        color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#FFFFFF" : Theme.deskText
                                    }
                                    Text { 
                                        text: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? 
                                              "📍 " + (stationRoot.profile.streaming?.servidor_endereco || "servidor") : 
                                              "Pronto para transmitir"
                                        font.pixelSize: 11
                                        color: Theme.deskTextDim
                                    }
                                }

                                ColumnLayout {
                                    spacing: 5
                                    Layout.alignment: Qt.AlignVCenter

                                    // Botão Testar
                                    Rectangle {
                                        Layout.preferredWidth: 120
                                        Layout.preferredHeight: 32
                                        radius: 16
                                        color: testMouse.containsMouse ? "#15FFFFFF" : "transparent"
                                        border.color: testMouse.containsMouse ? Theme.deskText : Theme.deskBorder
                                        visible: !(Backend && Backend.streamingService && Backend.streamingService.isConnected)
                                        
                                        Behavior on color { ColorAnimation { duration: 200 } }

                                        Text { 
                                            anchors.centerIn: parent
                                            text: "🔍 Testar Link"
                                            font.pixelSize: 11
                                            font.bold: true
                                            color: Theme.deskText
                                        }

                                        MouseArea {
                                            id: testMouse
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                if (Backend && Backend.streamingService && stationRoot.profile && stationRoot.profile.streaming) {
                                                    Backend.streamingService.testConnection(stationRoot.profile.streaming)
                                                }
                                            }
                                        }
                                    }

                                    // Botão Conectar
                                    Rectangle {
                                        id: connectBtn
                                        Layout.preferredWidth: 120
                                        Layout.preferredHeight: 34
                                        radius: 17
                                        clip: true
                                        antialiasing: true
                                        
                                        gradient: Gradient {
                                        GradientStop { position: 0.0; color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#444444" : "#FF5252" }
                                        GradientStop { position: 1.0; color: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "#222222" : "#D32F2F" }
                                    }
                                    
                                    Text { 
                                        anchors.centerIn: parent
                                        text: (Backend && Backend.streamingService && Backend.streamingService.isConnected) ? "■ PARAR" : "📡 CONECTAR"
                                        font.pixelSize: 13
                                        font.bold: true
                                        color: "#ffffff"
                                    }

                                    MouseArea {
                                        id: connectMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            if (!Backend || !Backend.streamingService) return;
                                            if (Backend.streamingService.isConnected) {
                                                Backend.streamingService.disconnect_stream()
                                            } else if (stationRoot.profile && stationRoot.profile.streaming) {
                                                Backend.connectStreamWithGlobalHardware(stationRoot.profile.streaming)
                                            }
                                        }
                                    }
                                    Rectangle {
                                        anchors.fill: parent
                                        color: "#20FFFFFF"
                                        visible: connectMouse.containsMouse
                                    }
                                }
                            }
                        }
                    }

                        // ════════════════════════════════════════════════════
                        // RESPOSTA DO TESTE / STATUS DE CONEXÃO (ENTRE CONTAINERS)
                        // ════════════════════════════════════════════════════
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: (Backend && Backend.streamingError !== "") ? 42 : 0
                            Layout.topMargin: (Backend && Backend.streamingError !== "") ? 5 : 0
                            Layout.bottomMargin: (Backend && Backend.streamingError !== "") ? 5 : 0
                            color: (Backend && Backend.streamingError.indexOf("sucesso") !== -1) ? "#204CAF50" : 
                                   (Backend && Backend.streamingError.indexOf("Testando") !== -1) ? "#15FFFFFF" : "#20FF5252"
                            radius: 8
                            clip: true
                            visible: Layout.preferredHeight > 0
                            
                            Behavior on Layout.preferredHeight { NumberAnimation { duration: 200 } }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 15
                                anchors.rightMargin: 15
                                spacing: 10
                                
                                Text { 
                                    text: (Backend && Backend.streamingError.indexOf("sucesso") !== -1) ? "✅" : 
                                          (Backend && Backend.streamingError.indexOf("Testando") !== -1) ? "⏳" : "❌"
                                    font.pixelSize: 16
                                }

                                Text { 
                                    text: Backend ? Backend.streamingError : ""
                                    font.pixelSize: 13
                                    font.bold: true
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    color: (text.indexOf("sucesso") !== -1) ? "#81C784" : 
                                           (text.indexOf("Testando") !== -1) ? Theme.deskText : "#FF8A80"
                                }
                                
                                MouseArea {
                                    width: 30; height: 30
                                    cursorShape: Qt.PointingHandCursor
                                    visible: (Backend && Backend.streamingError.indexOf("Testando") === -1)
                                    onClicked: if (Backend) Backend.streamingService.clearError()
                                    Text { anchors.centerIn: parent; text: "✕"; color: Theme.deskTextDim; font.pixelSize: 14; font.bold: true }
                                }
                            }
                        }

                    // ════════════════════════════════════════════════════
                        // NETWORK STATUS INDICATOR
                        // ════════════════════════════════════════════════════
                        Rectangle {
                            Layout.fillWidth: true
                            height: 80
                            radius: 8
                            color: Theme.deskBase
                            border.color: Theme.deskBorder

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 15
                                spacing: 15

                                // Status Icon
                                Rectangle {
                                    width: 40; height: 40
                                    radius: 20
                                    color: (Backend && Backend.networkService && Backend.networkService.isOnline) ? 
                                           (Backend.networkService.connectionQuality === "excellent" ? "#4CAF50" : 
                                            Backend.networkService.connectionQuality === "good" ? "#8BC34A" : 
                                            Backend.networkService.connectionQuality === "fair" ? "#FFC107" : "#FF5722") : 
                                           "#9E9E9E"
                                    
                                    Text {
                                        anchors.centerIn: parent
                                        text: (Backend && Backend.networkService && Backend.networkService.isOnline) ? "🌐" : "🚫"
                                        font.pixelSize: 20
                                    }
                                }

                                ColumnLayout {
                                    spacing: 2
                                    Text { 
                                        text: "Status da Conexão: " + ((Backend && Backend.networkService && Backend.networkService.isOnline) ? "ONLINE" : "OFFLINE")
                                        font.pixelSize: 14
                                        font.bold: true
                                        color: (Backend && Backend.networkService && Backend.networkService.isOnline) ? "#4CAF50" : "#F44336"
                                    }
                                    Text { 
                                        text: "Latência (Ping): " + ((Backend && Backend.networkService && Backend.networkService.isOnline) ? Backend.networkService.currentPing + "ms" : "---")
                                        font.pixelSize: 12
                                        color: Theme.deskTextDim
                                    }
                                }

                                Item { Layout.fillWidth: true }

                                // Test Button
                                Rectangle {
                                    width: 120
                                    height: 36
                                    radius: 18
                                    color: Theme.nextUp
                                    
                                    Text {
                                        anchors.centerIn: parent
                                        text: "Testar Agora"
                                        font.pixelSize: 12
                                        font.bold: true
                                        color: "#ffffff"
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: Backend.networkService.check_now()
                                    }
                                }
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 5: ANATEL
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "📻 Dados ANATEL/Regulatórios"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        Rectangle {
                            Layout.fillWidth: true
                            height: 50
                            radius: 8
                            color: Theme.warning + "20"
                            border.color: Theme.warning
                            
                            Text {
                                anchors.centerIn: parent
                                text: "⚠️ Preencha apenas se sua rádio possui outorga FM/AM"
                                font.pixelSize: 12
                                color: Theme.warning
                            }
                        }
                        
                        // Outorga + Frequência
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Número da Outorga"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 200
                                    text: stationRoot.profile.anatel?.numero_outorga || ""
                                    onTextEdited: updateField("anatel", "numero_outorga", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Frequência"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 120
                                    placeholderText: "98.7 FM"
                                    text: stationRoot.profile.anatel?.frequencia || ""
                                    onTextEdited: updateField("anatel", "frequencia", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        // Potência + Prefixo
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Potência (Watts)"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 120
                                    placeholderText: "25"
                                    text: stationRoot.profile.anatel?.potencia_watts || ""
                                    onTextEdited: updateField("anatel", "potencia_watts", parseInt(text) || 0)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                    validator: IntValidator { bottom: 0; top: 100000 }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Prefixo"; font.pixelSize: 12; color: Theme.deskTextDim }
                                TextField {
                                    Layout.preferredWidth: 120
                                    text: stationRoot.profile.anatel?.prefixo || ""
                                    onTextEdited: updateField("anatel", "prefixo", text)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                }
                            }
                        }
                        
                        // Área de Cobertura
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Área de Cobertura"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "Ex: Raio de 5km ou Município X"
                                text: stationRoot.profile.anatel?.area_cobertura || ""
                                onTextEdited: updateField("anatel", "area_cobertura", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 6: IDENTIDADE VISUAL
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "🎨 Identidade Visual"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // Slogan
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Slogan"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "A rádio que toca seu coração!"
                                text: stationRoot.profile.identidade?.slogan || ""
                                onTextEdited: updateField("identidade", "slogan", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        
                        // Logo
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Logo Principal"; font.pixelSize: 12; color: Theme.deskTextDim }
                            RowLayout {
                                spacing: 10
                                
                                Rectangle {
                                    width: 80; height: 80
                                    radius: 8
                                    color: Theme.deskBase
                                    border.color: Theme.deskBorder
                                    
                                    Image {
                                        id: logoImage
                                        anchors.fill: parent
                                        anchors.margins: 5
                                        source: Theme.formatImagePath(stationRoot.profile.identidade?.logo_principal)
                                        fillMode: Image.PreserveAspectFit
                                        visible: !!source && status === Image.Ready
                                        
                                        onStatusChanged: {
                                            if (status === Image.Error) {
                                                console.error("[StationRegistration] Erro ao carregar logo:", source)
                                            } else if (status === Image.Ready) {
                                                console.log("[StationRegistration] Logo carregado com sucesso:", source)
                                            }
                                        }
                                    }
                                    
                                    Text {
                                        anchors.centerIn: parent
                                        text: "📷"
                                        font.pixelSize: 24
                                        visible: !Theme.formatImagePath(stationRoot.profile.identidade?.logo_principal) || logoImage.status !== Image.Ready
                                    }
                                }
                                
                                Rectangle {
                                    width: 100
                                    height: 32
                                    radius: 4
                                    color: Theme.nextUp
                                    
                                    Text {
                                        anchors.centerIn: parent
                                        text: "Escolher..."
                                        font.pixelSize: 11
                                        color: "#ffffff"
                                    }
                                    
                                    MouseArea {
                                        anchors.fill: parent
                                        onClicked: { if (Backend) Backend.openLogoDialog() }
                                        cursorShape: Qt.PointingHandCursor
                                    }
                                }
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 7: PROGRAMAÇÃO
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        width: parent.width - 20
                        spacing: 15
                        
                        Text { text: "🎵 Programação e Conteúdo"; font.pixelSize: 16; font.bold: true; color: Theme.deskText }
                        
                        // Gênero + Formato
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Gênero Principal *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 180
                                    model: ["Pop", "Rock", "Sertanejo", "Gospel", "Forró", "MPB", "Pagode",
                                            "Samba", "Axé", "Eletrônica", "Hip-Hop", "Funk", "Jazz", 
                                            "Blues", "Clássica", "Country", "Reggae", "Variedades"]
                                    currentIndex: model.indexOf(stationRoot.profile.programacao?.genero_principal || "Pop")
                                    onActivated: updateField("programacao", "genero_principal", currentText)
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Formato *"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 180
                                    model: ["Musical", "Talk Show", "Misto", "Jornalístico", "Esportivo", "Religioso"]
                                    currentIndex: {
                                        var fmts = ["musical", "talk", "misto", "jornalistico", "esportivo", "religioso"]
                                        return fmts.indexOf(stationRoot.profile.programacao?.formato || "musical")
                                    }
                                    onActivated: {
                                        var fmts = ["musical", "talk", "misto", "jornalistico", "esportivo", "religioso"]
                                        updateField("programacao", "formato", fmts[currentIndex])
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }
                        
                        // Público-alvo
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Público-alvo"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.fillWidth: true
                                placeholderText: "Ex: Jovens 18-35, famílias, etc"
                                text: stationRoot.profile.programacao?.publico_alvo || ""
                                onTextEdited: updateField("programacao", "publico_alvo", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        // Idioma + Fuso
                        RowLayout {
                            spacing: 20
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Idioma Principal"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 180
                                    model: ["Português (Brasil)", "Português (Portugal)", "Espanhol", "Inglês"]
                                    currentIndex: {
                                        var langs = ["pt-BR", "pt-PT", "es", "en"]
                                        return langs.indexOf(stationRoot.profile.programacao?.idioma_principal || "pt-BR")
                                    }
                                    onActivated: {
                                        var langs = ["pt-BR", "pt-PT", "es", "en"]
                                        updateField("programacao", "idioma_principal", langs[currentIndex])
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                            
                            ColumnLayout {
                                spacing: 4
                                Text { text: "Fuso Horário"; font.pixelSize: 12; color: Theme.deskTextDim }
                                ComboBox {
                                    Layout.preferredWidth: 200
                                    model: ["Brasília (GMT-3)", "Manaus (GMT-4)", "Rio Branco (GMT-5)", "Fernando de Noronha (GMT-2)"]
                                    currentIndex: 0
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                }
                            }
                        }
                        
                        // Horário
                        ColumnLayout {
                            spacing: 4
                            Text { text: "Horário de Operação"; font.pixelSize: 12; color: Theme.deskTextDim }
                            TextField {
                                Layout.preferredWidth: 200
                                placeholderText: "24h ou 06:00-00:00"
                                text: stationRoot.profile.programacao?.horario_operacao || "24h"
                                onTextEdited: updateField("programacao", "horario_operacao", text)
                                background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                color: Theme.deskText
                            }
                        }
                        
                        Item { Layout.fillHeight: true }
                    }
                }
                
                // ══════════════════════════════════════════════════════════
                // SEÇÃO 8: EQUIPE
                // ══════════════════════════════════════════════════════════
                
                ScrollView {
                    clip: true
                    
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.rightMargin: 15 // Espaço para a scrollbar
                        spacing: 25
                        
                        RowLayout {
                            Layout.fillWidth: true
                            Text { text: "👥 Equipe e Gestão"; font.pixelSize: 18; font.bold: true; color: Theme.deskText }
                            Item { Layout.fillWidth: true }
                            Text { text: "Gerencie os responsáveis pela estação"; font.pixelSize: 11; color: Theme.deskTextDim }
                        }
                        
                        // Função helper para criar cartões de membros
                        component MemberCard : Rectangle {
                            property string title: ""
                            property string section: ""
                            property string memberKey: ""
                            property string icon: ""
                            Layout.fillWidth: true
                            implicitHeight: 160
                            radius: 4
                            color: Theme.deskPanel
                            border.color: Theme.deskBorder
                            border.width: 1
                            
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 15
                                spacing: 15
                                
                                RowLayout {
                                    spacing: 8
                                    Text { text: icon; font.pixelSize: 14 }
                                    Text { text: title; font.pixelSize: 13; font.bold: true; color: Theme.deskText }
                                }
                                
                                GridLayout {
                                    columns: 2
                                    rowSpacing: 12
                                    columnSpacing: 20
                                    Layout.fillWidth: true
                                    
                                    ColumnLayout {
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 4
                                        Text { text: "Nome Completo"; font.pixelSize: 12; color: Theme.deskTextDim; font.bold: true }
                                        TextField {
                                            id: nameField
                                            Layout.fillWidth: true
                                            placeholderText: "Nome do responsável"
                                            text: stationRoot.profile.equipe?.[memberKey]?.nome || ""
                                            onTextEdited: updateField("equipe", memberKey + ".nome", text)
                                            background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                            color: Theme.deskText; font.pixelSize: 12
                                            height: 32
                                        }
                                    }
                                    
                                    ColumnLayout {
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 4
                                        Text { text: "Telefone / WhatsApp"; font.pixelSize: 12; color: Theme.deskTextDim; font.bold: true }
                                        TextField {
                                            Layout.fillWidth: true
                                            placeholderText: "(00) 00000-0000"
                                            text: stationRoot.profile.equipe?.[memberKey]?.telefone || ""
                                            onTextEdited: updateField("equipe", memberKey + ".telefone", text)
                                            background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                            color: Theme.deskText; font.pixelSize: 12
                                            height: 32
                                        }
                                    }
                                    
                                    ColumnLayout {
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 4
                                        Text { text: "E-mail de Contato"; font.pixelSize: 12; color: Theme.deskTextDim; font.bold: true }
                                        TextField {
                                            Layout.fillWidth: true
                                            placeholderText: "email@estacao.com.br"
                                            text: stationRoot.profile.equipe?.[memberKey]?.email || ""
                                            onTextEdited: updateField("equipe", memberKey + ".email", text)
                                            background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                            color: Theme.deskText; font.pixelSize: 12
                                            height: 32
                                        }
                                    }
                                    
                                    ColumnLayout {
                                        Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 4
                                        Text { text: "Cargo / Função"; font.pixelSize: 12; color: Theme.deskTextDim; font.bold: true }
                                        TextField {
                                            Layout.fillWidth: true
                                            placeholderText: "Ex: Diretor Geral"
                                            text: stationRoot.profile.equipe?.[memberKey]?.cargo || ""
                                            onTextEdited: updateField("equipe", memberKey + ".cargo", text)
                                            background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                            color: Theme.deskText; font.pixelSize: 12
                                            height: 32
                                        }
                                    }
                                }
                            }
                        }

                        // 1. Diretor Geral
                        MemberCard {
                            title: "Diretor / Proprietário"
                            memberKey: "diretor"
                            icon: "👔"
                        }
                        
                        // 2. Diretor de Programação
                        MemberCard {
                            title: "Diretor de Programação"
                            memberKey: "diretor_programacao"
                            icon: "📝"
                        }
                        
                        // 3. Contato Comercial
                        MemberCard {
                            title: "Gestão Comercial"
                            memberKey: "contato_comercial"
                            icon: "💼"
                        }
                        
                        // 4. Locutores
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 180
                            radius: 4
                            color: Theme.deskPanel
                            border.color: Theme.deskBorder
                            border.width: 1
                            
                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 15
                                spacing: 12
                                
                                RowLayout {
                                    spacing: 8
                                    Text { text: "🎙️"; font.pixelSize: 14 }
                                    Text { text: "Locutores Principais"; font.pixelSize: 13; font.bold: true; color: Theme.deskText }
                                    Item { Layout.fillWidth: true }
                                    Text { text: "Um por linha"; font.pixelSize: 12; color: Theme.deskTextDim }
                                }
                                
                                TextArea {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    placeholderText: "Digite os nomes artísticos..."
                                    text: (stationRoot.profile.equipe?.locutores || []).join("\n")
                                    onTextChanged: {
                                        if (activeFocus) {
                                            var list = text.split("\n").filter(function(line) { return line.trim() !== ""; });
                                            updateField("equipe", "locutores", list)
                                        }
                                    }
                                    background: Rectangle { radius: 4; color: Theme.deskBase; border.color: Theme.deskBorder }
                                    color: Theme.deskText
                                    font.pixelSize: 12
                                    selectByMouse: true
                                }
                            }
                        }

                        // 5. Contato Técnico
                        MemberCard {
                            title: "Responsável Técnico / TI"
                            memberKey: "contato_tecnico"
                            icon: "🔧"
                        }
                        
                        Item { Layout.preferredHeight: 20 }
                    }
                }
            }
        }
    }
    
    // ════════════════════════════════════════════════════════════════════════
    // CONNECTIONS (Diálogos nativos via Backend Python)
    // ════════════════════════════════════════════════════════════════════════
    
    Connections {
        target: Backend
        function onLogoFileSelected(path) {
            updateField("identidade", "logo_principal", path)
        }
    }
}
