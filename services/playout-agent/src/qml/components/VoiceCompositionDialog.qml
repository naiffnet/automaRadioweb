/*
  COMPOSIÇÃO DA LOCUÇÃO — Previsão do tempo e Hora certa (Ferramentas > Composição da locução…).
  Grava na hora (Backend.updateSettings). Chaves, com prefixo "weather" ou "timecheck":
  <p>VinhetaBefore, <p>VinhetaAfter, <p>BedPath, <p>BedVolume, <p>Voice, <p>Speed (+ timecheckTemp).
  Montagem em src/audio/composer.py; "Ouvir" toca na pré-escuta, sem ir ao ar.
*/
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Popup {
    id: dlg
    objectName: "voiceCompositionDialog"
    property string prefix: "weather"            // "weather" ou "timecheck"
    readonly property var s: (Backend && Backend.settings) ? Backend.settings : ({})
    property var voices: []
    property bool busy: false                    // gerando/compondo para a pré-escuta
    function startPreview(fn) { if (!Backend || busy) return; busy = true; busyPoll.ticks = 0; fn(); busyPoll.start() }
    onClosed: if (Backend) Backend.stopPrelisten()
    Timer {
        id: busyPoll; interval: 300; repeat: true; property int ticks: 0
        onTriggered: { ticks++; if ((ticks > 1 && !Backend.isPreviewBusy()) || ticks > 400) { dlg.busy = false; stop() } }
    }

    function val(key, def) { var v = s[prefix + key]; return (v === undefined || v === null || v === "") ? def : v }
    function save(key, v) { if (!Backend) return; var d = {}; d[key] = v; Backend.updateSettings(d) }
    function openFor(p) { prefix = p || "weather"; voices = Backend ? Backend.getAiVoices() : []; open() }
    function shortName(p) { return p ? p.replace(/\\/g, "/").split("/").pop() : "" }

    width: 560
    contentWidth: 560
    modal: true; focus: true
    anchors.centerIn: Overlay.overlay
    padding: 0
    background: Rectangle { color: Theme.deskPanel; border.color: Theme.deskBorder; radius: 6 }

    component DeskBtn: Rectangle {
        id: db
        property string label: ""
        property bool primary: false
        signal clicked()
        implicitWidth: dbt.implicitWidth + 22; implicitHeight: 28; radius: 3
        color: primary ? Theme.nextUp : (dbm.containsMouse ? Theme.deskHover : Theme.deskButton)
        border.color: primary ? Theme.nextUp : Theme.deskBorder
        Text { id: dbt; anchors.centerIn: parent; text: db.label; color: db.primary ? "#FFFFFF" : Theme.deskText; font.pixelSize: 12; font.bold: db.primary }
        MouseArea { id: dbm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: db.clicked() }
    }

    // Linha "rótulo | caminho | Arquivo… Pasta… Limpar"
    component PathRow: ColumnLayout {
        id: pr
        property string label: ""
        property string key: ""
        property string empty: "Nenhuma"
        property bool fileBtn: true
        readonly property string path: dlg.val(pr.key, "")
        Layout.fillWidth: true; spacing: 4
        Text { text: pr.label; color: Theme.deskTextDim; font.pixelSize: 11 }
        RowLayout {
            Layout.fillWidth: true; spacing: 6
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 28; radius: 3; color: Theme.deskBase; border.color: Theme.deskBorder; clip: true
                Text { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; verticalAlignment: Text.AlignVCenter; elide: Text.ElideLeft
                       text: pr.path || pr.empty; color: pr.path ? Theme.deskText : Theme.deskTextDim; font.pixelSize: 12 }
            }
            DeskBtn { label: "▶"; visible: pr.path !== ""; onClicked: if (Backend) Backend.previewPath(pr.path) }
            DeskBtn { label: "Arquivo…"; visible: pr.fileBtn; onClicked: if (Backend) Backend.pickSettingPath(dlg.prefix + pr.key, false) }
            DeskBtn { label: "Pasta…"; onClicked: if (Backend) Backend.pickSettingPath(dlg.prefix + pr.key, true) }
            DeskBtn { label: "Limpar"; visible: pr.path !== ""; onClicked: dlg.save(dlg.prefix + pr.key, "") }
        }
    }

    ColumnLayout {
        width: dlg.contentWidth
        spacing: 0

        Rectangle {
            Layout.fillWidth: true; implicitHeight: 42; color: Theme.deskBase; radius: 6
            Text { anchors.left: parent.left; anchors.leftMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "COMPOSIÇÃO DA LOCUÇÃO"; color: Theme.deskText; font.pixelSize: 13; font.bold: true; font.letterSpacing: 1 }
            Text { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "✕"; color: Theme.deskTextDim; font.pixelSize: 14
                   MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: dlg.close() } }
        }

        RowLayout {
            Layout.fillWidth: true; Layout.margins: 16; Layout.bottomMargin: 4; spacing: 0
            Repeater {
                model: [{ k: "weather", t: "PREVISÃO DO TEMPO" }, { k: "timecheck", t: "HORA CERTA" }]
                delegate: Rectangle {
                    readonly property bool sel: dlg.prefix === modelData.k
                    Layout.fillWidth: true; implicitHeight: 30
                    color: sel ? Theme.nextUp : (tabM.containsMouse ? Theme.deskHover : Theme.deskButton)
                    border.color: sel ? Theme.nextUp : Theme.deskBorder
                    Text { anchors.centerIn: parent; text: modelData.t; font.pixelSize: 11; font.bold: true; color: parent.sel ? "#FFFFFF" : Theme.deskTextDim }
                    MouseArea { id: tabM; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: dlg.prefix = modelData.k }
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true; Layout.margins: 16; spacing: 12

            Text { text: "SEQUÊNCIA NO AR"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1 }
            PathRow { label: "1. Vinheta antes (arquivo, ou pasta para sortear)"; key: "VinhetaBefore" }
            PathRow { label: "2. Fundo musical por baixo da voz (pasta: sorteia um)"; key: "BedPath"; empty: "Sem fundo" }
            RowLayout {
                Layout.fillWidth: true; spacing: 10; enabled: dlg.val("BedPath", "") !== ""; opacity: enabled ? 1 : 0.45
                Text { text: "Volume do fundo"; color: Theme.deskText; font.pixelSize: 12; Layout.preferredWidth: 140 }
                Slider {
                    id: bedVol; Layout.fillWidth: true; from: 5; to: 60; stepSize: 1
                    value: Number(dlg.val("BedVolume", 25))
                    onPressedChanged: if (!pressed) dlg.save(dlg.prefix + "BedVolume", Math.round(value))
                }
                Text { text: Math.round(bedVol.value) + "%"; color: Theme.deskTextDim; font.pixelSize: 12; Layout.preferredWidth: 40 }
            }
            PathRow { label: "3. Vinheta depois"; key: "VinhetaAfter" }

            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.deskBorder }
            Text { text: "VOZ DO ROBÔ"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1 }

            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Text { text: "Voz"; color: Theme.deskText; font.pixelSize: 12; Layout.preferredWidth: 140 }
                ComboBox {
                    id: voiceBox; Layout.fillWidth: true; Layout.preferredHeight: 28
                    model: dlg.voices; textRole: "name"
                    displayText: currentIndex >= 0 && dlg.voices[currentIndex] ? dlg.voices[currentIndex].name + " — " + dlg.voices[currentIndex].description : "Eduardo"
                    currentIndex: { var id = dlg.val("Voice", "locutor1"); for (var i = 0; i < dlg.voices.length; i++) if (dlg.voices[i].id === id) return i; return 0 }
                    onActivated: (i) => dlg.save(dlg.prefix + "Voice", dlg.voices[i].id)
                }
                DeskBtn { label: "▶ Testar voz"; enabled: !dlg.busy; opacity: enabled ? 1 : 0.5
                          onClicked: dlg.startPreview(function() { Backend.previewVoice(dlg.voices[voiceBox.currentIndex] ? dlg.voices[voiceBox.currentIndex].id : "locutor1", spd.value) }) }
            }
            Text { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.deskTextDim; font.pixelSize: 11
                   text: "Eduardo, Cadu e Jeff (Piper) geram em segundos. Dora e Alex (Kokoro) soam mais naturais, mas levam até 1 min: a previsão é gerada antes, enquanto a música anterior toca." }
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Text { text: "Velocidade"; color: Theme.deskText; font.pixelSize: 12; Layout.preferredWidth: 140 }
                Slider {
                    id: spd; Layout.fillWidth: true; from: 0.8; to: 1.3; stepSize: 0.05
                    value: Number(dlg.val("Speed", 1.0)) || 1.0
                    onPressedChanged: if (!pressed) dlg.save(dlg.prefix + "Speed", Math.round(value * 100) / 100)
                }
                Text { text: spd.value.toFixed(2) + "x"; color: Theme.deskTextDim; font.pixelSize: 12; Layout.preferredWidth: 40 }
            }
            RowLayout {
                visible: dlg.prefix === "timecheck"; Layout.fillWidth: true
                Text { text: "Dizer a temperatura junto com a hora"; color: Theme.deskText; font.pixelSize: 12; Layout.fillWidth: true }
                Switch { checked: dlg.s.timecheckTemp !== false; onToggled: dlg.save("timecheckTemp", checked) }
            }

            Rectangle {
                Layout.fillWidth: true; implicitHeight: sumText.implicitHeight + 16; radius: 3
                color: Theme.deskBase; border.color: Theme.deskBorder
                Text { id: sumText; anchors.fill: parent; anchors.margins: 8; wrapMode: Text.WordWrap; color: Theme.deskText; font.pixelSize: 12
                       text: {
                           var p = []
                           if (dlg.val("VinhetaBefore", "")) p.push("vinheta " + dlg.shortName(dlg.val("VinhetaBefore", "")))
                           p.push("voz" + (dlg.val("BedPath", "") ? " sobre fundo a " + Math.round(bedVol.value) + "%" : ""))
                           if (dlg.val("VinhetaAfter", "")) p.push("vinheta " + dlg.shortName(dlg.val("VinhetaAfter", "")))
                           return "No ar: " + p.join("  →  ")
                       } }
            }
        }

        RowLayout {
            Layout.fillWidth: true; Layout.margins: 16; Layout.topMargin: 0; spacing: 8
            BusyIndicator { running: dlg.busy; visible: dlg.busy; Layout.preferredWidth: 24; Layout.preferredHeight: 24 }
            Text { text: dlg.busy ? "Gerando a voz e montando a composição…" : "Ouvir toca na pré-escuta, sem ir ao ar."
                   color: dlg.busy ? Theme.deskText : Theme.deskTextDim; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight }
            DeskBtn { label: "■ Parar"; onClicked: if (Backend) Backend.stopPrelisten() }
            DeskBtn { label: dlg.busy ? "Compondo…" : "▶ Ouvir tudo"; enabled: !dlg.busy; opacity: enabled ? 1 : 0.5
                      onClicked: dlg.startPreview(function() { Backend.previewComposition(dlg.prefix) }) }
            DeskBtn { label: "Concluir"; primary: true; onClicked: dlg.close() }
        }
    }
}
