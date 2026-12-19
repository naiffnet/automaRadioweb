/*
═══════════════════════════════════════════════════════════════════════════════
                         EVENTS TAB - Agendamento de Eventos
═══════════════════════════════════════════════════════════════════════════════

Aba do painel lateral que exibe os eventos agendados.
Agora integrada com o novo EventEditorPopup (V2).
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../.."

Rectangle {
    id: eventsTabRoot
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES PÚBLICAS
    // ═══════════════════════════════════════════════════════════
    property var model: null
    property string viewMode: "daily"   // "daily" (log de execuções) ou "rules" (regras mestras)
    
    // Helper para converter weekdays [0,1,2,3,4,5,6] em texto "Seg Ter Qua..."
    function formatWeekdays(days) {
        var labels = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        if (!days || days.length === 0 || days.length === 7) return "Todos"
        var result = []
        for (var i = 0; i < days.length; i++) {
            var d = days[i]
            if (d >= 0 && d < 7) result.push(labels[d])
        }
        return result.join(" ")
    }
    
    // ═══════════════════════════════════════════════════════════
    // LÓGICA DE DADOS LOCAL
    // ═══════════════════════════════════════════════════════════
    ListModel { id: localDailyModel }
    ListModel { id: localRulesModel }
    
    Timer {
        id: refreshTimer
        interval: 10000 // Atualiza a cada 10 segundos para manter o filtro de hora preciso
        running: eventsTabRoot.viewMode === "daily"
        repeat: true
        onTriggered: refreshLocalModel()
    }
    
    Connections {
        target: Backend
        function onEventsChanged() { refreshLocalModel() }
    }
    
    onViewModeChanged: refreshLocalModel()
    
    function refreshLocalModel() {
        if (!Backend) return
        
        if (viewMode === "rules") {
            // Modo Rules: Recarrega diretamente do Backend.getEvents() (SEM filtro de dia)
            var events = Backend.getEvents()
            localRulesModel.clear()
            for (var i = 0; i < events.length; i++) {
                var ev = events[i]
                // Converte weekdays para string visual
                var wdays = ev.weekdays || [0,1,2,3,4,5,6]
                var daysStr = formatWeekdays(wdays)
                
                localRulesModel.append({
                    "id": ev.id || "",
                    "name": ev.name || "Evento",
                    "times": ev.times || [],
                    "time": ev.time || "",
                    "category": ev.category || "playlist",
                    "priority": ev.priority || "low",
                    "enabled": ev.enabled !== undefined ? ev.enabled : true,
                    "status": ev.status || "Aguardando",
                    "weekdays": wdays,
                    "daysLabel": daysStr,
                    "repeat_interval": ev.repeat_interval || 0,
                    "is_24h": ev.is_24h || false
                })
            }
            console.log("[EventsTab] Modo Rules: " + localRulesModel.count + " regras carregadas.")
            return
        }
        
        // Modo Daily Log
        var data = Backend.getDailyQueue()
        localDailyModel.clear()
        
        var added24h = {}
        
        for (var j = 0; j < data.length; j++) {
            var evd = data[j]
            
            if (evd.is_24h) {
                if (evd.status === "Pendente") {
                    if (added24h[evd.id]) {
                        if (added24h[evd.id] === "Pendente") {
                            continue; // Já adicionamos a primeira pendente, ignora as pendentes futuras subsequentes
                        } else if (added24h[evd.id] === "Reproduzido") {
                            // Havíamos adicionado uma reproduzida antes porque era cronologicamente anterior, remove-a para dar lugar à pendente
                            for (var idx = 0; idx < localDailyModel.count; idx++) {
                                if (localDailyModel.get(idx).id === evd.id) {
                                    localDailyModel.remove(idx);
                                    break;
                                }
                            }
                        }
                    }
                    added24h[evd.id] = "Pendente";
                } else {
                    // É Reproduzido
                    if (added24h[evd.id]) {
                        continue; // Já foi adicionado (seja como Pendente ou Reproduzido anterior), ignora
                    }
                    added24h[evd.id] = "Reproduzido";
                }
            }
            
            localDailyModel.append({
                "id": evd.id || "",
                "name": evd.name || "Evento",
                "trigger_time": evd.trigger_time || "00:00:00",
                "category": evd.category || "playlist",
                "priority": evd.priority || "low",
                "enabled": evd.enabled !== undefined ? evd.enabled : true,
                "status": evd.status || "Pendente",
                "is_24h": evd.is_24h || false,
                "repeat_interval": evd.repeat_interval || 0
            })
        }
        console.log("[EventsTab] Modo Daily: " + localDailyModel.count + " eventos.")
    }

    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA
    // ═══════════════════════════════════════════════════════════
    color: "transparent"
    
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 6
        
        // Header Eventos
        RowLayout {
            Layout.fillWidth: true
            
            Text {
                text: viewMode === "daily" ? "🕒 Próxima Hora" : "⚙️ Regras de Agendamento"
                color: Theme.deskText
                font.pixelSize: 12
                font.bold: true
            }
            
            Item { Layout.fillWidth: true }
            
            Button {
                text: "+ Novo"
                visible: viewMode === "rules" // Só adiciona regras na aba de regras
                onClicked: editor.openWithEvent(-1, null)
                background: Rectangle {
                    implicitWidth: 60; implicitHeight: 24; radius: 3
                    color: parent.hovered ? Qt.lighter(Theme.nextUp, 1.2) : Theme.nextUp
                }
                contentItem: Text {
                    text: parent.text; color: "white"; font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
            }
        }
        
        // Lista de eventos
        // Cabeçalho da Lista
        Rectangle {
            Layout.fillWidth: true
            height: 24
            color: Theme.deskBase
            radius: 4
            
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12; anchors.rightMargin: 12
                spacing: 8
                
                Text { 
                    text: "HORA"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 90; verticalAlignment: Text.AlignVCenter
                }

                // Header para o Switch (Apenas em modo Rules)
                Text { 
                    visible: viewMode === "rules"
                    text: "ON/OFF"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 46; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }

                
                Text { 
                    text: "CATEGORIA"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 70; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                Text { 
                    text: "EVENTO"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.fillWidth: true; verticalAlignment: Text.AlignVCenter
                }
                Text { 
                    visible: viewMode === "rules"
                    text: "DIAS"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 80; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                Text { 
                    visible: viewMode === "rules"
                    text: "INTERVALO"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 55; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                // Header para botões de ação
                Text { 
                    text: "EDIÇÕES"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true
                    Layout.preferredWidth: 85; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
            }
        }

            ListView {
                id: eventsListView
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                model: viewMode === "daily" ? localDailyModel : localRulesModel
                
                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AlwaysOn
                    width: 8
                    active: true
                }
            
            delegate: Rectangle {
                width: ListView.view.width; height: 36
                color: mouseArea.containsMouse ? Theme.deskHover : "transparent"; radius: 3
                
                // Helper para encontrar o índice real no Backend quando estamos no modo daily
                function getMasterIndex() {
                    if (viewMode === "rules") return index
                    var events = Backend.getEvents()
                    for (var i = 0; i < events.length; i++) {
                        if (events[i].id === model.id) return i
                    }
                    return -1
                }

                MouseArea { id: mouseArea; anchors.fill: parent; hoverEnabled: true }
                
                RowLayout {
                    anchors.left: parent.left; anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 12; anchors.rightMargin: 12
                    spacing: 8
                    
                    Text {
                        text: {
                            if (viewMode === "daily") {
                                if (model.is_24h) {
                                    var repMin = model.repeat_interval > 0 ? model.repeat_interval : 0
                                    var repSec = 0
                                    if (model.trigger_time) {
                                        var parts = model.trigger_time.split(":")
                                        if (parts.length >= 2 && repMin === 0) repMin = parseInt(parts[1])
                                        if (parts.length >= 3) repSec = parseInt(parts[2]) || 0
                                    }
                                    return "__ : " + String(repMin).padStart(2, '0') + " : " + String(repSec).padStart(2, '0')
                                }
                                return model.trigger_time
                            }
                            return getNextTimeLabel(index)
                        }
                        color: (viewMode === "rules" ? (model.enabled ? Theme.deskText : Theme.deskTextDim) : Theme.deskText)
                        font.pixelSize: 13; font.family: "Consolas"; font.bold: true
                        Layout.preferredWidth: 90; Layout.alignment: Qt.AlignVCenter
                        verticalAlignment: Text.AlignVCenter
                        
                        function getNextTimeLabel(idx) {
                            try {
                                if (!Backend) return "--:--:--"
                                var allEvents = Backend.getEvents()
                                if (allEvents && allEvents[idx]) {
                                    var ev = allEvents[idx]
                                    
                                    // v6.0: Rótulo rítmico compacto para eventos de 24h
                                    if (ev.is_24h) {
                                        var repMin = ev.repeat_interval > 0 ? ev.repeat_interval : 0
                                        var repSec = 0
                                        
                                        var tData = ev.times || ev.time
                                        var rawList = Array.isArray(tData) ? tData : (tData ? [String(tData)] : [])
                                        if (rawList.length > 0) {
                                            var parts = rawList[0].split(":")
                                            if (parts.length >= 2 && repMin === 0) {
                                                repMin = parseInt(parts[1])
                                            }
                                            if (parts.length >= 3) {
                                                repSec = parseInt(parts[2]) || 0
                                            }
                                        }
                                        return "__ : " + String(repMin).padStart(2, '0') + " : " + String(repSec).padStart(2, '0')
                                    }
                                    
                                    var tData = ev.times || ev.time
                                    var rawList = Array.isArray(tData) ? tData : (tData ? [String(tData)] : [])
                                    if (rawList.length === 0) return "--:--:--"
                                    if (rawList.length === 1) return String(rawList[0])
                                    var nowStr = Qt.formatDateTime(new Date(), "HH:mm:ss")
                                    rawList.sort()
                                    for (var k = 0; k < rawList.length; k++) { 
                                        if (String(rawList[k]) > nowStr) return String(rawList[k]) + " (" + rawList.length + ")" 
                                    }
                                    return String(rawList[0]) + " (" + rawList.length + ")"
                                }
                            } catch(e) { return "--:--:--" }
                            return "--:--:--"
                        }
                    }

                    // Switch de Ativação (Disponível em ambos os modos)
                    Switch {
                        id: eventToggle
                        Layout.preferredWidth: 46; Layout.alignment: Qt.AlignVCenter
                        checked: model.enabled !== undefined ? model.enabled : true
                        indicator: Rectangle {
                            implicitWidth: 30; implicitHeight: 16; radius: 8
                            anchors.centerIn: parent
                            color: eventToggle.checked ? Theme.nextUp : Theme.deskPanelDark
                            border.color: eventToggle.checked ? Theme.nextUp : Theme.deskBorder
                            Rectangle { x: eventToggle.checked ? parent.width - width - 2 : 2; y: 2; width: 12; height: 12; radius: 6; color: "#fff"; Behavior on x { NumberAnimation { duration: 150 } } }
                        }
                        onClicked: { 
                            if (Backend) {
                                var mIdx = getMasterIndex()
                                if (mIdx !== -1) {
                                    Backend.toggleEvent(mIdx)
                                }
                            }
                        }
                    }
                    
                    
                    Rectangle {
                        Layout.preferredWidth: 70; Layout.preferredHeight: 18; radius: 9; Layout.alignment: Qt.AlignVCenter
                        color: {
                            var cat = (viewMode === "daily") ? model.category : (model.category || "playlist")
                            if (cat === "comercial") return "#334466"
                            if (cat === "vinhetas") return "#446633"
                            if (cat === "noticias") return "#663333"
                            return Theme.deskPanelDark
                        }
                        Text {
                            anchors.centerIn: parent; 
                            text: {
                                var cat = (viewMode === "daily") ? model.category : (model.category || "playlist")
                                return cat.toUpperCase()
                            }
                            color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true; verticalAlignment: Text.AlignVCenter
                        }
                    }
                    
                    Text {
                        text: model.name || "Evento Sem Nome"
                        color: (viewMode === "rules" ? (model.enabled ? Theme.deskText : Theme.deskTextDim) : Theme.deskText)
                        elide: Text.ElideRight; Layout.fillWidth: true; Layout.alignment: Qt.AlignVCenter
                        font.pixelSize: 11; verticalAlignment: Text.AlignVCenter
                    }
                    
                    // Coluna DIAS (apenas no modo rules)
                    Text {
                        visible: viewMode === "rules"
                        text: model.daysLabel || "Todos"
                        color: Theme.deskTextDim
                        font.pixelSize: 11
                        Layout.preferredWidth: 80; Layout.alignment: Qt.AlignVCenter
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                    }
                    
                    // Coluna INTERVALO (apenas no modo rules)
                    Text {
                        visible: viewMode === "rules"
                        text: {
                            var interval = model.repeat_interval || 0
                            if (interval === 0) return "Única"
                            return interval + " min"
                        }
                        color: (model.repeat_interval > 0) ? Theme.deskText : Theme.deskTextDim
                        font.pixelSize: 11
                        font.bold: (model.repeat_interval > 0)
                        Layout.preferredWidth: 55; Layout.alignment: Qt.AlignVCenter
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }

                    // Botões de Ação
                    RowLayout {
                        spacing: 4; Layout.alignment: Qt.AlignVCenter
                        


                        Button {
                            Layout.preferredWidth: 24; Layout.preferredHeight: 24; text: "✎"
                            ToolTip.visible: hovered; ToolTip.text: "Editar regra"
                            onClicked: { 
                                var mIdx = getMasterIndex()
                                if (mIdx !== -1) {
                                    var realEvent = Backend.getEvents()[mIdx]
                                    editor.openWithEvent(mIdx, realEvent) 
                                }
                            }
                            background: Rectangle { color: parent.hovered ? Theme.deskRaised : Theme.deskPanelDark; radius: 4 }
                            contentItem: Text { text: parent.text; color: Theme.deskText; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                        Button {
                            Layout.preferredWidth: 24; Layout.preferredHeight: 24; text: "⧉"
                            ToolTip.visible: hovered; ToolTip.text: "Duplicar regra"
                            onClicked: {
                                if (!Backend) return
                                var mIdx = getMasterIndex()
                                if (mIdx !== -1) {
                                    var realEvent = Backend.getEvents()[mIdx]
                                    var copy = JSON.parse(JSON.stringify(realEvent))
                                    var baseName = copy.name || "Evento"
                                    baseName = baseName.replace(/ \(cópia \d+\)$/, "")
                                    copy.name = baseName + " (cópia " + (Backend.getEvents().length + 1) + ")"
                                    copy.id = "" 
                                    Backend.addEvent(copy)
                                }
                            }
                            background: Rectangle { color: parent.hovered ? Theme.deskRaised : Theme.deskPanelDark; radius: 4 }
                            contentItem: Text { text: parent.text; color: Theme.deskText; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                        Button {
                            Layout.preferredWidth: 24; Layout.preferredHeight: 24; text: "✕"
                            ToolTip.visible: hovered; ToolTip.text: "Excluir regra"
                            visible: viewMode === "rules"
                            onClicked: { if (Backend) Backend.removeEvent(index) }
                            background: Rectangle { color: parent.hovered ? Theme.danger : Theme.deskPanelDark; radius: 4 }
                            contentItem: Text { text: parent.text; color: parent.hovered ? "white" : Theme.deskText; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
            }
            
            Text {
                visible: eventsListView.count === 0
                anchors.centerIn: parent
                text: viewMode === "daily" ? "Nenhum evento previsto\npara este período" : "Nenhum agendamento ativo"
                color: Theme.deskTextDim; font.pixelSize: 11; horizontalAlignment: Text.AlignHCenter
            }
        }
    }

    // Editor de Eventos (V2)
    // Instancia o popup que foi reescrito
    EventEditorPopup {
        id: editor
    }
}
