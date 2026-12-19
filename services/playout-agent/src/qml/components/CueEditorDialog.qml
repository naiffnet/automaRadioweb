/*
═══════════════════════════════════════════════════════════════════════════════
                CUE EDITOR DIALOG - Editor Gráfico de Cue Points (P2-4)
═══════════════════════════════════════════════════════════════════════════════
Exibe forma de onda (picos), marcadores arrastáveis (Cue-In, Intro, Segue),
pré-escuta de trechos e salvamento no índice local.
*/

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import ".."

Popup {
    id: cueEditorRoot
    modal: true
    focus: true
    anchors.centerIn: parent
    width: Math.min(820, parent ? parent.width - 40 : 820)
    height: 400
    padding: 16
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    property string trackPath: ""
    property string trackTitle: ""
    property var peaks: []
    property int durationMs: 0
    property int cueInMs: 0
    property int introMs: 0
    property int segueMs: 0
    property string activeMarker: ""

    function openForTrack(path, title, durMs) {
        trackPath = path || ""
        trackTitle = title || ""
        durationMs = Math.max(1000, durMs || 0)
        peaks = []
        cueInMs = 0
        introMs = 0
        segueMs = durationMs

        if (Backend && trackPath !== "") {
            var cues = Backend.getCuePoints(trackPath) || {}
            if (cues.duration_ms && cues.duration_ms > 0) durationMs = cues.duration_ms
            if (cues.cue_in_ms !== undefined && cues.cue_in_ms !== null) cueInMs = Math.max(0, cues.cue_in_ms)
            if (cues.intro_ms !== undefined && cues.intro_ms !== null) introMs = Math.max(0, cues.intro_ms)
            if (cues.segue_ms !== undefined && cues.segue_ms !== null && cues.segue_ms > 0) {
                segueMs = Math.min(durationMs, cues.segue_ms)
            } else {
                segueMs = durationMs
            }
            peaks = Backend.getWaveform(trackPath, 400) || []
        }
        waveCanvas.requestPaint()
        open()
    }

    function formatMs(ms) {
        var totalSec = Math.max(0, Math.floor(ms / 1000))
        var m = Math.floor(totalSec / 60)
        var s = totalSec % 60
        var d = Math.floor((ms % 1000) / 100)
        return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s + "." + d
    }

    background: Rectangle {
        color: Theme.deskPanelDark
        border.color: Theme.deskBorder
        border.width: 1
        radius: 4
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // Cabeçalho
        RowLayout {
            Layout.fillWidth: true
            Text {
                text: "Editor de Cue Points — " + (cueEditorRoot.trackTitle || "Faixa")
                color: Theme.deskText
                font.pixelSize: 15
                font.bold: true
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Button {
                text: "✕"
                onClicked: cueEditorRoot.close()
                background: Rectangle { color: "transparent" }
                contentItem: Text { text: parent.text; color: Theme.deskTextDim; font.bold: true }
            }
        }

        // Área da Forma de Onda
        Rectangle {
            id: waveBox
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Theme.deskBase
            border.color: Theme.deskBorder
            radius: 3
            clip: true

            Canvas {
                id: waveCanvas
                anchors.fill: parent
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    var midY = height / 2

                    // Linha central
                    ctx.strokeStyle = "#333333"
                    ctx.lineWidth = 1
                    ctx.beginPath()
                    ctx.moveTo(0, midY)
                    ctx.lineTo(width, midY)
                    ctx.stroke()

                    // Picos da forma de onda
                    var p = cueEditorRoot.peaks
                    if (p && p.length > 0) {
                        ctx.fillStyle = "#3b82f6"
                        var step = width / p.length
                        for (var i = 0; i < p.length; i++) {
                            var amp = Math.max(0.02, Math.min(1.0, p[i]))
                            var barH = amp * (height * 0.85)
                            ctx.fillRect(i * step, midY - barH / 2, Math.max(1, step - 0.5), barH)
                        }
                    }

                    // Marcadores verticais
                    var dur = Math.max(1, cueEditorRoot.durationMs)
                    function drawMarker(ms, color, label) {
                        var x = Math.max(0, Math.min(width - 2, (ms / dur) * width))
                        ctx.strokeStyle = color
                        ctx.lineWidth = 2
                        ctx.beginPath()
                        ctx.moveTo(x, 0)
                        ctx.lineTo(x, height)
                        ctx.stroke()
                        ctx.fillStyle = color
                        ctx.font = "bold 10px sans-serif"
                        ctx.fillText(label, Math.min(x + 4, width - 50), 14)
                    }

                    drawMarker(cueEditorRoot.cueInMs, "#22c55e", "IN")
                    if (cueEditorRoot.introMs > 0) {
                        drawMarker(cueEditorRoot.introMs, "#eab308", "INTRO")
                    }
                    drawMarker(cueEditorRoot.segueMs, "#ef4444", "SEGUE")
                }
            }

            // Arrastar marcador mais próximo
            MouseArea {
                anchors.fill: parent
                onPressed: function(mouse) {
                    var dur = Math.max(1, cueEditorRoot.durationMs)
                    var ms = Math.round((mouse.x / width) * dur)
                    var dIn = Math.abs(ms - cueEditorRoot.cueInMs)
                    var dIntro = Math.abs(ms - cueEditorRoot.introMs)
                    var dSegue = Math.abs(ms - cueEditorRoot.segueMs)
                    if (dIn <= dIntro && dIn <= dSegue) cueEditorRoot.activeMarker = "in"
                    else if (dIntro <= dIn && dIntro <= dSegue) cueEditorRoot.activeMarker = "intro"
                    else cueEditorRoot.activeMarker = "segue"
                    updateMarker(mouse.x)
                }
                onPositionChanged: function(mouse) {
                    if (pressed) updateMarker(mouse.x)
                }
                onReleased: cueEditorRoot.activeMarker = ""

                function updateMarker(x) {
                    var dur = Math.max(1, cueEditorRoot.durationMs)
                    var ms = Math.max(0, Math.min(dur, Math.round((x / width) * dur)))
                    if (cueEditorRoot.activeMarker === "in") {
                        cueEditorRoot.cueInMs = Math.min(ms, cueEditorRoot.segueMs)
                    } else if (cueEditorRoot.activeMarker === "intro") {
                        cueEditorRoot.introMs = Math.max(cueEditorRoot.cueInMs, Math.min(ms, cueEditorRoot.segueMs))
                    } else if (cueEditorRoot.activeMarker === "segue") {
                        cueEditorRoot.segueMs = Math.max(cueEditorRoot.cueInMs, ms)
                    }
                    waveCanvas.requestPaint()
                }
            }
        }

        // Valores e Pré-escuta
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            Text { text: "Cue-In: " + cueEditorRoot.formatMs(cueEditorRoot.cueInMs); color: "#22c55e"; font.bold: true }
            Text { text: "Intro: " + cueEditorRoot.formatMs(cueEditorRoot.introMs); color: "#eab308"; font.bold: true }
            Text { text: "Segue: " + cueEditorRoot.formatMs(cueEditorRoot.segueMs); color: "#ef4444"; font.bold: true }
            Item { Layout.fillWidth: true }

            Button {
                text: "▶ Pré-escuta"
                onClicked: if (Backend && cueEditorRoot.trackPath) Backend.playPrelisten(cueEditorRoot.trackPath)
            }
            Button {
                text: "■ Parar"
                onClicked: if (Backend) Backend.stopPrelisten()
            }
            Button {
                text: "Salvar Cues"
                onClicked: {
                    if (Backend && cueEditorRoot.trackPath) {
                        Backend.saveCuePoints(
                            cueEditorRoot.trackPath,
                            cueEditorRoot.cueInMs,
                            cueEditorRoot.introMs,
                            cueEditorRoot.segueMs
                        )
                    }
                    cueEditorRoot.close()
                }
            }
        }
    }
}
