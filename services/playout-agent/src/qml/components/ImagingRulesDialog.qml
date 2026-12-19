/*
  VINHETAS E CARIMBOS — pasta e regras de intervalo (Ferramentas > Vinhetas e carimbos…).
  Cada campo grava na hora (Backend.updateSettings). Chaves lidas pelo motor ImagingRule:
  <prefixo>Enabled, <prefixo>Path, <prefixo>EveryNSongs, <prefixo>EveryMinutes,
  <prefixo>MinGapMinutes, <prefixo>Hours e carimbosOffset (segundos após o início).
*/
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Popup {
    id: dlg
    objectName: "imagingRulesDialog"
    property string prefix: "vinhetas"           // "vinhetas" ou "carimbos"
    readonly property bool isCarimbo: prefix === "carimbos"
    readonly property var s: (Backend && Backend.settings) ? Backend.settings : ({})

    function val(key, def) { var v = s[prefix + key]; return (v === undefined || v === null || v === "") ? def : v }
    function save(key, v) { if (!Backend) return; var d = {}; d[key] = v; Backend.updateSettings(d) }
    function openFor(p) { prefix = p || "vinhetas"; open() }
    function summary() {
        var n = Number(val("EveryNSongs", 1)), m = Number(val("EveryMinutes", 0)), g = Number(val("MinGapMinutes", 0))
        var h = String(val("Hours", "")), parts = []
        if (n > 0) parts.push(n === 1 ? "a cada música" : "a cada " + n + " músicas")
        if (m > 0) parts.push("a cada " + m + " min")
        if (!parts.length) return "Nenhum intervalo definido: não vai tocar."
        var t = (isCarimbo ? "Carimbo " : "Vinheta ") + parts.join(" ou ")
        if (g > 0) t += ", nunca antes de " + g + " min da última"
        t += h ? ", só das " + h.replace(/-/g, "h às ").replace(/,\s*/g, "h e das ") + "h" : ", o dia todo"
        if (isCarimbo) t += ", entrando " + (s.carimbosOffset !== undefined ? s.carimbosOffset : 5) + " s após o início"
        return t + "."
    }

    width: 560
    contentWidth: 560
    modal: true; focus: true
    anchors.centerIn: Overlay.overlay
    padding: 0
    background: Rectangle { color: Theme.deskPanel; border.color: Theme.deskBorder; radius: 6 }

    component FieldRow: RowLayout {
        id: fr
        property string label: ""
        property string hint: ""
        property string key: ""
        property var def: 0
        property string suffix: ""
        property bool global: false               // chave sem prefixo (carimbosOffset)
        Layout.fillWidth: true
        spacing: 10
        ColumnLayout {
            Layout.fillWidth: true; spacing: 1
            Text { text: fr.label; color: Theme.deskText; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight }
            Text { text: fr.hint; visible: fr.hint !== ""; color: Theme.deskTextDim; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight }
        }
        TextField {
            id: tf
            Layout.preferredWidth: fr.suffix === "" ? 130 : 60
            Layout.preferredHeight: 28
            text: String(fr.global ? (dlg.s[fr.key] !== undefined ? dlg.s[fr.key] : fr.def) : dlg.val(fr.key, fr.def))
            color: Theme.deskText; font.pixelSize: 12
            horizontalAlignment: fr.suffix === "" ? Text.AlignLeft : Text.AlignHCenter
            validator: fr.suffix === "" ? null : intVal
            IntValidator { id: intVal; bottom: 0; top: 999 }
            background: Rectangle { color: Theme.deskBase; border.color: tf.activeFocus ? Theme.nextUp : Theme.deskBorder; radius: 3 }
            onEditingFinished: dlg.save(fr.global ? fr.key : dlg.prefix + fr.key, fr.suffix === "" ? text.trim() : Number(text || 0))
        }
        Text { text: fr.suffix; visible: fr.suffix !== ""; color: Theme.deskTextDim; font.pixelSize: 12; Layout.preferredWidth: 58 }
    }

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

    ColumnLayout {
        width: dlg.contentWidth
        spacing: 0

        // Cabeçalho
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 42; color: Theme.deskBase; radius: 6
            Text { anchors.left: parent.left; anchors.leftMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "VINHETAS E CARIMBOS"; color: Theme.deskText; font.pixelSize: 13; font.bold: true; font.letterSpacing: 1 }
            Text { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "✕"; color: Theme.deskTextDim; font.pixelSize: 14
                   MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: dlg.close() } }
        }

        // Abas
        RowLayout {
            Layout.fillWidth: true; Layout.margins: 16; Layout.bottomMargin: 4; spacing: 0
            Repeater {
                model: [{ k: "vinhetas", t: "VINHETAS (entre músicas)" }, { k: "carimbos", t: "CARIMBOS (sobre a música)" }]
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

            // Liga/desliga (mesmo botão da barra de operação)
            RowLayout {
                Layout.fillWidth: true
                Text { text: dlg.isCarimbo ? "Carimbos automáticos" : "Vinhetas automáticas"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.fillWidth: true }
                Switch {
                    id: onSwitch
                    checked: dlg.s[dlg.prefix + "Enabled"] === true
                    onToggled: dlg.save(dlg.prefix + "Enabled", checked)
                }
                Text { text: onSwitch.checked ? "LIGADO" : "DESLIGADO"; color: onSwitch.checked ? Theme.ledOn : Theme.deskTextDim; font.pixelSize: 11; font.bold: true; Layout.preferredWidth: 70 }
            }

            // Pasta ou arquivo
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4
                Text { text: "Pasta (sorteia sem repetir) ou arquivo único"; color: Theme.deskTextDim; font.pixelSize: 11 }
                RowLayout {
                    Layout.fillWidth: true; spacing: 6
                    Rectangle {
                        Layout.fillWidth: true; implicitHeight: 28; radius: 3; color: Theme.deskBase; border.color: Theme.deskBorder; clip: true
                        Text { anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8; verticalAlignment: Text.AlignVCenter; elide: Text.ElideLeft
                               text: dlg.val("Path", "") || "Nenhuma pasta escolhida"; color: dlg.val("Path", "") ? Theme.deskText : Theme.deskTextDim; font.pixelSize: 12 }
                    }
                    DeskBtn { label: "Pasta…"; onClicked: if (Backend) { if (dlg.isCarimbo) Backend.openCarimboFolderDialog(); else Backend.openVinhetaFolderDialog() } }
                    DeskBtn { label: "Arquivo…"; onClicked: if (Backend) { if (dlg.isCarimbo) Backend.openCarimboFileDialog(); else Backend.openVinhetaFileDialog() } }
                    DeskBtn { label: "Limpar"; visible: dlg.val("Path", "") !== ""; onClicked: dlg.save(dlg.prefix + "Path", "") }
                }
            }

            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.deskBorder }
            Text { text: "QUANDO TOCAR"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1 }

            FieldRow { label: dlg.isCarimbo ? "A cada quantas músicas" : "Depois de quantas músicas"; hint: "0 = não contar músicas"; key: "EveryNSongs"; def: 1; suffix: "músicas" }
            FieldRow { label: "Ou a cada quantos minutos"; hint: "0 = não usar o relógio"; key: "EveryMinutes"; def: 0; suffix: "minutos" }
            FieldRow { label: "Intervalo mínimo entre duas"; hint: "Evita que saiam coladas (0 = sem limite)"; key: "MinGapMinutes"; def: 0; suffix: "minutos" }
            FieldRow { label: "Só nestes horários"; hint: "Ex.: 06-12, 14-22  (vazio = o dia todo)"; key: "Hours"; def: "" }
            FieldRow { visible: dlg.isCarimbo; label: "Entrar quantos segundos após o início"; hint: "Momento do carimbo sobre a música"; key: "carimbosOffset"; def: 5; suffix: "segundos"; global: true }

            // Resumo em português
            Rectangle {
                Layout.fillWidth: true; implicitHeight: sumText.implicitHeight + 16; radius: 3
                color: Theme.deskBase; border.color: Theme.deskBorder
                Text { id: sumText; anchors.fill: parent; anchors.margins: 8; wrapMode: Text.WordWrap
                       text: dlg.summary(); color: Theme.deskText; font.pixelSize: 12 }
            }
        }

        RowLayout {
            Layout.fillWidth: true; Layout.margins: 16; Layout.topMargin: 0
            Text { text: "As mudanças valem na hora."; color: Theme.deskTextDim; font.pixelSize: 11; Layout.fillWidth: true }
            DeskBtn { label: "Concluir"; primary: true; onClicked: dlg.close() }
        }
    }
}
