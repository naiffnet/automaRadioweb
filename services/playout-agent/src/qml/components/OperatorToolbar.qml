/*
═══════════════════════════════════════════════════════════════════════════════
                 OPERATOR TOOLBAR - Barra de operação (layout Pro 2)
═══════════════════════════════════════════════════════════════════════════════
Três blocos lado a lado, com a mesma altura:
  1. Relógio grande com o dia da semana.
  2. Previsão do tempo: ícone do céu de agora (desenhado, muda de dia/noite),
     temperatura, condição e detalhes (máx/mín, umidade, vento, cidade e hora
     da busca). Clicar no bloco insere a previsão falada logo depois do item
     no ar; o bloco fica verde por alguns segundos confirmando.
  3. Botões: modo AUTO / ASSIST / MANUAL, chaves com luz, LOCAL/LINK e o
     slider de volume.
Sem dados de previsão não aparece número inventado: o bloco diz
"Previsão indisponível" (o clique continua inserindo; a fala é gerada na hora).
Cores de estado vêm do Theme e não mudam com o tema escolhido.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Rectangle {
    id: toolbar

    readonly property string mode: (Backend && Backend.playoutMode) ? Backend.playoutMode : "AUTO"
    readonly property var wf: Backend ? Backend.weather_forecast : null
    readonly property bool hasWeather: !!(wf && wf.hasData)
    property bool weatherJustInserted: false

    // Chamado pelos botões; separado para os testes poderem conferir o comportamento.
    function chooseMode(m) { if (Backend) Backend.setPlayoutMode(m) }
    function toggleSetting(key, current) {
        if (!Backend) return
        var data = {}
        data[key] = !current
        Backend.updateSettings(data)
    }
    // A previsão só entra quando o operador pede, logo depois do item no ar.
    function insertWeather() {
        if (!Backend) return
        Backend.addAiTask("weather", "manual", Backend.currentIndex + 1)
        weatherJustInserted = true
        insertedTimer.restart()
    }
    // Nome do desenho do céu: condição da previsão + dia/noite.
    function skyIcon(condition, isDay) {
        var c = condition || "unknown"
        if (c === "clear") return isDay ? "sun" : "moon"
        if (c === "partly") return isDay ? "sun-cloud" : "moon-cloud"
        if (c === "cloudy" || c === "fog" || c === "drizzle" || c === "rain" || c === "snow" || c === "storm") return c
        return "cloudy"
    }
    function weatherDetails() {
        if (!hasWeather) return ["", "", ""]
        var wind = Math.round(wf.currentWindSpeed) + " km/h" + (wf.currentWindDirection ? " " + wf.currentWindDirection : "")
        return [
            "máx " + Math.round(wf.currentTempMax) + "° · mín " + Math.round(wf.currentTempMin) + "°",
            "umidade " + wf.currentHumidity + "% · vento " + wind,
            (wf.city || "") + (wf.lastUpdated ? " · " + wf.lastUpdated : "")
        ]
    }

    Timer { id: insertedTimer; interval: 2500; onTriggered: toolbar.weatherJustInserted = false }

    implicitHeight: 78
    color: Theme.deskPanel
    border.color: Theme.deskBorder
    border.width: 1
    radius: 4

    component LedButton: Rectangle {
        id: led
        property string label: ""
        property string tip: ""
        property bool on: false
        property color onColor: Theme.ledOn
        signal clicked()
        implicitWidth: ledRow.implicitWidth + 18
        implicitHeight: 28
        radius: 3
        color: ledMouse.containsMouse ? Theme.deskHover : (on ? Theme.deskButtonOn : Theme.deskButton)
        border.color: Theme.deskBorder
        Row {
            id: ledRow
            anchors.centerIn: parent
            spacing: 6
            Rectangle { width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: led.on ? led.onColor : Theme.ledOff }
            Text { text: led.label; color: led.on ? Theme.deskText : Theme.deskTextDim; font.pixelSize: 11; font.bold: true; anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea { id: ledMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: led.clicked() }
        ToolTip.visible: ledMouse.containsMouse && tip !== ""
        ToolTip.text: tip
        ToolTip.delay: 400
    }

    component GroupSep: Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 20; Layout.leftMargin: 3; Layout.rightMargin: 3; color: Theme.deskBorder } 
    // Céu desenhado (não depende de fonte de emoji instalada).
    component SkyGlyph: Canvas {
        id: sky
        property string name: "cloudy"
        onNameChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"); c.reset()
            var w = width, h = height
            function sun(x, y, r) {
                c.fillStyle = "#F5B85C"; c.strokeStyle = "#F5B85C"; c.lineWidth = Math.max(1.5, w * 0.04); c.lineCap = "round"
                c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill()
                for (var i = 0; i < 8; i++) {
                    var a = i * Math.PI / 4
                    c.beginPath(); c.moveTo(x + Math.cos(a) * r * 1.45, y + Math.sin(a) * r * 1.45)
                    c.lineTo(x + Math.cos(a) * r * 1.9, y + Math.sin(a) * r * 1.9); c.stroke()
                }
            }
            function moon(x, y, r) {
                c.fillStyle = "#CECBF6"
                c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill()
                c.globalCompositeOperation = "destination-out"
                c.beginPath(); c.arc(x + r * 0.55, y - r * 0.35, r * 0.85, 0, Math.PI * 2); c.fill()
                c.globalCompositeOperation = "source-over"
            }
            function cloud(x, y, s, color) {
                c.fillStyle = color
                c.beginPath()
                c.arc(x - s * 0.32, y + s * 0.05, s * 0.26, 0, Math.PI * 2)
                c.arc(x + s * 0.02, y - s * 0.12, s * 0.34, 0, Math.PI * 2)
                c.arc(x + s * 0.34, y + s * 0.06, s * 0.24, 0, Math.PI * 2)
                c.fill()
                c.fillRect(x - s * 0.32, y + s * 0.05, s * 0.66, s * 0.25)
            }
            function drops(x, y, s, n, color, len) {
                c.strokeStyle = color; c.lineWidth = Math.max(1.5, w * 0.045); c.lineCap = "round"
                for (var i = 0; i < n; i++) {
                    var dx = x - s * 0.3 + i * (s * 0.6 / Math.max(1, n - 1))
                    c.beginPath(); c.moveTo(dx, y); c.lineTo(dx - s * 0.08, y + s * len); c.stroke()
                }
            }
            var cx = w / 2, cy = h / 2, s = Math.min(w, h)
            if (name === "sun") sun(cx, cy, s * 0.22)
            else if (name === "moon") moon(cx, cy, s * 0.32)
            else if (name === "sun-cloud") { sun(cx - s * 0.14, cy - s * 0.14, s * 0.17); cloud(cx + s * 0.06, cy + s * 0.1, s * 0.62, "#AEC6E4") }
            else if (name === "moon-cloud") { moon(cx - s * 0.12, cy - s * 0.14, s * 0.22); cloud(cx + s * 0.06, cy + s * 0.1, s * 0.62, "#8A9BB2") }
            else if (name === "fog") {
                c.strokeStyle = "#AEB5BF"; c.lineWidth = Math.max(2, w * 0.06); c.lineCap = "round"
                var ys = [0.32, 0.5, 0.68], xs = [[0.2, 0.8], [0.12, 0.72], [0.26, 0.86]]
                for (var k = 0; k < 3; k++) { c.beginPath(); c.moveTo(w * xs[k][0], h * ys[k]); c.lineTo(w * xs[k][1], h * ys[k]); c.stroke() }
            } else {
                var tone = name === "storm" ? "#7C8AA0" : (name === "cloudy" ? "#AEC6E4" : "#9FB3CC")
                cloud(cx, cy - s * 0.1, s * 0.8, tone)
                if (name === "drizzle") drops(cx, cy + s * 0.25, s * 0.8, 3, "#85B7EB", 0.12)
                else if (name === "rain") drops(cx, cy + s * 0.25, s * 0.8, 4, "#378ADD", 0.2)
                else if (name === "snow") {
                    c.fillStyle = "#FFFFFF"
                    for (var j = 0; j < 3; j++) { c.beginPath(); c.arc(cx - s * 0.22 + j * s * 0.22, cy + s * 0.32 + (j % 2) * s * 0.06, s * 0.045, 0, Math.PI * 2); c.fill() }
                } else if (name === "storm") {
                    c.fillStyle = "#F5B85C"
                    c.beginPath(); c.moveTo(cx + s * 0.02, cy + s * 0.14); c.lineTo(cx - s * 0.12, cy + s * 0.34); c.lineTo(cx, cy + s * 0.34)
                    c.lineTo(cx - s * 0.08, cy + s * 0.48); c.lineTo(cx + s * 0.12, cy + s * 0.26); c.lineTo(cx, cy + s * 0.26); c.closePath(); c.fill()
                }
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 4
        spacing: 6

        // ── 1. Relógio ──────────────────────────────────────────────────
        Rectangle {
            objectName: "clockCard"
            Layout.fillHeight: true
            Layout.preferredWidth: clockCol.implicitWidth + 28
            color: Theme.lcdBg
            border.color: Theme.deskBorder
            radius: 5
            Column {
                id: clockCol
                anchors.centerIn: parent
                spacing: 2
                Text {
                    id: clockText
                    objectName: "toolbarClock"
                    text: Qt.formatDateTime(new Date(), "HH:mm:ss")
                    color: Theme.lcdAmber
                    font.family: Theme.lcdFont
                    font.pixelSize: 32
                    font.bold: true
                }
                Text {
                    id: dateText
                    property var days: ["DOMINGO", "SEGUNDA", "TERÇA", "QUARTA", "QUINTA", "SEXTA", "SÁBADO"]
                    text: days[new Date().getDay()] + " · " + Qt.formatDateTime(new Date(), "dd/MM")
                    color: "#C9A25A"
                    font.family: Theme.lcdFont
                    font.pixelSize: 12
                }
            }
            Timer {
                interval: 1000; running: true; repeat: true
                onTriggered: {
                    var now = new Date()
                    clockText.text = Qt.formatDateTime(now, "HH:mm:ss")
                    dateText.text = dateText.days[now.getDay()] + " · " + Qt.formatDateTime(now, "dd/MM")
                }
            }
        }

        // ── 2. Previsão do tempo (clique = inserir na playlist) ─────────
        Rectangle {
            id: weatherCard
            objectName: "weatherButton"
            Layout.fillHeight: true
            Layout.preferredWidth: weatherRow.implicitWidth + 24
            radius: 5
            color: toolbar.weatherJustInserted ? "#173A26" : (weatherMouse.containsMouse ? "#1D2F45" : Theme.lcdBg)
            border.color: toolbar.weatherJustInserted ? "#2DBE64" : (weatherMouse.containsMouse ? "#2F7BE0" : Theme.deskBorder)
            RowLayout {
                id: weatherRow
                anchors.verticalCenter: parent.verticalCenter
                anchors.left: parent.left; anchors.leftMargin: 12
                spacing: 12
                SkyGlyph {
                    objectName: "skyIcon"
                    visible: toolbar.hasWeather
                    Layout.preferredWidth: 44; Layout.preferredHeight: 44
                    name: toolbar.hasWeather ? toolbar.skyIcon(toolbar.wf.currentCondition, toolbar.wf.currentIsDay) : "cloudy"
                }
                Column {
                    spacing: 1
                    Text {
                        objectName: "weatherTemp"
                        text: toolbar.hasWeather ? Math.round(toolbar.wf.currentTemp) + "°" : "—"
                        color: Theme.deskText; font.pixelSize: 28; font.bold: true
                    }
                    Text {
                        text: toolbar.weatherJustInserted ? "✓ inserida"
                              : (toolbar.hasWeather ? (toolbar.wf.currentDescription || "") : "Previsão indisponível")
                        color: toolbar.weatherJustInserted ? "#8FE0AE" : "#C9CED6"
                        font.pixelSize: 11; font.bold: toolbar.weatherJustInserted
                    }
                }
                Rectangle { visible: toolbar.hasWeather; Layout.preferredWidth: 1; Layout.preferredHeight: 46; color: Theme.deskHover }
                Column {
                    visible: toolbar.hasWeather
                    spacing: 3
                    Repeater {
                        model: toolbar.weatherDetails()
                        Text { text: modelData; color: index === 2 ? "#6F7782" : "#8A929C"; font.pixelSize: 11 }
                    }
                }
            }
            MouseArea { id: weatherMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: toolbar.insertWeather() }
            ToolTip.visible: weatherMouse.containsMouse
            ToolTip.text: "Inserir previsão: clique para colocar a previsão do tempo falada logo depois do item no ar"
            ToolTip.delay: 400
        }

        // ── 3. Botões ───────────────────────────────────────────────────
        // Linha 1: modo + automação (o que o app faz sozinho).
        // Linha 2: operação ao vivo + conexão + volume.

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 4

            RowLayout {
                Layout.fillWidth: true
                spacing: 4

                Rectangle {
                    objectName: "modeSelector"
                    Layout.preferredHeight: 28
                    Layout.preferredWidth: modeRow.implicitWidth + 2
                    color: Theme.deskButton
                    border.color: Theme.deskBorder
                    radius: 3
                    clip: true
                    Row {
                        id: modeRow
                        anchors.centerIn: parent
                        Repeater {
                            model: [
                                { key: "AUTO", tip: "Toca a programação sozinho, com horários fixos" },
                                { key: "ASSIST", tip: "Para no fim de cada item e espera o operador" },
                                { key: "MANUAL", tip: "Só toca o que o operador mandar; horários fixos não entram" }
                            ]
                            delegate: Rectangle {
                                readonly property bool sel: toolbar.mode === modelData.key
                                width: modeLabel.implicitWidth + 22
                                height: 26
                                radius: 2
                                color: sel ? Theme.nextUp : (modeMouse.containsMouse ? Theme.deskHover : "transparent")
                                Text { id: modeLabel; anchors.centerIn: parent; text: modelData.key; font.pixelSize: 11; font.bold: true; color: parent.sel ? "#FFFFFF" : Theme.deskTextDim }
                                MouseArea { id: modeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: toolbar.chooseMode(modelData.key) }
                                ToolTip.visible: modeMouse.containsMouse
                                ToolTip.text: modelData.tip
                                ToolTip.delay: 400
                            }
                        }
                    }
                }

                GroupSep {}

                LedButton {
                    objectName: "agendaButton"
                    label: "AGENDA"
                    on: !!(Backend && Backend.settings && Backend.settings.schedulerEnabled !== false)
                    tip: "Liga ou desliga o agendador automático de eventos"
                    onClicked: toolbar.toggleSetting("schedulerEnabled", on)
                }
                LedButton {
                    label: "VINHETAS"
                    on: !!(Backend && Backend.vinhetasEnabled)
                    tip: "Toca vinhetas automaticamente entre as músicas"
                    onClicked: toolbar.toggleSetting("vinhetasEnabled", on)
                }
                LedButton {
                    label: "CARIMBOS"
                    on: !!(Backend && Backend.carimbosEnabled)
                    tip: "Carimbo da rádio por cima do início da música"
                    onClicked: toolbar.toggleSetting("carimbosEnabled", on)
                }
                LedButton {
                    objectName: "shuffleButton"
                    label: "ALEATÓRIO"
                    on: !!(Backend && Backend.settings && Backend.settings.shuffleEnabled)
                    tip: "Toca a lista em ordem aleatória"
                    onClicked: toolbar.toggleSetting("shuffleEnabled", on)
                }
                LedButton {
                    label: "ANUNCIAR MÚSICA"
                    on: !!(Backend && Backend.songAnnouncerEnabled)
                    tip: "Voz gerada anuncia a música que vai tocar"
                    onClicked: toolbar.toggleSetting("songAnnouncerEnabled", on)
                }
                Item { Layout.fillWidth: true }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 4

                LedButton {
                    label: "LOCUTOR"
                    on: !!(Backend && Backend.isLocutorMode)
                    onColor: Theme.onAir
                    tip: on ? "Microfone no ar: a música está abaixada" : "Abre o microfone e abaixa a música"
                    onClicked: if (Backend) Backend.isLocutorMode = !Backend.isLocutorMode
                }
                LedButton {
                    objectName: "stopAfterButton"
                    label: "PARAR APÓS ESTE"
                    on: !!(Backend && Backend.stopAfterCurrent)
                    onColor: Theme.warn
                    tip: "Para a reprodução automaticamente ao fim do item no ar"
                    onClicked: if (Backend) Backend.toggleStopAfterCurrent()
                }
                LedButton {
                    objectName: "lockButton"
                    label: "TRAVAR"
                    on: !!(Backend && Backend.controlsLocked)
                    onColor: Theme.onAir
                    tip: on ? "Controles travados (clique para destravar)" : "Trava os controles para evitar cliques acidentais"
                    onClicked: if (Backend) Backend.setControlsLocked(!on)
                }

                Item { Layout.fillWidth: true }

                LedButton {
                    objectName: "syncButton"
                    readonly property bool remote: !!(Backend && Backend.currentMode === "remote")
                    label: remote ? "SYNC" : "LOCAL"
                    on: remote
                    tip: remote ? "Conectado ao servidor (modo remoto). Clique para voltar ao local." : "Modo local. Clique para sincronizar com o servidor."
                    onClicked: { if (!Backend) return; if (remote) Backend.switchToLocal(); else Backend.switchToRemote("http://localhost:5000") }
                }
                LedButton {
                    objectName: "linkButton"
                    readonly property bool active: !!(Backend && Backend.syncService && Backend.syncService.is_active)
                    visible: !!(Backend && Backend.currentMode === "local")
                    label: "LINK"
                    on: active
                    onColor: "#FF8800"
                    tip: active ? "Enviando dados para o servidor" : "Vincular o estúdio ao servidor"
                    onClicked: {
                        if (!Backend || !Backend.syncService) return
                        if (active) Backend.syncService.stop_master(); else Backend.syncService.start_master("http://localhost:5000")
                    }
                }

                GroupSep {}

                Rectangle {
                    objectName: "volumeControl"
                    Layout.preferredHeight: 28
                    Layout.preferredWidth: 200
                    radius: 3
                    color: Theme.deskButton
                    border.color: Theme.deskBorder
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 8
                        Text { text: "VOL"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                        Slider {
                            id: volSlider
                            objectName: "volumeSlider"
                            Layout.fillWidth: true
                            Layout.preferredHeight: 20
                            from: 0; to: 100
                            value: Backend ? (Backend.volume || 0) : 100
                            onMoved: if (Backend) Backend.setVolume(Math.round(value))
                            background: Rectangle {
                                x: volSlider.leftPadding
                                y: volSlider.topPadding + volSlider.availableHeight / 2 - height / 2
                                width: volSlider.availableWidth; height: 4; radius: 2
                                color: "#2E343D"
                                Rectangle { width: volSlider.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.nextUp }
                            }
                            handle: Rectangle {
                                x: volSlider.leftPadding + volSlider.visualPosition * (volSlider.availableWidth - width)
                                y: volSlider.topPadding + volSlider.availableHeight / 2 - height / 2
                                width: 12; height: 12; radius: 6
                                color: volSlider.pressed ? "#FFFFFF" : Theme.deskText
                                border.color: Theme.nextUp
                            }
                        }
                        Text { text: Math.round(volSlider.value); color: Theme.deskText; font.pixelSize: 11; font.family: Theme.lcdFont; Layout.preferredWidth: 24; horizontalAlignment: Text.AlignRight }
                    }
                }
            }
        }
    }
}
