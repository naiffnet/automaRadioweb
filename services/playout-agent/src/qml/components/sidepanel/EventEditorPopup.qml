import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

import "../.."

Popup {
    id: eventPopup
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    anchors.centerIn: Overlay.overlay
    width: 900
    height: 680

    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES E DADOS
    // ═══════════════════════════════════════════════════════════
    property var eventData: null
    property int editIndex: -1 // -1 = Novo

    signal eventSaved(var event)

    function openWithEvent(index, data) {
        editIndex = index
        eventData = data || {}
        
        // Popula campos
        nameField.text = eventData.name || ""
        useCustomName.checked = !!eventData.name
        
        // Ação
        if (eventData.action === "tts") actionCombo.currentIndex = 1
        else if (eventData.action === "command") actionCombo.currentIndex = 2
        else actionCombo.currentIndex = 0 // default play_file
        
        if (actionCombo.currentIndex === 0) pathField.text = eventData.params?.path || ""
        else if (actionCombo.currentIndex === 1) pathField.text = eventData.params?.text || ""
        else pathField.text = eventData.params?.command || ""
        
        // Dias da Semana (Default: Todos)
        var w = eventData.weekdays
        if (!w) w = [0,1,2,3,4,5,6] // Default all if invalid
        for(var i=0; i<7; i++) weekdayRepeater.itemAt(i).isSelected = w.includes(i)
        
        // Horários (Grid 24h)
        // Limpa tudo
        for(var h=0; h<24; h++) hourRepeater.itemAt(h).isSelected = false
        
        var times = eventData.times || []
        if (times.length === 0 && eventData.time) times.push(eventData.time)
        
        if (!eventData.is_24h) {
            // Seta os salvos apenas se não for regra automática de 24h
            times.forEach(function(t) {
                var parts = t.split(":")
                var hour = parseInt(parts[0])
                if (!isNaN(hour) && hour >= 0 && hour < 24) {
                    hourRepeater.itemAt(hour).isSelected = true
                }
            })
        }
        
        // Seta os minutos e segundos do primeiro horário (se houver)
        if (times.length > 0) {
            var firstTime = times[0]
            var parts = firstTime.split(":")
            if (parts.length >= 2) {
                minuteField.text = parts[1]
            }
            if (parts.length >= 3) {
                secondField.text = parts[2]
            } else {
                secondField.text = "00"
            }
        } else {
            minuteField.text = "00"
            secondField.text = "00"
        }
        
        // Advanced
        // priorityGroup handled by radio buttons directly
        if (eventData.priority === "high") radioHard.checked = true
        else radioSoft.checked = true
        
        maxWaitCheck.checked = eventData.use_max_wait || false
        maxWaitField.text = eventData.max_wait_time || "00:05:00"
        discardCombo.currentIndex = (eventData.action_after_wait === "append" ? 1 : 0)
        lockCheck.checked = eventData.lock_controls || false
        
        // Validity
        startDateField.text = eventData.start_date || new Date().toISOString().slice(0,10)
        hasExpiryCheck.checked = eventData.has_expiry || false
        expiryDateField.text = eventData.expiry_date || ""
        
        // Intervalo de Repetição
        var savedInterval = eventData.repeat_interval || 0
        var intervalValues = [0, 5, 10, 15, 30]
        for (var idx = 0; idx < intervalRepeater.count; idx++) {
            if (intervalRepeater.itemAt(idx).intervalValue === savedInterval) {
                intervalRepeater.itemAt(idx).checked = true
                break
            }
        }
        
        open()
    }

    function save() {
        // Validação Básica
        if (categoryCombo.currentIndex !== 2 && actionCombo.currentIndex === 0 && pathField.text === "") {
            console.error("Caminho do arquivo obrigatório")
            return
        }

        // Coletar Horários Selecionados
        var selectedHours = []
        for(var h=0; h<24; h++) {
            if (hourRepeater.itemAt(h).isSelected) {
                selectedHours.push(h)
            }
        }
        
        var is24h = (selectedHours.length === 0)
        
        // Configurações Comuns
        var minuteVal = parseInt(minuteField.text) || 0
        if (minuteVal > 59 || minuteVal < 0) minuteVal = 0
        var secondVal = secondField.text.padStart(2, '0')
        if (parseInt(secondVal) > 59 || parseInt(secondVal) < 0 || isNaN(parseInt(secondVal))) secondVal = "00"
        
        var intervalMinutes = 0
        for (var i = 0; i < intervalRepeater.count; i++) {
            if (intervalRepeater.itemAt(i).checked) {
                intervalMinutes = intervalRepeater.itemAt(i).intervalValue
                break
            }
        }
        
        var selectedDays = []
        for(var d=0; d<7; d++) {
            if (weekdayRepeater.itemAt(d).isSelected) {
                var pDay = (d === 0) ? 6 : d - 1
                selectedDays.push(pDay)
            }
        }

        if (is24h) {
            // Se for de 24h, popula com TODAS as 24 horas em um único evento
            var allTimes = []
            for (var h = 0; h < 24; h++) {
                if (intervalMinutes === 0) {
                    allTimes.push(String(h).padStart(2, '0') + ":" + String(minuteVal).padStart(2, '0') + ":" + secondVal)
                } else {
                    for (var m = minuteVal; m < 60; m += intervalMinutes) {
                        allTimes.push(String(h).padStart(2, '0') + ":" + String(m).padStart(2, '0') + ":" + secondVal)
                    }
                }
            }

            var newEvent = {
                id: (editIndex !== -1) ? eventData.id : (Date.now().toString(36) + Math.random().toString(36).substring(2)),
                name: useCustomName.checked ? nameField.text : "",
                category: ["playlist", "comercial", "noticias", "vinhetas"][categoryCombo.currentIndex],
                action: categoryCombo.currentIndex === 2 ? "radio_ia" : ["play_file", "tts", "command"][actionCombo.currentIndex],
                params: {},
                times: allTimes,
                weekdays: selectedDays,
                repeat_interval: intervalMinutes,
                priority: radioHard.checked ? "high" : "low",
                start_date: startDateField.text,
                has_expiry: hasExpiryCheck.checked,
                expiry_date: expiryDateField.text,
                use_max_wait: maxWaitCheck.checked,
                max_wait_time: maxWaitField.text,
                action_after_wait: ["discard", "append"][discardCombo.currentIndex],
                lock_controls: lockCheck.checked,
                enabled: true,
                is_24h: true
            }

            if (newEvent.action === "play_file") newEvent.params.path = pathField.text
            else if (newEvent.action === "tts") newEvent.params.text = pathField.text
            else newEvent.params.command = pathField.text
            
            if (!newEvent.name) {
                if (categoryCombo.currentIndex === 2) {
                    var station = (Backend && Backend.stationName) ? Backend.stationName : "Radio"
                    newEvent.name = "Noticias " + station
                } else if (newEvent.action === "play_file") {
                    var filepath = pathField.text
                    if (filepath) {
                        var base = filepath.replace(/\\/g, '/').split('/').pop()
                        var lastDot = base.lastIndexOf('.')
                        if (lastDot !== -1) base = base.substring(0, lastDot)
                        newEvent.name = base || "Reproduzir Arquivo"
                    } else {
                        newEvent.name = "Reproduzir Arquivo"
                    }
                } else if (newEvent.action === "tts") {
                    newEvent.name = "Anúncio de Voz"
                } else {
                    newEvent.name = "Comando Sistema"
                }
            }

            if (Backend) {
                if (editIndex !== -1) Backend.updateEvent(editIndex, newEvent)
                else Backend.addEvent(newEvent)
            }
        } else {
            // Lógica antiga de réplicas para quando o usuário selecionou horas manualmente
            selectedHours.forEach(function(h, idx) {
                var hourTimes = []
                if (intervalMinutes === 0) {
                    hourTimes.push(String(h).padStart(2, '0') + ":" + String(minuteVal).padStart(2, '0') + ":" + secondVal) 
                } else {
                    for (var m = minuteVal; m < 60; m += intervalMinutes) {
                        hourTimes.push(String(h).padStart(2, '0') + ":" + String(m).padStart(2, '0') + ":" + secondVal)
                    }
                }

                var newEvent = {
                    id: (idx === 0 && editIndex !== -1) ? eventData.id : (Date.now().toString(36) + Math.random().toString(36).substring(2) + idx),
                    name: useCustomName.checked ? nameField.text : "",
                    category: ["playlist", "comercial", "noticias", "vinhetas"][categoryCombo.currentIndex],
                    action: categoryCombo.currentIndex === 2 ? "radio_ia" : ["play_file", "tts", "command"][actionCombo.currentIndex],
                    params: {},
                    times: hourTimes,
                    weekdays: selectedDays,
                    repeat_interval: intervalMinutes,
                    priority: radioHard.checked ? "high" : "low",
                    start_date: startDateField.text,
                    has_expiry: hasExpiryCheck.checked,
                    expiry_date: expiryDateField.text,
                    use_max_wait: maxWaitCheck.checked,
                    max_wait_time: maxWaitField.text,
                    action_after_wait: ["discard", "append"][discardCombo.currentIndex],
                    lock_controls: lockCheck.checked,
                    enabled: true,
                    is_24h: false
                }

                if (newEvent.action === "play_file") newEvent.params.path = pathField.text
                else if (newEvent.action === "tts") newEvent.params.text = pathField.text
                else newEvent.params.command = pathField.text
                
                if (!newEvent.name) {
                    if (categoryCombo.currentIndex === 2) {
                        var station = (Backend && Backend.stationName) ? Backend.stationName : "Radio"
                        newEvent.name = "Noticias " + station
                    } else if (newEvent.action === "play_file") {
                        var filepath = pathField.text
                        if (filepath) {
                            var base = filepath.replace(/\\/g, '/').split('/').pop()
                            var lastDot = base.lastIndexOf('.')
                            if (lastDot !== -1) base = base.substring(0, lastDot)
                            newEvent.name = base || "Reproduzir Arquivo"
                        } else {
                            newEvent.name = "Reproduzir Arquivo"
                        }
                    } else if (newEvent.action === "tts") {
                        newEvent.name = "Anúncio de Voz"
                    } else {
                        newEvent.name = "Comando Sistema"
                    }
                }

                if (Backend) {
                    if (idx === 0 && editIndex !== -1) {
                        Backend.updateEvent(editIndex, newEvent)
                    } else {
                        Backend.addEvent(newEvent)
                    }
                }
            })
        }

        close()
    }

    // ═══════════════════════════════════════════════════════════
    // ESTILO & FUNDO
    // ═══════════════════════════════════════════════════════════
    background: Rectangle {
        color: Theme.deskBase
        border.color: Theme.deskBorder
        radius: 6
        layer.enabled: true // Sombra suave
    }
    
    enter: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200 }
            NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 200; easing.type: Easing.OutCubic }
        }
    }
    
    // ═══════════════════════════════════════════════════════════
    // LAYOUT PRINCIPAL
    // ═══════════════════════════════════════════════════════════
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 0

        // HEADER
        Rectangle {
            Layout.fillWidth: true
            height: 50
            color: Theme.deskPanelDark
            
            // Faixa azul (psicologia: confiança, profissionalismo)
            Rectangle { 
                width: 4; height: 24
                color: "#4488ff"
                anchors.left: parent.left
                anchors.leftMargin: 20
                anchors.verticalCenter: parent.verticalCenter
                radius: 2
            }

            Text {
                anchors.left: parent.left; anchors.leftMargin: 35
                anchors.verticalCenter: parent.verticalCenter
                text: editIndex === -1 ? "📅 NOVO AGENDAMENTO" : "✏️ EDITAR AGENDAMENTO"
                color: Theme.deskText
                font.family: "Segoe UI"
                font.bold: true
                font.pixelSize: 14
                font.letterSpacing: 0.5
            }
            
            // Botão Fechar
             Text {
                anchors.right: parent.right; anchors.rightMargin: 20
                anchors.verticalCenter: parent.verticalCenter
                text: "✕"
                color: Theme.deskTextDim
                font.pixelSize: 18
                MouseArea { anchors.fill: parent; onClicked: eventPopup.close(); cursorShape: Qt.PointingHandCursor }
            }
            
            // Linha inferior
            Rectangle { width: parent.width; height: 1; color: Theme.deskBorder; anchors.bottom: parent.bottom }
        }

        // BODY 
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            
            // ═══════════════════════════════════════════════════
            // COLUNA 1: IDENTIFICAÇÃO E REGRAS (40%)
            // ═══════════════════════════════════════════════════
            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: parent.width * 0.4
                color: Theme.deskBase
                
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 20
                    // 0. CATEGORIA DO EVENTO
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Label {
                            text: "CATEGORIA"
                            color: Theme.deskText
                            font.bold: true
                            font.pixelSize: 12
                        }

                        ComboBox {
                            id: categoryCombo
                            Layout.fillWidth: true
                            Layout.preferredHeight: 40
                            model: ["📻 Playlist", "📢 Comercial", "📰 Notícias", "🎵 Vinhetas"]

                            background: Rectangle {
                                color: categoryCombo.hovered ? Qt.lighter(Theme.deskBase, 1.15) : Theme.deskBase
                                radius: 6
                                border.color: categoryCombo.pressed ? "#4488ff" : (categoryCombo.hovered ? Theme.deskTextDim : Theme.deskBorder)
                                border.width: categoryCombo.pressed ? 2 : 1
                                
                                Behavior on color { ColorAnimation { duration: 150 } }
                                Behavior on border.color { ColorAnimation { duration: 150 } }
                            }

                            contentItem: Text {
                                leftPadding: 12
                                text: categoryCombo.displayText
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                color: Theme.deskText
                                verticalAlignment: Text.AlignVCenter
                            }

                            indicator: Rectangle {
                                x: categoryCombo.width - 32
                                anchors.verticalCenter: parent.verticalCenter
                                width: 20; height: 20
                                radius: 4
                                color: categoryCombo.hovered ? Qt.rgba(1,1,1,0.08) : "transparent"
                                
                                Text {
                                    anchors.centerIn: parent
                                    text: "▼"
                                    color: categoryCombo.hovered ? Theme.deskText : Theme.deskTextDim
                                    font.pixelSize: 12
                                    
                                    Behavior on color { ColorAnimation { duration: 150 } }
                                }
                            }

                            delegate: ItemDelegate {
                                width: categoryCombo.width
                                height: 34
                                highlighted: categoryCombo.highlightedIndex === index

                                contentItem: Text {
                                    text: modelData
                                    font.pixelSize: 13
                                    color: parent.highlighted ? "#ffffff" : Theme.deskText
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                    // Adiciona um pequeno brilho quando selecionado
                                    font.bold: categoryCombo.currentIndex === index
                                }

                                background: Rectangle {
                                    color: parent.highlighted ? "#4488ff" : (parent.hovered ? Qt.rgba(1,1,1,0.05) : "transparent")
                                    radius: 4
                                    anchors.margins: 4
                                    
                                    Behavior on color { ColorAnimation { duration: 100 } }
                                }
                            }

                            popup: Popup {
                                y: categoryCombo.height + 6
                                width: categoryCombo.width
                                implicitHeight: Math.min(contentItem.implicitHeight + 16, 220)
                                padding: 6

                                enter: Transition {
                                    ParallelAnimation {
                                        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 150 }
                                        NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 150; easing.type: Easing.OutCubic }
                                    }
                                }

                                contentItem: ListView {
                                    clip: true
                                    implicitHeight: contentHeight
                                    model: categoryCombo.popup.visible ? categoryCombo.delegateModel : null
                                    currentIndex: categoryCombo.highlightedIndex
                                    spacing: 2
                                }

                                background: Rectangle {
                                    color: Theme.deskPanelDark
                                    border.color: Theme.deskBorder
                                    radius: 8
                                }
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            color: Theme.deskTextDim
                            font.pixelSize: 12
                            text: {
                                switch(categoryCombo.currentIndex) {
                                    case 0: return "Substitui ou adiciona à fila de reprodução."
                                    case 1: return "Reproduz comerciais em overlay."
                                    case 2: return "Gera locução de notícias via IA."
                                    case 3: return "Toca vinhetas sem interromper."
                                    default: return ""
                                }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }

                    // 1. O QUE (AÇÃO)
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 8
                        visible: categoryCombo.currentIndex !== 2
                        Label { text: "O QUE EXECUTAR"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                        
                        ComboBox {
                            id: actionCombo
                            Layout.fillWidth: true
                            Layout.preferredHeight: 40
                            model: categoryCombo.currentIndex === 2 ? ["🎙️ Locução Radio IA"] : ["🎵 Reproduzir Áudio", "🗣️ Falar Texto (TTS)", "💻 Comando Sistema"]
                            enabled: categoryCombo.currentIndex !== 2

                            background: Rectangle {
                                color: actionCombo.enabled ? (actionCombo.hovered ? Qt.lighter(Theme.deskBase, 1.15) : Theme.deskBase) : Theme.deskPanelDark
                                radius: 6
                                border.color: actionCombo.pressed ? "#4488ff" : (actionCombo.hovered ? Theme.deskTextDim : Theme.deskBorder)
                                border.width: actionCombo.pressed ? 2 : 1
                                opacity: actionCombo.enabled ? 1 : 0.5
                                
                                Behavior on color { ColorAnimation { duration: 150 } }
                                Behavior on border.color { ColorAnimation { duration: 150 } }
                            }

                            contentItem: Text {
                                leftPadding: 12
                                text: actionCombo.displayText
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                color: actionCombo.enabled ? Theme.deskText : Theme.deskTextDim
                                verticalAlignment: Text.AlignVCenter
                            }

                            indicator: Rectangle {
                                x: actionCombo.width - 32
                                anchors.verticalCenter: parent.verticalCenter
                                width: 20; height: 20
                                radius: 4
                                color: actionCombo.hovered ? Qt.rgba(1,1,1,0.08) : "transparent"
                                visible: actionCombo.enabled
                                
                                Text {
                                    anchors.centerIn: parent
                                    text: "▼"
                                    color: actionCombo.hovered ? Theme.deskText : Theme.deskTextDim
                                    font.pixelSize: 12
                                }
                            }

                            delegate: ItemDelegate {
                                width: actionCombo.width
                                height: 34
                                highlighted: actionCombo.highlightedIndex === index

                                contentItem: Text {
                                    text: modelData
                                    font.pixelSize: 13
                                    color: parent.highlighted ? "#ffffff" : Theme.deskText
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                    font.bold: actionCombo.currentIndex === index
                                }

                                background: Rectangle {
                                    color: parent.highlighted ? "#4488ff" : (parent.hovered ? Qt.rgba(1,1,1,0.05) : "transparent")
                                    radius: 4
                                    anchors.margins: 4
                                    
                                    Behavior on color { ColorAnimation { duration: 100 } }
                                }
                            }

                            popup: Popup {
                                y: actionCombo.height + 6
                                width: actionCombo.width
                                implicitHeight: Math.min(contentItem.implicitHeight + 16, 220)
                                padding: 6

                                enter: Transition {
                                    ParallelAnimation {
                                        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 150 }
                                        NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 150; easing.type: Easing.OutCubic }
                                    }
                                }

                                contentItem: ListView {
                                    clip: true
                                    implicitHeight: contentHeight
                                    model: actionCombo.popup.visible ? actionCombo.delegateModel : null
                                    currentIndex: actionCombo.highlightedIndex
                                    spacing: 2
                                }

                                background: Rectangle {
                                    color: Theme.deskPanelDark
                                    border.color: Theme.deskBorder
                                    radius: 8
                                }
                            }
                        }
                        
                        RowLayout {
                            Layout.fillWidth: true; spacing: 5
                            visible: categoryCombo.currentIndex !== 2 // Oculta para Notícias IA
                            
                            TextField {
                                id: pathField
                                Layout.fillWidth: true
                                placeholderText: actionCombo.currentIndex === 0 ? "Caminho do arquivo..." : "Texto ou Comando..."
                                color: Theme.deskText
                                background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                            }
                            Button {
                                text: "📂"
                                visible: actionCombo.currentIndex === 0
                                onClicked: { if (Backend) Backend.openEventFileDialog() }
                                background: Rectangle { color: Theme.deskHover; radius: 4; border.color: Theme.deskBorder }
                                Layout.preferredWidth: 30
                            }
                        }
                    }

                    // 2. QUANDO (SEMANA)
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 8
                        Label { text: "DIAS DA SEMANA"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                        
                        RowLayout {
                            spacing: 4
                            Repeater {
                                id: weekdayRepeater
                                model: ["D", "S", "T", "Q", "Q", "S", "S"]
                                
                                Button {
                                    id: wdBtn
                                    property bool isSelected: true
                                    text: modelData
                                    Layout.preferredWidth: 30; Layout.preferredHeight: 30
                                    
                                    // Azul (psicologia: estabilidade, confiança)
                                    background: Rectangle {
                                        color: wdBtn.isSelected ? "#3377dd" : "transparent"
                                        border.color: wdBtn.isSelected ? "#3377dd" : Theme.deskBorder
                                        radius: 4
                                    }
                                    contentItem: Text { 
                                        text: wdBtn.text
                                        color: wdBtn.isSelected ? "#fff" : Theme.deskTextDim 
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                    onClicked: isSelected = !isSelected
                                }
                            }
                        }
                         RowLayout {
                            Text { text: "Selecionar: "; color: Theme.deskTextDim; font.pixelSize: 12 }
                            Text { 
                                text: "Todos"; color: Theme.nextUp; font.pixelSize: 12; font.underline: true
                                MouseArea { anchors.fill: parent; onClicked: { for(var i=0;i<7;i++) weekdayRepeater.itemAt(i).isSelected = true } } 
                            }
                            Text { text: " | "; color: Theme.deskTextDim; font.pixelSize: 12 }
                            Text { 
                                text: "Nenhum"; color: Theme.deskTextDim; font.pixelSize: 12; font.underline: true 
                                MouseArea { anchors.fill: parent; onClicked: { for(var i=0;i<7;i++) weekdayRepeater.itemAt(i).isSelected = false } } 
                            }
                        }
                    }

                    // 3. PRIORIDADE
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 8
                        Label { text: "PRIORIDADE E CONFLITO"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                        
                        ButtonGroup { id: priorityGroup }
                        
                        RowLayout {
                            spacing: 15
                            // Verde (psicologia: seguro, calmo, não-intrusivo)
                            RadioButton { 
                                id: radioSoft; text: "Início Suave (Fila)"; checked: true; ButtonGroup.group: priorityGroup 
                                indicator: Rectangle {
                                    implicitWidth: 18; implicitHeight: 18
                                    x: radioSoft.leftPadding; y: parent.height / 2 - height / 2
                                    radius: 9
                                    color: "transparent"
                                    border.color: radioSoft.checked ? Theme.nextUp : Theme.deskBorder
                                    border.width: 2
                                    Rectangle {
                                        width: 10; height: 10; x: 4; y: 4; radius: 5
                                        color: Theme.nextUp
                                        visible: radioSoft.checked
                                    }
                                }
                                contentItem: Text { text: parent.text; color: radioSoft.checked ? Theme.nextUp : Theme.deskTextDim; font.pixelSize: 11; leftPadding: 26; verticalAlignment: Text.AlignVCenter }
                            }
                            // Laranja (psicologia: urgência, ação, alerta)
                            RadioButton { 
                                id: radioHard; text: "Início Forçado (Imediato)"; ButtonGroup.group: priorityGroup 
                                indicator: Rectangle {
                                    implicitWidth: 18; implicitHeight: 18
                                    x: radioHard.leftPadding; y: parent.height / 2 - height / 2
                                    radius: 9
                                    color: "transparent"
                                    border.color: radioHard.checked ? "#ff8833" : Theme.deskBorder
                                    border.width: 2
                                    Rectangle {
                                        width: 10; height: 10; x: 4; y: 4; radius: 5
                                        color: "#ff8833"
                                        visible: radioHard.checked
                                    }
                                }
                                contentItem: Text { text: parent.text; color: radioHard.checked ? "#ff8833" : Theme.deskTextDim; font.pixelSize: 11; leftPadding: 26; verticalAlignment: Text.AlignVCenter }
                            }
                        }

                        CheckBox {
                            id: lockCheck
                            text: "Bloquear controles durante execução"
                            indicator: Rectangle {
                                implicitWidth: 18; implicitHeight: 18
                                x: lockCheck.leftPadding; y: parent.height / 2 - height / 2
                                radius: 3
                                color: lockCheck.checked ? Theme.nextUp : "transparent"
                                border.color: lockCheck.checked ? Theme.nextUp : Theme.deskBorder
                                border.width: 2
                                Text {
                                    anchors.centerIn: parent
                                    text: "✓"; color: "#fff"; font.pixelSize: 12; font.bold: true
                                    visible: lockCheck.checked
                                }
                            }
                            contentItem: Text { text: parent.text; color: Theme.deskTextDim; font.pixelSize: 11; leftPadding: 26; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                    
                    Item { Layout.fillHeight: true } // Spacer
                }
            }
            
            // Separador Vert
            Rectangle { width: 1; Layout.fillHeight: true; color: Theme.deskBorder }

            // ═══════════════════════════════════════════════════
            // COLUNA 2: GRADE DE HORÁRIOS (60%)
            // ═══════════════════════════════════════════════════
            Rectangle {
                Layout.fillHeight: true
                Layout.fillWidth: true
                color: Theme.deskBase
                
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 25
                    spacing: 20
                    
                    // 1. GRID 24 HORAS
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 10
                        
                        // Header com input de minuto
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 15
                            
                            Label { text: "GRADE HORÁRIA"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
                            
                            Item { Layout.fillWidth: true }
                            
                            RowLayout {
                                spacing: 6
                                Text { text: "Min:"; color: Theme.deskTextDim; font.pixelSize: 11; verticalAlignment: Text.AlignVCenter }
                                Rectangle {
                                    width: 44; height: 28
                                    color: Theme.deskBase; radius: 4; border.color: Theme.deskBorder
                                    TextField {
                                        id: minuteField
                                        anchors.fill: parent; anchors.margins: 1
                                        text: "00"
                                        color: Theme.deskText; font.pixelSize: 12; font.bold: true
                                        background: null
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                        validator: IntValidator { bottom: 0; top: 59 }
                                        maximumLength: 2
                                        inputMethodHints: Qt.ImhDigitsOnly
                                        selectByMouse: true
                                    }
                                }
                                Text { text: "Seg:"; color: Theme.deskTextDim; font.pixelSize: 11; verticalAlignment: Text.AlignVCenter }
                                Rectangle {
                                    width: 44; height: 28
                                    color: Theme.deskBase; radius: 4; border.color: Theme.deskBorder
                                    TextField {
                                        id: secondField
                                        anchors.fill: parent; anchors.margins: 1
                                        text: "00"
                                        color: Theme.deskText; font.pixelSize: 12; font.bold: true
                                        background: null
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                        validator: IntValidator { bottom: 0; top: 59 }
                                        maximumLength: 2
                                        inputMethodHints: Qt.ImhDigitsOnly
                                        selectByMouse: true
                                    }
                                }
                                Text { text: "(00-59)"; color: Theme.deskTextDim; font.pixelSize: 11 }
                            }
                        }
                        
                        GridLayout {
                            columns: 6
                            rowSpacing: 8
                            columnSpacing: 8
                            
                            Repeater {
                                id: hourRepeater
                                model: 24
                                
                                Button {
                                    id: hrBtn
                                    property bool isSelected: false
                                    text: String(index).padStart(2, '0') + "h"
                                    Layout.preferredWidth: 60
                                    Layout.preferredHeight: 35
                                    
                                    background: Rectangle {
                                        color: hrBtn.isSelected ? Theme.nextUp : Theme.deskPanelDark
                                        border.color: hrBtn.isSelected ? Theme.nextUp : Theme.deskBorder
                                        radius: 4
                                        // Brilho sutil se selecionado
                                        layer.enabled: hrBtn.isSelected
                                        layer.effect: Rectangle { color: Theme.nextUp; opacity: 0.3 }
                                    }
                                    contentItem: Text {
                                        text: hrBtn.text
                                        color: hrBtn.isSelected ? "#fff" : Theme.deskText
                                        font.bold: hrBtn.isSelected
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                    onClicked: isSelected = !isSelected
                                }
                            }
                        }
                        
                        // INTERVALO DE REPETIÇÃO
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            Layout.topMargin: 5
                            
                            Text { 
                                text: "Repetir a cada:" 
                                color: Theme.deskTextDim 
                                font.pixelSize: 11 
                                verticalAlignment: Text.AlignVCenter
                            }
                            
                            ButtonGroup { id: intervalGroup }
                            
                            Repeater {
                                id: intervalRepeater
                                model: [
                                    { label: "Única", value: 0 },
                                    { label: "5 min", value: 5 },
                                    { label: "10 min", value: 10 },
                                    { label: "15 min", value: 15 },
                                    { label: "30 min", value: 30 }
                                ]
                                
                                Button {
                                    id: intBtn
                                    property int intervalValue: modelData.value
                                    property bool isSelected: index === 0  // Default: Única
                                    text: modelData.label
                                    Layout.preferredHeight: 28
                                    Layout.preferredWidth: index === 0 ? 50 : 55
                                    
                                    ButtonGroup.group: intervalGroup
                                    checkable: true
                                    checked: index === 0
                                    
                                    background: Rectangle {
                                        color: intBtn.checked ? Theme.deskText : Theme.deskPanelDark
                                        border.color: intBtn.checked ? Theme.deskText : Theme.deskBorder
                                        radius: 4
                                    }
                                    contentItem: Text {
                                        text: intBtn.text
                                        color: intBtn.checked ? "#000" : Theme.deskText
                                        font.bold: intBtn.checked
                                        font.pixelSize: 12
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }
                        }
                    }
                    
                    // Separador
                    Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }
                    
                    // 2. VIGÊNCIA E ESPERA
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 20
                        
                        // Vigência
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 8
                            Label { text: "PERÍODO DE VIGÊNCIA"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                            
                            // Data de Início
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                
                                Text { 
                                    text: "Início:" 
                                    color: Theme.deskTextDim 
                                    font.pixelSize: 11 
                                    Layout.preferredWidth: 70
                                }
                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 32
                                    color: Theme.deskBase
                                    radius: 4
                                    border.color: Theme.deskBorder
                                    TextField { 
                                        id: startDateField
                                        anchors.fill: parent
                                        anchors.margins: 1
                                        placeholderText: "AAAA-MM-DD"
                                        placeholderTextColor: Theme.deskTextDim
                                        color: Theme.deskText
                                        font.pixelSize: 11
                                        background: null
                                        leftPadding: 8
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }
                            
                            // Data de Expiração
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                
                                CheckBox { 
                                    id: hasExpiryCheck
                                    checked: false
                                    Layout.preferredWidth: 70
                                    indicator: Rectangle {
                                        implicitWidth: 14; implicitHeight: 14
                                        x: 0; y: parent.height / 2 - height / 2
                                        radius: 3
                                        color: hasExpiryCheck.checked ? Theme.nextUp : "transparent"
                                        border.color: hasExpiryCheck.checked ? Theme.nextUp : Theme.deskBorder
                                        border.width: 2
                                        Text { 
                                            anchors.centerIn: parent
                                            text: "✓"
                                            color: "#fff"
                                            font.pixelSize: 11
                                            font.bold: true
                                            visible: hasExpiryCheck.checked 
                                        }
                                    }
                                    contentItem: Text { 
                                        text: "Expira:" 
                                        color: Theme.deskTextDim 
                                        font.pixelSize: 11 
                                        leftPadding: 18
                                        verticalAlignment: Text.AlignVCenter 
                                    }
                                }
                                Rectangle {
                                    Layout.fillWidth: true
                                    height: 32
                                    color: hasExpiryCheck.checked ? Theme.deskBase : Theme.deskPanelDark
                                    radius: 4
                                    border.color: Theme.deskBorder
                                    opacity: hasExpiryCheck.checked ? 1 : 0.5
                                    TextField { 
                                        id: expiryDateField
                                        anchors.fill: parent
                                        anchors.margins: 1
                                        enabled: hasExpiryCheck.checked
                                        placeholderText: "AAAA-MM-DD"
                                        placeholderTextColor: Theme.deskTextDim
                                        color: Theme.deskText
                                        font.pixelSize: 11
                                        background: null
                                        leftPadding: 8
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }
                        }
                        
                        // Espera Máxima
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 5
                            Label { text: "REGRAS DE ESPERA"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                            
                            CheckBox { 
                                id: maxWaitCheck
                                indicator: Rectangle {
                                    implicitWidth: 16; implicitHeight: 16
                                    x: maxWaitCheck.leftPadding; y: parent.height / 2 - height / 2
                                    radius: 3; color: maxWaitCheck.checked ? Theme.nextUp : "transparent"
                                    border.color: maxWaitCheck.checked ? Theme.nextUp : Theme.deskBorder; border.width: 2
                                    Text { anchors.centerIn: parent; text: "✓"; color: "#fff"; font.pixelSize: 12; font.bold: true; visible: maxWaitCheck.checked }
                                }
                                contentItem: Text { text: "Tempo Máx. (Se ocupado)"; color: Theme.deskTextDim; font.pixelSize: 11; leftPadding: 22; verticalAlignment: Text.AlignVCenter }
                            }
                            
                            RowLayout {
                                enabled: maxWaitCheck.checked
                                opacity: enabled ? 1 : 0.5
                                spacing: 8
                                
                                Rectangle {
                                    Layout.preferredWidth: 80; height: 32
                                    color: Theme.deskBase; radius: 4; border.color: Theme.deskBorder
                                    TextField { 
                                        id: maxWaitField; anchors.fill: parent; anchors.margins: 1
                                        text: "00:05:00"; color: Theme.deskText; font.pixelSize: 11
                                        background: null; horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                                
                                ComboBox { 
                                    id: discardCombo
                                    model: ["Descartar", "Tocar Depois"] 
                                    Layout.preferredWidth: 120; Layout.preferredHeight: 32
                                    
                                    background: Rectangle {
                                        color: Theme.deskBase; radius: 4
                                        border.color: discardCombo.pressed ? Theme.nextUp : Theme.deskBorder
                                    }
                                    contentItem: Text {
                                        leftPadding: 10
                                        text: discardCombo.displayText
                                        color: Theme.deskText; font.pixelSize: 11
                                        verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
                                    }
                                    indicator: Text {
                                        x: discardCombo.width - width - 10; y: discardCombo.topPadding + (discardCombo.availableHeight - height) / 2
                                        text: "◇"; color: Theme.deskTextDim; font.pixelSize: 12
                                    }
                                    delegate: ItemDelegate {
                                        width: discardCombo.width; height: 30
                                        contentItem: Text { text: modelData; color: Theme.deskText; font.pixelSize: 11; verticalAlignment: Text.AlignVCenter }
                                        background: Rectangle { color: discardCombo.highlightedIndex === index ? Theme.deskHover : Theme.deskPanelDark }
                                    }
                                    popup: Popup {
                                        y: discardCombo.height; width: discardCombo.width; implicitHeight: contentItem.implicitHeight; padding: 1
                                        contentItem: ListView { clip: true; implicitHeight: contentHeight; model: discardCombo.popup.visible ? discardCombo.delegateModel : null; currentIndex: discardCombo.highlightedIndex }
                                        background: Rectangle { color: Theme.deskPanelDark; border.color: Theme.deskBorder; radius: 4 }
                                    }
                                }
                            }
                        }
                    }
                    
                    // 3. NOME
                     ColumnLayout {
                        Layout.fillWidth: true; spacing: 5
                        
                        CheckBox { 
                            id: useCustomName
                            indicator: Rectangle {
                                implicitWidth: 16; implicitHeight: 16
                                x: useCustomName.leftPadding; y: parent.height / 2 - height / 2
                                radius: 3; color: useCustomName.checked ? Theme.nextUp : "transparent"
                                border.color: useCustomName.checked ? Theme.nextUp : Theme.deskBorder; border.width: 2
                                Text { anchors.centerIn: parent; text: "✓"; color: "#fff"; font.pixelSize: 12; font.bold: true; visible: useCustomName.checked }
                            }
                            contentItem: Text { text: "Usar nome personalizado"; color: Theme.deskTextDim; font.pixelSize: 11; leftPadding: 22; verticalAlignment: Text.AlignVCenter }
                        }
                        Rectangle {
                            Layout.fillWidth: true; height: 36
                            color: useCustomName.checked ? Theme.deskBase : Theme.deskPanelDark
                            radius: 4; border.color: Theme.deskBorder
                            opacity: useCustomName.checked ? 1 : 0.5
                            TextField { 
                                id: nameField; anchors.fill: parent; anchors.margins: 1
                                enabled: useCustomName.checked
                                placeholderText: "Ex: Abertura Manhã..."; placeholderTextColor: Theme.deskTextDim
                                color: Theme.deskText; font.pixelSize: 12
                                background: null; leftPadding: 12
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                    
                    Item { Layout.fillHeight: true }
                }
            }
        }
        
        // FOOTER
        Rectangle {
            Layout.fillWidth: true
            height: 60
            color: Theme.deskBase
            border.color: Theme.deskBorder
            // Apenas borda superior
            Rectangle { width: parent.width; height: 1; color: Theme.deskBorder; anchors.top: parent.top }
            
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                spacing: 12
                
                Item { Layout.fillWidth: true }
                
                // Cancelar
                Button {
                    id: cancelBtn
                    text: "Cancelar"
                    Layout.preferredWidth: 110
                    Layout.preferredHeight: 40
                    Layout.alignment: Qt.AlignVCenter
                    
                    background: Rectangle { 
                        color: cancelBtn.hovered ? Qt.rgba(1,1,1,0.1) : "transparent"
                        border.color: cancelBtn.hovered ? Theme.deskText : Theme.deskBorder
                        border.width: 1
                        radius: 6
                        
                        Behavior on color { ColorAnimation { duration: 150 } }
                        Behavior on border.color { ColorAnimation { duration: 150 } }
                    }
                    contentItem: Text { 
                        text: cancelBtn.text
                        color: cancelBtn.hovered ? Theme.deskText : Theme.deskTextDim
                        font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        
                        Behavior on color { ColorAnimation { duration: 150 } }
                    }
                    onClicked: eventPopup.close()
                }
                
                // Salvar
                Button {
                    id: saveBtn
                    text: editIndex === -1 ? "✓  CRIAR" : "✓  SALVAR"
                    Layout.preferredWidth: 130
                    Layout.preferredHeight: 40
                    Layout.alignment: Qt.AlignVCenter
                    
                    background: Rectangle { 
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: saveBtn.pressed ? Qt.darker(Theme.nextUp, 1.15) : (saveBtn.hovered ? Qt.lighter(Theme.nextUp, 1.2) : Theme.nextUp) }
                            GradientStop { position: 1.0; color: saveBtn.pressed ? Qt.darker(Theme.nextUp, 1.3) : (saveBtn.hovered ? Theme.nextUp : Theme.nextUp) }
                        }
                        radius: 6
                        
                        // Brilho sutil no topo
                        Rectangle {
                            width: parent.width - 2; height: 1
                            anchors.top: parent.top; anchors.topMargin: 1
                            anchors.horizontalCenter: parent.horizontalCenter
                            color: Qt.rgba(1,1,1,0.15); radius: 1
                        }
                    }
                    contentItem: Text { 
                        text: saveBtn.text
                        color: "#ffffff"
                        font.bold: true
                        font.pixelSize: 13
                        font.letterSpacing: 0.5
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                    onClicked: save()
                }
            }
        }
    }
    
    Connections {
        target: Backend
        function onEventFileSelected(path) {
            pathField.text = path
            
            // Extrai o nome do arquivo (sem pastas e sem extensão)
            var base = path.replace(/\\/g, '/').split('/').pop()
            var lastDot = base.lastIndexOf('.')
            if (lastDot !== -1) base = base.substring(0, lastDot)
            
            // Se o nome personalizado estiver em branco ou contiver o nome genérico, preenche com o nome real do arquivo
            if (nameField.text === "" || nameField.text === "Reproduzir Arquivo") {
                nameField.text = base
            }
        }
    }
}
