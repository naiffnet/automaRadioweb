/*
═══════════════════════════════════════════════════════════════════════════════
              DECK AREA - Decks da tela de operação (layout Pro 2)
═══════════════════════════════════════════════════════════════════════════════
Deck 1 = no ar, Deck 2 = próximo, e o VU de saída com escala em dB.

- A onda de cada faixa vem da análise do arquivo (calculada fora da tela).
  Sem onda, a linha do tempo fica lisa: nada é desenhado de mentira.
- Deck 1: clicar ou arrastar na onda leva a música para aquele ponto
  (antecipar ou voltar).
- Deck 2: clicar na onda escolhe de onde a próxima música vai começar
  (vale só para a próxima execução); o "x" volta para o início normal.
- Quando um carimbo entra no ar, um aviso aparece por cima do Deck 1 com
  contagem regressiva e botão para cortar; some sozinho quando termina.
- Dado ausente não vira número inventado: o mostrador some ou mostra "—".
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Item {
    id: decks

    signal cueEditorRequested(string path, string title, int durationMs)

    // ── Estado vindo do Backend ────────────────────────────────────────
    readonly property bool playing: !!(Backend && Backend.isPlaying)
    readonly property bool paused: !!(Backend && Backend.isPaused)
    readonly property int positionMs: Backend ? Math.max(0, Backend.playPosition || 0) : 0
    readonly property int durationMs: Backend ? Math.max(0, Backend.duration || 0) : 0
    property var airInfo: ({ valid: false })
    property var nextInfo: ({ valid: false })
    property var airPeaks: []
    property var nextPeaks: []
    property string airWavePath: ""
    property string nextWavePath: ""
    property bool prelistening: false

    // Carimbo no ar (aviso por cima do Deck 1)
    property bool carimboActive: false
    property string carimboTitle: ""
    property int carimboElapsedMs: 0
    property int carimboDurationMs: 0

    property real leftLevel: 0
    property real rightLevel: 0
    property bool blinkOn: true

    function refresh() {
        if (!Backend) { airInfo = { valid: false }; nextInfo = { valid: false }; return }
        var cur = Backend.currentIndex
        airInfo = cur >= 0 ? (Backend.getDeckInfo(cur) || { valid: false }) : { valid: false }
        var nxt = Backend.getNextIndex()
        nextInfo = (nxt >= 0 && nxt !== cur) ? (Backend.getDeckInfo(nxt) || { valid: false }) : { valid: false }
        var ap = airInfo.valid && airInfo.canEditCues ? (airInfo.path || "") : ""
        if (ap !== airWavePath) { airWavePath = ap; airPeaks = []; if (ap) Backend.requestDeckWaveform(ap) }
        var np = nextInfo.valid && nextInfo.canEditCues ? (nextInfo.path || "") : ""
        if (np !== nextWavePath) { nextWavePath = np; nextPeaks = []; if (np) Backend.requestDeckWaveform(np) }
    }

    // m:ss; com sinal quando pedido. Valor < 0 vira "—".
    function fmt(ms, signed) {
        if (ms === undefined || ms === null || ms < 0) return "—"
        var s = Math.floor(ms / 1000)
        var t = Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60)
        return signed ? "-" + t : t
    }
    // Hora do relógio daqui a ``ms`` (HH:MM:SS). ``nowMs`` existe para os testes.
    function clockIn(ms, nowMs) {
        if (ms === undefined || ms === null || ms < 0) return "—"
        var d = new Date((nowMs === undefined || nowMs === null || nowMs <= 0 ? Date.now() : nowMs) + ms)
        function two(n) { return (n < 10 ? "0" : "") + n }
        return two(d.getHours()) + ":" + two(d.getMinutes()) + ":" + two(d.getSeconds())
    }
    function introLeft() {
        var intro = airInfo.valid ? (airInfo.introMs || 0) : 0
        return (intro > 0 && positionMs < intro) ? intro - positionMs : -1
    }
    function mixLeft() {
        var seg = airInfo.valid ? (airInfo.segueMs || 0) : 0
        return (seg > 0 && positionMs < seg) ? seg - positionMs : -1
    }
    function remaining() { return durationMs > 0 ? Math.max(0, durationMs - positionMs) : -1 }
    // "normal" | "warn" (últimos 20 s) | "end" (últimos 10 s)
    function remainingStage(ms) {
        if (ms === undefined || ms === null || ms < 0) return "normal"
        if (ms <= 10000) return "end"
        if (ms <= 20000) return "warn"
        return "normal"
    }
    function fileName(p) { var s = String(p || "").replace(/\\/g, "/"); return s.substring(s.lastIndexOf("/") + 1) }

    // Ações (separadas para os testes)
    function togglePause() { if (!Backend) return; if (playing && !paused) Backend.pause(); else Backend.play() }
    function playNextNow() { if (Backend && nextInfo.valid) Backend.playIndex(nextInfo.index) }
    function togglePrelisten() {
        if (!Backend || !nextInfo.valid || !nextInfo.canPrelisten) return
        if (prelistening) { Backend.stopPrelisten(); prelistening = false }
        else { Backend.playPrelisten(nextInfo.path); prelistening = true }
    }
    function rate(n) { if (Backend && airInfo.valid && airInfo.path) { Backend.setRating(airInfo.path, n); refresh() } }
    function editCues(info) { if (info.valid && info.canEditCues) cueEditorRequested(info.path, info.title, info.durationMs) }
    // Deck 1: leva a música para ``ms`` (antecipar ou voltar).
    function seekAir(ms) {
        if (!Backend || durationMs <= 0) return
        Backend.requestSeek(Math.max(0, Math.min(durationMs - 500, Math.round(ms))))
    }
    // Deck 2: a próxima música começa em ``ms`` (0 = início normal).
    function setNextStart(ms) {
        if (!Backend || !nextInfo.valid) return false
        var ok = Backend.setItemStartMs(nextInfo.index, Math.max(0, Math.round(ms)))
        if (ok) refresh()
        return ok
    }
    function cutCarimbo() { if (Backend) Backend.stopOverlay(); carimboActive = false }

    Connections {
        target: Backend
        ignoreUnknownSignals: true
        function onCurrentTrackChanged() { decks.prelistening = false; decks.refresh() }
        function onPlaylistChanged() { decks.refresh() }
        function onPrelistenEnded() { decks.prelistening = false }
        function onDeckWaveformReady(path, peaks) {
            if (path === decks.airWavePath) decks.airPeaks = peaks || []
            if (path === decks.nextWavePath) decks.nextPeaks = peaks || []
        }
        function onCarimboStarted(title) {
            decks.carimboTitle = title; decks.carimboElapsedMs = 0; decks.carimboDurationMs = 0; decks.carimboActive = true
        }
        function onOverlayElapsed(ms) { if (decks.carimboActive) decks.carimboElapsedMs = ms }
        function onOverlayDuration(ms) { if (decks.carimboActive) decks.carimboDurationMs = ms }
        function onOverlayTrackFinished() { decks.carimboActive = false }
    }
    Component.onCompleted: refresh()

    Timer {
        interval: 50; running: true; repeat: true
        onTriggered: {
            var l = 0, r = 0
            try {
                if (Backend) { var lv = Backend.getLiveLevels(); if (lv && lv.length >= 2) { l = lv[0]; r = lv[1] } }
            } catch (e) {}
            decks.leftLevel = l > decks.leftLevel ? l : Math.max(0, decks.leftLevel - 0.04)
            decks.rightLevel = r > decks.rightLevel ? r : Math.max(0, decks.rightLevel - 0.04)
        }
    }
    Timer { interval: 400; running: decks.remainingStage(decks.remaining()) === "end"; repeat: true; onTriggered: decks.blinkOn = !decks.blinkOn; onRunningChanged: decks.blinkOn = true }

    // ── Peças reutilizadas ─────────────────────────────────────────────

    // Ícones desenhados (não dependem de fonte instalada)
    component Glyph: Canvas {
        id: glyph
        property string name: ""
        property color ink: Theme.deskText
        implicitWidth: 20; implicitHeight: 20
        onNameChanged: requestPaint()
        onInkChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"); c.reset()
            var w = width, h = height
            c.fillStyle = ink; c.strokeStyle = ink; c.lineWidth = 2; c.lineCap = "round"; c.lineJoin = "round"
            function tri(x, y, s) { c.beginPath(); c.moveTo(x, y); c.lineTo(x + s * 0.85, y + s / 2); c.lineTo(x, y + s); c.closePath(); c.fill() }
            if (name === "play") tri(w * 0.3, h * 0.2, h * 0.6)
            else if (name === "pause") { c.fillRect(w * 0.27, h * 0.2, w * 0.16, h * 0.6); c.fillRect(w * 0.57, h * 0.2, w * 0.16, h * 0.6) }
            else if (name === "stop") c.fillRect(w * 0.25, h * 0.25, w * 0.5, h * 0.5)
            else if (name === "next") { tri(w * 0.18, h * 0.22, h * 0.56); c.fillRect(w * 0.68, h * 0.22, w * 0.12, h * 0.56) }
            else if (name === "phones") {
                c.beginPath(); c.arc(w / 2, h * 0.55, w * 0.32, Math.PI, 0); c.stroke()
                c.fillRect(w * 0.14, h * 0.52, w * 0.16, h * 0.3); c.fillRect(w * 0.7, h * 0.52, w * 0.16, h * 0.3)
            } else if (name === "swap") {
                c.beginPath(); c.moveTo(w * 0.2, h * 0.35); c.lineTo(w * 0.8, h * 0.35); c.moveTo(w * 0.62, h * 0.18); c.lineTo(w * 0.8, h * 0.35); c.lineTo(w * 0.62, h * 0.52)
                c.moveTo(w * 0.8, h * 0.68); c.lineTo(w * 0.2, h * 0.68); c.moveTo(w * 0.38, h * 0.5); c.lineTo(w * 0.2, h * 0.68); c.lineTo(w * 0.38, h * 0.86); c.stroke()
            } else if (name === "cues") {
                var ys = [0.28, 0.5, 0.72], xs = [0.35, 0.65, 0.45]
                for (var i = 0; i < 3; i++) {
                    c.beginPath(); c.moveTo(w * 0.15, h * ys[i]); c.lineTo(w * 0.85, h * ys[i]); c.stroke()
                    c.beginPath(); c.arc(w * xs[i], h * ys[i], w * 0.09, 0, Math.PI * 2); c.fill()
                }
            } else if (name === "close") {
                c.beginPath(); c.moveTo(w * 0.28, h * 0.28); c.lineTo(w * 0.72, h * 0.72); c.moveTo(w * 0.72, h * 0.28); c.lineTo(w * 0.28, h * 0.72); c.stroke()
            } else if (name === "disc") {
                c.globalAlpha = 0.55; c.beginPath(); c.arc(w / 2, h / 2, w * 0.42, 0, Math.PI * 2); c.stroke()
                c.beginPath(); c.arc(w / 2, h / 2, w * 0.1, 0, Math.PI * 2); c.fill()
            }
        }
    }

    // Botão com ícone e dica curta embaixo. ``holdMs`` > 0 exige segurar.
    component IconButton: Rectangle {
        id: btn
        property string icon: ""
        property string hint: ""
        property string tip: ""
        property color ink: Theme.deskText
        property bool primary: false
        property bool enabledState: true
        property int holdMs: 0
        property real holdProgress: 0
        signal clicked()
        Layout.fillWidth: true
        implicitHeight: 44
        radius: 3
        color: !enabledState ? Theme.deskPanel : primary ? (btnMouse.pressed ? "#244A7E" : (btnMouse.containsMouse ? "#3567A8" : "#2F5C9A"))
                                               : (btnMouse.pressed ? Theme.deskBorderStrong : (btnMouse.containsMouse ? Theme.deskButtonOn : Theme.deskHover))
        border.color: primary ? "#2F7BE0" : Theme.deskBorderStrong
        opacity: enabledState ? 1 : 0.4
        Rectangle {   // preenchimento enquanto segura
            visible: btn.holdMs > 0 && btn.holdProgress > 0
            anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
            width: parent.width * btn.holdProgress; radius: 3; color: "#5A2328"
        }
        Column {
            anchors.centerIn: parent; spacing: 1
            Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: btn.icon; ink: btn.ink; width: 20; height: 20 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; visible: btn.hint !== ""; text: btn.hint; color: "#8A929C"; font.pixelSize: 11 }
        }
        NumberAnimation {
            id: holdAnim; target: btn; property: "holdProgress"; from: 0; to: 1; duration: Math.max(1, btn.holdMs)
            onFinished: { if (btn.holdProgress >= 1) btn.clicked(); btn.holdProgress = 0 }
        }
        MouseArea {
            id: btnMouse; anchors.fill: parent; hoverEnabled: true; enabled: btn.enabledState; cursorShape: Qt.PointingHandCursor
            onPressed: if (btn.holdMs > 0) holdAnim.restart()
            onReleased: if (btn.holdMs > 0) { holdAnim.stop(); btn.holdProgress = 0 }
            onCanceled: if (btn.holdMs > 0) { holdAnim.stop(); btn.holdProgress = 0 }
            onClicked: if (btn.holdMs <= 0) btn.clicked()
        }
        ToolTip.visible: btnMouse.containsMouse && tip !== ""
        ToolTip.text: tip
        ToolTip.delay: 400
    }

    // Capa da faixa; sem capa, um disco na cor do tipo do item.
    component Cover: Rectangle {
        id: cov
        property string url: ""
        property string kind: "musica"
        radius: 6
        color: Qt.darker(Theme.typeColor(kind), 2.4)
        border.color: Theme.deskBorderStrong
        clip: true
        Glyph { anchors.centerIn: parent; visible: coverImg.status !== Image.Ready; name: "disc"; ink: Qt.lighter(Theme.typeColor(cov.kind), 1.4); width: parent.width * 0.5; height: width }
        Image {
            id: coverImg; anchors.fill: parent; anchors.margins: 1
            source: cov.url; fillMode: Image.PreserveAspectCrop; smooth: true; mipmap: true; asynchronous: true
            visible: status === Image.Ready
        }
    }

    // Linha do tempo com a onda. mode "air": progresso + buscar; "next": escolher início.
    component WaveBar: Rectangle {
        id: wave
        property var peaks: []
        property string mode: "air"
        property int lengthMs: 0
        property int progressMs: 0
        property int introMs: 0
        property int segueMs: 0
        property int startMs: 0
        property int hoverMs: -1
        property int dragMs: -1
        signal picked(int ms)
        implicitHeight: 46
        color: Theme.lcdBg
        border.color: Theme.deskBorder
        radius: 3
        function xOf(ms) { return lengthMs > 0 ? 1 + (width - 2) * Math.max(0, Math.min(1, ms / lengthMs)) : 0 }
        function msAt(x) { return lengthMs > 0 ? Math.round(lengthMs * Math.max(0, Math.min(1, (x - 1) / (width - 2)))) : 0 }
        onPeaksChanged: waveCanvas.requestPaint()
        onProgressMsChanged: waveCanvas.requestPaint()
        onStartMsChanged: waveCanvas.requestPaint()
        onDragMsChanged: waveCanvas.requestPaint()
        onWidthChanged: waveCanvas.requestPaint()

        Rectangle {   // faixa da intro
            visible: wave.lengthMs > 0 && wave.introMs > 0
            x: 1; y: 1; height: parent.height - 2; width: wave.xOf(wave.introMs) - 1
            color: "#1F4E8C"; opacity: 0.45
        }
        Rectangle {   // sem onda: só a barra de progresso lisa
            visible: wave.peaks.length === 0 && wave.mode === "air" && wave.lengthMs > 0
            x: 1; y: parent.height / 2 - 3; height: 6; radius: 3
            width: wave.xOf(wave.progressMs) - 1; color: "#C8474D"
        }
        Rectangle {
            visible: wave.peaks.length === 0
            x: 1; y: parent.height / 2 - 1; height: 2; width: parent.width - 2; color: Theme.deskBorderStrong; z: -1
        }
        Canvas {
            id: waveCanvas
            anchors.fill: parent; anchors.margins: 1
            onPaint: {
                var c = getContext("2d"); c.clearRect(0, 0, width, height)
                var p = wave.peaks
                if (!p || p.length === 0 || wave.lengthMs <= 0) return
                var shown = wave.dragMs >= 0 ? wave.dragMs : wave.progressMs
                var cut = wave.mode === "air" ? shown / wave.lengthMs : wave.startMs / wave.lengthMs
                var step = width / p.length, mid = height / 2
                for (var i = 0; i < p.length; i++) {
                    var amp = Math.max(0.06, Math.min(1.0, p[i]))
                    var bh = amp * (height - 6)
                    var before = (i + 0.5) / p.length <= cut
                    if (wave.mode === "air") c.fillStyle = before ? "#E8656B" : "#6A7480"
                    else c.fillStyle = before ? Theme.deskButtonOn : "#7C8AA0"
                    c.fillRect(i * step, mid - bh / 2, Math.max(1, step - 0.8), bh)
                }
            }
        }
        Rectangle {   // ponto de mix
            visible: wave.lengthMs > 0 && wave.segueMs > 0
            x: wave.xOf(wave.segueMs) - 1; width: 3; height: parent.height; color: Theme.lcdAmber
        }
        Rectangle {   // agulha (no ar) ou início escolhido (próximo)
            visible: wave.lengthMs > 0 && (wave.mode === "air" || wave.startMs > 0)
            x: wave.xOf(wave.mode === "air" ? (wave.dragMs >= 0 ? wave.dragMs : wave.progressMs) : wave.startMs) - 1
            width: 2; height: parent.height; color: wave.mode === "air" ? "#FFFFFF" : "#2DBE64"
        }
        Rectangle {   // linha e tempo sob o mouse
            visible: wave.hoverMs >= 0 && wave.lengthMs > 0
            x: wave.xOf(wave.hoverMs); width: 1; height: parent.height; color: "#FFFFFF"; opacity: 0.5
        }
        Rectangle {
            visible: wave.hoverMs >= 0 && wave.lengthMs > 0
            x: Math.min(parent.width - width - 2, Math.max(2, wave.xOf(wave.hoverMs) + 4)); y: 2
            width: hoverText.implicitWidth + 8; height: 16; radius: 2; color: "#000000CC"
            Text { id: hoverText; anchors.centerIn: parent; text: decks.fmt(wave.hoverMs); color: "#FFFFFF"; font.family: Theme.lcdFont; font.pixelSize: 11 }
        }
        MouseArea {
            anchors.fill: parent; hoverEnabled: true; cursorShape: wave.lengthMs > 0 ? Qt.PointingHandCursor : Qt.ArrowCursor
            enabled: wave.lengthMs > 0
            onPositionChanged: (m) => { wave.hoverMs = wave.msAt(m.x); if (pressed && wave.mode === "air") wave.dragMs = wave.hoverMs }
            onExited: wave.hoverMs = -1
            onPressed: (m) => { if (wave.mode === "air") wave.dragMs = wave.msAt(m.x) }
            onReleased: (m) => { var ms = wave.msAt(m.x); wave.dragMs = -1; wave.picked(ms) }
            onCanceled: wave.dragMs = -1
        }
    }

    component DeckFrame: Rectangle {
        id: frame
        default property alias content: body.data
        Layout.fillWidth: true
        Layout.fillHeight: true
        color: Theme.deskPanel
        radius: 4
        border.width: 2
        ColumnLayout { id: body; anchors.fill: parent; anchors.margins: 6; spacing: 5 }
    }

    component Badge: Rectangle {
        property string label: ""
        property color tone: Theme.onAir
        visible: label !== ""
        implicitWidth: badgeText.implicitWidth + 14; implicitHeight: 18; radius: 3
        color: tone
        Text { id: badgeText; anchors.centerIn: parent; text: parent.label; color: "#FFFFFF"; font.pixelSize: 12; font.bold: true }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 5

        // ═══ DECK 1: NO AR ═══
        DeckFrame {
            id: airDeck
            objectName: "deckAir"
            Layout.preferredWidth: 6
            border.color: decks.playing && !decks.paused ? Theme.onAir : Theme.deskBorderStrong

            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Cover {
                    objectName: "airCoverBox"
                    Layout.preferredWidth: 96; Layout.preferredHeight: 96
                    url: decks.airInfo.valid ? (decks.airInfo.coverUrl || "") : ""
                    kind: decks.airInfo.valid ? (decks.airInfo.type || "musica") : "musica"
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 3
                    RowLayout {
                        Layout.fillWidth: true; spacing: 8
                        Text { text: "DECK 1"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1 }
                        Badge {
                            objectName: "airStateBadge"
                            // Voz de IA ainda sendo gerada: o que toca é a faixa anterior, então não é "NO AR"
                            label: decks.airInfo.preparing ? "GERANDO VOZ"
                                   : decks.playing ? (decks.paused ? "PAUSADO" : "NO AR") : "PARADO"
                            tone: decks.airInfo.preparing ? "#B7791F"
                                  : decks.playing && !decks.paused ? Theme.onAir : "#4A525C"
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: decks.airInfo.valid
                                  ? decks.airInfo.typeLabel
                                    + (decks.airInfo.sourceFolder ? " · " + decks.airInfo.sourceFolder : "")
                                    + (decks.airInfo.lufs !== null && decks.airInfo.lufs !== undefined ? " · " + Number(decks.airInfo.lufs).toFixed(1) + " LUFS" : "")
                                  : ""
                            color: Theme.deskTextDim; font.pixelSize: 12; elide: Text.ElideLeft; Layout.maximumWidth: 260
                        }
                    }
                    Text {
                        objectName: "airTitleText"
                        text: decks.airInfo.valid ? decks.airInfo.title : (Backend && Backend.currentTrack ? Backend.currentTrack : "Nada no ar")
                        color: Theme.deskText; font.pixelSize: 19; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    Text {
                        objectName: "airArtistText"
                        text: decks.airInfo.valid ? (decks.airInfo.artist || "") : ""
                        color: Theme.deskTextDim; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    Row {
                        spacing: 1
                        visible: decks.airInfo.valid && decks.airInfo.canEditCues
                        Repeater {
                            model: 5
                            Text {
                                text: index < (decks.airInfo.rating || 0) ? "★" : "☆"
                                color: "#FFB547"; font.pixelSize: 15
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: decks.rate(index + 1) }
                            }
                        }
                    }
                }
            }

            WaveBar {
                objectName: "airProgress"
                Layout.fillWidth: true
                mode: "air"
                peaks: decks.airPeaks
                lengthMs: decks.durationMs
                progressMs: decks.positionMs
                introMs: decks.airInfo.valid ? (decks.airInfo.introMs || 0) : 0
                segueMs: decks.airInfo.valid ? (decks.airInfo.segueMs || 0) : 0
                onPicked: (ms) => decks.seekAir(ms)
                Text {
                    anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.leftMargin: 4; anchors.bottomMargin: 1
                    text: decks.durationMs > 0 ? decks.fmt(decks.positionMs) + " / " + decks.fmt(decks.durationMs) : ""
                    color: "#C9CED6"; font.family: Theme.lcdFont; font.pixelSize: 11; style: Text.Outline; styleColor: Theme.deskBg
                }
                Text {
                    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.rightMargin: 4; anchors.bottomMargin: 1
                    textFormat: Text.StyledText
                    text: {
                        var parts = []
                        if (decks.introLeft() >= 0) parts.push("<font color='#85B7EB'>intro " + decks.fmt(decks.introLeft()) + "</font>")
                        if (decks.mixLeft() >= 0) parts.push("<font color='#F5B85C'>mix em " + decks.fmt(decks.mixLeft()) + "</font>")
                        return parts.join("  ")
                    }
                    font.family: Theme.lcdFont; font.pixelSize: 11; style: Text.Outline; styleColor: Theme.deskBg
                }
            }

            RowLayout {
                Layout.fillWidth: true; spacing: 5
                Rectangle {
                    id: remainBox
                    objectName: "airRemaining"
                    readonly property string stage: decks.remainingStage(decks.remaining())
                    readonly property color tint: stage === "end" ? Theme.lcdRed : (stage === "warn" ? Theme.lcdAmber : Theme.deskText)
                    Layout.fillWidth: true; Layout.preferredWidth: 3
                    implicitHeight: 44; radius: 3
                    color: Theme.lcdBg
                    border.color: stage === "normal" ? Theme.deskBorder : tint
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8
                        Column {
                            Text { text: "RESTANTE"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text {
                                text: decks.fmt(decks.remaining(), true)
                                color: remainBox.tint; opacity: remainBox.stage === "end" && !decks.blinkOn ? 0.25 : 1
                                font.family: Theme.lcdFont; font.pixelSize: 22; font.bold: true
                            }
                        }
                        Item { Layout.fillWidth: true }
                        Column {
                            visible: decks.remaining() >= 0 && decks.playing && !decks.paused
                            Text { anchors.right: parent.right; text: "TERMINA ÀS"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { anchors.right: parent.right; text: decks.clockIn(decks.remaining()); color: Theme.deskText; font.family: Theme.lcdFont; font.pixelSize: 16 }
                        }
                    }
                }
                IconButton { Layout.preferredWidth: 1; icon: "next"; primary: true; tip: "Próxima: encerra este item e toca o próximo"; onClicked: if (Backend) Backend.next() }
                IconButton { Layout.preferredWidth: 1; icon: decks.playing && !decks.paused ? "pause" : "play"; hint: "Espaço"; tip: "Pausar / continuar"; onClicked: decks.togglePause() }
                IconButton { Layout.preferredWidth: 1; icon: "cues"; tip: "Editar início, intro e ponto de mix"; enabledState: decks.airInfo.valid && decks.airInfo.canEditCues; onClicked: decks.editCues(decks.airInfo) }
                IconButton { objectName: "stopButton"; Layout.preferredWidth: 1; icon: "stop"; hint: "segure"; ink: "#FF9A9E"; holdMs: 600; tip: "Parar: segure para confirmar"; onClicked: if (Backend) Backend.stop() }
            }
        }

        // ═══ DECK 2: PRÓXIMO ═══
        DeckFrame {
            objectName: "deckNext"
            Layout.preferredWidth: 4
            border.color: decks.nextInfo.valid ? "#2F5C9A" : Theme.deskBorderStrong

            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Cover {
                    objectName: "nextCoverBox"
                    Layout.preferredWidth: 80; Layout.preferredHeight: 80
                    url: decks.nextInfo.valid ? (decks.nextInfo.coverUrl || "") : ""
                    kind: decks.nextInfo.valid ? (decks.nextInfo.type || "musica") : "musica"
                }
                ColumnLayout {
                    Layout.fillWidth: true; Layout.alignment: Qt.AlignTop; spacing: 3
                    RowLayout {
                        Layout.fillWidth: true; spacing: 6
                        Text { text: "DECK 2"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1 }
                        Badge { label: decks.nextInfo.valid ? "PRÓXIMO" : "FIM DA LISTA"; tone: decks.nextInfo.valid ? Theme.nextUp : "#4A525C" }
                        Badge {
                            label: decks.nextInfo.valid && decks.nextInfo.fixedTime ? decks.nextInfo.fixedTime.substring(0, 5) + (decks.nextInfo.timingMode === "hard" ? " CORTA" : " ESPERA") : ""
                            tone: decks.nextInfo.timingMode === "hard" ? "#7A1F24" : "#6A5020"
                        }
                        Item { Layout.fillWidth: true }
                        Text { text: decks.nextInfo.valid ? decks.nextInfo.typeLabel : ""; color: Theme.deskTextDim; font.pixelSize: 12 }
                    }
                    Text {
                        text: decks.nextInfo.valid ? decks.nextInfo.title : "Nenhum item depois deste"
                        color: Theme.deskText; font.pixelSize: 17; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    Text {
                        text: decks.nextInfo.valid ? (decks.nextInfo.artist || "") : ""
                        color: Theme.deskTextDim; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true
                    }
                    Text {
                        objectName: "nextEntersAt"
                        visible: decks.nextInfo.valid && decks.remaining() >= 0 && decks.playing && !decks.paused
                        textFormat: Text.StyledText
                        text: "entra às <font color='#E3E6EA'>" + decks.clockIn(decks.remaining()) + "</font>"
                        color: Theme.deskTextDim; font.pixelSize: 13; font.family: Theme.lcdFont
                    }
                }
            }

            WaveBar {
                objectName: "nextWave"
                Layout.fillWidth: true
                implicitHeight: 40
                mode: "next"
                peaks: decks.nextPeaks
                lengthMs: decks.nextInfo.valid ? (decks.nextInfo.durationMs || 0) : 0
                introMs: decks.nextInfo.valid ? (decks.nextInfo.introMs || 0) : 0
                segueMs: decks.nextInfo.valid ? (decks.nextInfo.segueMs || 0) : 0
                startMs: decks.nextInfo.valid ? (decks.nextInfo.startMs || 0) : 0
                onPicked: (ms) => decks.setNextStart(ms)
                Rectangle {   // início escolhido + botão para voltar ao normal
                    visible: decks.nextInfo.valid && (decks.nextInfo.startMs || 0) > 0
                    anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 2
                    width: startRow.implicitWidth + 8; height: 18; radius: 2; color: "#000000CC"
                    Row {
                        id: startRow; anchors.centerIn: parent; spacing: 4
                        Text { text: "começa em " + decks.fmt(decks.nextInfo.startMs || 0); color: "#8FE0AE"; font.family: Theme.lcdFont; font.pixelSize: 11; anchors.verticalCenter: parent.verticalCenter }
                        Glyph {
                            name: "close"; ink: "#FF9A9E"; width: 14; height: 14; anchors.verticalCenter: parent.verticalCenter
                            MouseArea { anchors.fill: parent; anchors.margins: -3; cursorShape: Qt.PointingHandCursor; onClicked: decks.setNextStart(0) }
                        }
                    }
                }
                Text {
                    visible: decks.nextInfo.valid && (decks.nextInfo.durationMs || 0) > 0 && !((decks.nextInfo.startMs || 0) > 0)
                    anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.rightMargin: 4; anchors.bottomMargin: 1
                    text: "clique para escolher onde começa"
                    color: "#AEB5BF"; font.pixelSize: 11; style: Text.Outline; styleColor: Theme.deskBg
                }
            }

            RowLayout {
                Layout.fillWidth: true; spacing: 5
                Rectangle {
                    Layout.fillWidth: true; Layout.preferredWidth: 2
                    implicitHeight: 44; radius: 3; color: Theme.lcdBg; border.color: Theme.deskBorder
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; spacing: 12
                        Column {
                            Text { text: "DURAÇÃO"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: decks.nextInfo.valid && decks.nextInfo.durationMs > 0 ? decks.fmt(decks.nextInfo.durationMs) : "—"; color: Theme.lcdAmber; font.family: Theme.lcdFont; font.pixelSize: 22; font.bold: true }
                        }
                        Column {
                            visible: decks.nextInfo.valid && (decks.nextInfo.introMs || 0) > 0
                            Text { text: "INTRO"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                            Text { text: decks.fmt(decks.nextInfo.introMs || 0); color: Theme.lcdBlue; font.family: Theme.lcdFont; font.pixelSize: 22; font.bold: true }
                        }
                        Item { Layout.fillWidth: true }
                    }
                }
                IconButton { Layout.preferredWidth: 1; icon: "play"; ink: "#8FE0AE"; hint: "agora"; tip: "Tocar agora: corta o deck 1 e toca este"; enabledState: decks.nextInfo.valid; onClicked: decks.playNextNow() }
                IconButton { Layout.preferredWidth: 1; icon: decks.prelistening ? "stop" : "phones"; hint: "fone"; tip: "Pré-escuta: ouve só no fone do operador"; enabledState: decks.nextInfo.valid && decks.nextInfo.canPrelisten; onClicked: decks.togglePrelisten() }
                IconButton { Layout.preferredWidth: 1; icon: "swap"; hint: "trocar"; tip: "Trocar: inserir outro arquivo nesta posição"; enabledState: decks.nextInfo.valid; onClicked: if (Backend && decks.nextInfo.valid) Backend.openInsertFileDialog("musica", decks.nextInfo.index) }
                IconButton { Layout.preferredWidth: 1; icon: "cues"; tip: "Editar início, intro e ponto de mix"; enabledState: decks.nextInfo.valid && decks.nextInfo.canEditCues; onClicked: decks.editCues(decks.nextInfo) }
            }
        }

        // ═══ VU DE SAÍDA (escala em dB) ═══
        Rectangle {
            id: vu
            objectName: "vuMeter"
            Layout.preferredWidth: 88
            Layout.fillHeight: true
            color: Theme.deskPanel; border.color: Theme.deskBorder; radius: 4
            readonly property var marks: [0, -6, -12, -24, -48]
            function toHeight(level) {
                if (level <= 0.0001) return 0
                var db = 20 * Math.log(level) / Math.LN10
                return Math.max(0, Math.min(1, (db + 48) / 48))
            }
            Text { id: vuTitle; anchors.top: parent.top; anchors.topMargin: 6; anchors.horizontalCenter: parent.horizontalCenter; text: "SAÍDA"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
            Item {
                id: meterArea
                anchors.top: vuTitle.bottom; anchors.bottom: vuLufs.top; anchors.topMargin: 6; anchors.bottomMargin: 4
                anchors.horizontalCenter: parent.horizontalCenter
                width: 70
                Repeater {
                    model: vu.marks
                    Text {
                        x: 0; y: meterArea.height * (1 - (modelData + 48) / 48) - height / 2
                        width: 24; horizontalAlignment: Text.AlignRight
                        text: modelData; color: "#8A929C"; font.family: Theme.lcdFont; font.pixelSize: 12
                    }
                }
                Repeater {
                    model: 2
                    Rectangle {
                        x: 32 + index * 18; width: 14; height: meterArea.height
                        color: Theme.deskButton
                        Rectangle {
                            readonly property real h: vu.toHeight(index === 0 ? decks.leftLevel : decks.rightLevel)
                            anchors.bottom: parent.bottom; width: parent.width
                            height: parent.height * h
                            // verde até -6 dB, âmbar até -1 dB, vermelho acima
                            color: h > 0.979 ? "#E5484D" : (h > 0.875 ? "#E0BC2E" : "#2DBE64")
                        }
                    }
                }
            }
            Text {
                id: vuLufs
                anchors.bottom: parent.bottom; anchors.bottomMargin: 5; anchors.horizontalCenter: parent.horizontalCenter
                text: (decks.airInfo.valid && decks.airInfo.lufs !== null && decks.airInfo.lufs !== undefined)
                      ? (Number(decks.airInfo.lufs).toFixed(0) + " LUFS") : "— LUFS"
                color: Theme.deskTextDim; font.family: Theme.lcdFont; font.pixelSize: 11; font.bold: true
            }
        }
    }

    // ═══ AVISO DE CARIMBO NO AR (por cima do Deck 1) ═══
    Rectangle {
        id: carimboPopup
        objectName: "carimboPopup"
        visible: decks.carimboActive
        z: 10
        x: airDeck.x + 112; y: airDeck.y + 30
        width: airDeck.width - 124; height: 62
        radius: 6
        color: "#3A2A0E"
        border.color: "#F5B85C"; border.width: 2
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 8; spacing: 12
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                Text { text: "CARIMBO NO AR"; color: "#F5B85C"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1 }
                Text { objectName: "carimboTitleText"; text: decks.carimboTitle; color: "#FFFFFF"; font.pixelSize: 16; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: 4; radius: 2; color: Theme.deskBg
                    Rectangle {
                        height: parent.height; radius: 2; color: "#F5B85C"
                        width: decks.carimboDurationMs > 0 ? parent.width * Math.min(1, decks.carimboElapsedMs / decks.carimboDurationMs) : 0
                    }
                }
            }
            Text {
                text: decks.carimboDurationMs > 0 ? decks.fmt(Math.max(0, decks.carimboDurationMs - decks.carimboElapsedMs)) : "—"
                color: "#F5B85C"; font.family: Theme.lcdFont; font.pixelSize: 24; font.bold: true
            }
            IconButton {
                Layout.fillWidth: false; Layout.preferredWidth: 40; implicitHeight: 40
                icon: "close"; ink: "#FF9A9E"; tip: "Cortar o carimbo"
                onClicked: decks.cutCarimbo()
            }
        }
    }
}
