/*
  ENTRADAS E SAÍDAS DE ÁUDIO — roteamento estilo mesa (Configurações > Entradas e saídas de áudio…).
  SAÍDAS: Principal (no ar), Auxiliar 1 e 2 (pré-escutas), cada uma com driver e volume.
  ENTRADAS: um canal por microfone, com nome, driver, volume, medidor e liga/desliga.
  Chaves: playlistOutputDevice, prelistenDeviceId, prelisten2DeviceId, prelistenVolume, prelisten2Volume,
  prelistenTarget, mics [{name,label,volume,enabled}], micClean, micGateDb. Tudo grava na hora.
*/
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Popup {
    id: dlg
    objectName: "audioRoutingDialog"
    readonly property var s: (Backend && Backend.settings) ? Backend.settings : ({})
    property var mics: []
    property var inputs: []
    property var outMain: []
    property var outAux: []
    property var levels: []
    property bool speaking: false

    function save(k, v) { if (!Backend) return; var d = {}; d[k] = v; Backend.updateSettings(d) }
    function saveMics(m) { mics = m; save("mics", m) }
    function reload() {
        if (!Backend) return
        mics = Backend.getMicConfig(); inputs = Backend.getInputDeviceNames()
        outMain = Backend.getAudioDevices(); outAux = Backend.getPrelistenDevices()
    }
    function idxOf(list, key, v) { for (var i = 0; i < list.length; i++) if (list[i][key] === v) return i; return 0 }
    function addAllDetected() {
        var m = mics.slice(), used = m.map(function (x) { return x.name })
        inputs.forEach(function (n) { if (used.indexOf(n) < 0) m.push({ name: n, label: "Entrada " + (m.length + 1), volume: 100, enabled: true }) })
        saveMics(m)
    }
    onOpened: reload()

    width: 820; contentWidth: 820
    height: Math.min(parent ? parent.height - 40 : 760, 780)
    modal: true; focus: true
    anchors.centerIn: Overlay.overlay
    padding: 0
    background: Rectangle { color: Theme.deskPanel; border.color: Theme.deskBorder; radius: 6 }

    Timer { interval: 150; repeat: true; running: dlg.visible && !!Backend
            onTriggered: { dlg.levels = Backend.getMicLevels(); dlg.speaking = Backend.isMicSpeaking() } }

    component DeskCombo: ComboBox {
        id: dc
        implicitHeight: 28
        contentItem: Text { leftPadding: 8; text: dc.displayText; font.pixelSize: 11; color: Theme.deskText; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        background: Rectangle { color: Theme.deskBase; border.color: dc.activeFocus ? Theme.nextUp : Theme.deskBorder; radius: 3 }
        delegate: ItemDelegate {
            width: dc.width
            contentItem: Text { text: dc.textRole ? (modelData[dc.textRole] || "") : modelData; color: Theme.deskText; font.pixelSize: 11; verticalAlignment: Text.AlignVCenter; leftPadding: 8; elide: Text.ElideRight }
            background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
        }
        popup: Popup {
            y: dc.height; width: Math.max(dc.width, 320); implicitHeight: Math.min(contentItem.implicitHeight, 280); padding: 1
            contentItem: ListView { clip: true; implicitHeight: contentHeight; model: dc.popup.visible ? dc.delegateModel : null; currentIndex: dc.highlightedIndex }
            background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 3 }
        }
    }
    component VolSlider: RowLayout {
        id: vs
        property real value: 100
        property real maxV: 150
        signal committed(int v)
        spacing: 6
        Slider { id: sl; Layout.fillWidth: true; from: 0; to: vs.maxV; stepSize: 1; value: vs.value
                 onPressedChanged: if (!pressed) vs.committed(Math.round(value)) }
        Text { text: Math.round(sl.value) + "%"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 36; horizontalAlignment: Text.AlignRight }
    }
    component Head: Text { color: Theme.deskTextDim; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1 }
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
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillWidth: true; implicitHeight: 42; color: Theme.deskBase; radius: 6
            Text { anchors.left: parent.left; anchors.leftMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "ENTRADAS E SAÍDAS DE ÁUDIO"; color: Theme.deskText; font.pixelSize: 13; font.bold: true; font.letterSpacing: 1 }
            Text { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
                   text: "✕"; color: Theme.deskTextDim; font.pixelSize: 14
                   MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: dlg.close() } }
        }

        Flickable {
            Layout.fillWidth: true; Layout.fillHeight: true
            contentWidth: width; contentHeight: body.implicitHeight + 32; clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            ColumnLayout {
                id: body
                x: 16; y: 16; width: parent.width - 32
                spacing: 8

                // ================= SAÍDAS =================
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "SAÍDAS"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1; Layout.fillWidth: true }
                    DeskBtn { label: "↻ Atualizar drivers"; onClicked: { if (Backend) Backend.refreshAudioDevices(); dlg.reload() } }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Head { text: "CANAL"; Layout.preferredWidth: 190 }
                    Head { text: "DRIVER (DISPOSITIVO)"; Layout.fillWidth: true }
                    Head { text: "VOLUME"; Layout.preferredWidth: 200 }
                }
                Repeater {
                    model: [
                        { title: "SAÍDA PRINCIPAL", sub: "No ar (playlist)", kind: "main" },
                        { title: "SAÍDA AUXILIAR 1", sub: "Pré-escuta 1 (FONE 1)", kind: "aux1" },
                        { title: "SAÍDA AUXILIAR 2", sub: "Pré-escuta 2 (FONE 2)", kind: "aux2" }
                    ]
                    delegate: Rectangle {
                        id: outRow
                        required property var modelData
                        readonly property bool isMain: modelData.kind === "main"
                        Layout.fillWidth: true; implicitHeight: 48; radius: 4
                        color: Theme.deskPanelDark; border.color: isMain ? Theme.onAir : Theme.deskBorder
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 10
                            ColumnLayout {
                                Layout.preferredWidth: 180; spacing: 0
                                Text { text: outRow.modelData.title; color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.maximumWidth: 180; elide: Text.ElideRight }
                                Text { text: outRow.modelData.sub; color: Theme.deskTextDim; font.pixelSize: 11; Layout.maximumWidth: 180; elide: Text.ElideRight }
                            }
                            DeskCombo {
                                Layout.fillWidth: true
                                model: outRow.isMain ? dlg.outMain : dlg.outAux
                                textRole: "name"; valueRole: "id"
                                currentIndex: outRow.isMain ? dlg.idxOf(dlg.outMain, "id", Backend ? Backend.getPlaylistOutputDevice() : "")
                                            : dlg.idxOf(dlg.outAux, "id", outRow.modelData.kind === "aux1" ? dlg.s.prelistenDeviceId : dlg.s.prelisten2DeviceId)
                                onActivated: {
                                    if (outRow.isMain) Backend.setPlaylistOutputDevice(currentValue)
                                    else if (outRow.modelData.kind === "aux1") Backend.setPrelistenDevice(currentValue)
                                    else dlg.save("prelisten2DeviceId", currentValue)
                                }
                            }
                            VolSlider {
                                Layout.preferredWidth: 200
                                maxV: outRow.isMain ? 100 : 150
                                value: outRow.isMain ? (Backend ? (Backend.volume || 0) : 100)
                                       : Number((outRow.modelData.kind === "aux1" ? dlg.s.prelistenVolume : dlg.s.prelisten2Volume) || 100)
                                onCommitted: (v) => {
                                    if (outRow.isMain) Backend.setVolume(v)
                                    else dlg.save(outRow.modelData.kind === "aux1" ? "prelistenVolume" : "prelisten2Volume", v)
                                }
                            }
                        }
                    }
                }
                RowLayout {
                    spacing: 6
                    Text { text: "A pré-escuta toca na:"; color: Theme.deskTextDim; font.pixelSize: 12 }
                    Repeater {
                        model: [1, 2]
                        delegate: Rectangle {
                            readonly property bool sel: (dlg.s.prelistenTarget === 2 ? 2 : 1) === modelData
                            implicitWidth: 96; implicitHeight: 26; radius: 3
                            color: sel ? Theme.nextUp : Theme.deskButton; border.color: sel ? Theme.nextUp : Theme.deskBorder
                            Text { anchors.centerIn: parent; text: "AUXILIAR " + modelData; color: parent.sel ? "#FFFFFF" : Theme.deskText; font.pixelSize: 11; font.bold: true }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: dlg.save("prelistenTarget", modelData) }
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.deskBorder; Layout.topMargin: 6; Layout.bottomMargin: 6 }

                // ================= ENTRADAS =================
                RowLayout {
                    Layout.fillWidth: true
                    Text { text: "ENTRADAS (MICROFONES)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1; Layout.fillWidth: true }
                    DeskBtn { label: "Adicionar todos os reconhecidos"; onClicked: dlg.addAllDetected() }
                    DeskBtn { label: "+ Entrada"; onClicked: { var m = dlg.mics.slice(); m.push({ name: "", label: "Entrada " + (m.length + 1), volume: 100, enabled: true }); dlg.saveMics(m) } }
                }
                Text { text: "Os ligados entram juntos no ar quando o LOCUTOR é aberto (Saída Principal). A música abaixa enquanto alguém fala."
                       color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    Head { text: "ENTRADA"; Layout.preferredWidth: 60 }
                    Head { text: "NOME"; Layout.preferredWidth: 120 }
                    Head { text: "DRIVER (DISPOSITIVO)"; Layout.fillWidth: true }
                    Head { text: "VOLUME"; Layout.preferredWidth: 170 }
                    Head { text: "NÍVEL"; Layout.preferredWidth: 70 }
                    Head { text: "LIGADO"; Layout.preferredWidth: 78 }
                }
                Repeater {
                    model: dlg.mics
                    delegate: Rectangle {
                        id: inRow
                        required property var modelData
                        required property int index
                        readonly property bool on: modelData.enabled !== false
                        readonly property int liveIdx: { var n = 0; for (var i = 0; i < index; i++) if (dlg.mics[i].enabled !== false) n++; return on ? n : -1 }
                        readonly property real level: liveIdx >= 0 && liveIdx < dlg.levels.length ? dlg.levels[liveIdx] : -90
                        function upd(k, v) { var m = dlg.mics.slice(); var o = Object.assign({}, m[index]); o[k] = v; m[index] = o; dlg.saveMics(m) }
                        Layout.fillWidth: true; implicitHeight: 44; radius: 4
                        color: Theme.deskPanelDark; border.color: on ? Theme.deskBorderStrong : Theme.deskBorder
                        opacity: on ? 1 : 0.6
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8; spacing: 10
                            Text { text: "IN " + (inRow.index + 1); color: Theme.deskText; font.pixelSize: 12; font.bold: true; Layout.preferredWidth: 50 }
                            TextField {
                                id: lbl; Layout.preferredWidth: 120; Layout.preferredHeight: 28
                                text: inRow.modelData.label || ("Entrada " + (inRow.index + 1))
                                color: Theme.deskText; font.pixelSize: 11; selectByMouse: true
                                background: Rectangle { color: Theme.deskBase; border.color: lbl.activeFocus ? Theme.nextUp : Theme.deskBorder; radius: 3 }
                                onEditingFinished: if (text !== inRow.modelData.label) inRow.upd("label", text)
                            }
                            DeskCombo {
                                Layout.fillWidth: true
                                model: ["Padrão do sistema"].concat(dlg.inputs)
                                currentIndex: Math.max(0, model.indexOf(inRow.modelData.name || "Padrão do sistema"))
                                onActivated: (i) => inRow.upd("name", i === 0 ? "" : model[i])
                            }
                            VolSlider { Layout.preferredWidth: 170; value: inRow.modelData.volume !== undefined ? inRow.modelData.volume : 100
                                        onCommitted: (v) => inRow.upd("volume", v) }
                            Rectangle {
                                Layout.preferredWidth: 70; implicitHeight: 8; radius: 2; color: Theme.deskBase; border.color: Theme.deskBorder
                                Rectangle { height: parent.height; radius: 2; width: parent.width * Math.max(0, Math.min(1, (inRow.level + 60) / 60))
                                            color: inRow.level > -6 ? Theme.onAir : (inRow.level > -20 ? Theme.warn : Theme.ledOn) }
                            }
                            Switch { Layout.preferredWidth: 50; checked: inRow.on; onToggled: inRow.upd("enabled", checked) }
                            Text { text: "✕"; color: Theme.deskTextDim; font.pixelSize: 13; Layout.preferredWidth: 14; visible: dlg.mics.length > 1
                                   MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                               onClicked: { var m = dlg.mics.slice(); m.splice(inRow.index, 1); dlg.saveMics(m) } } }
                        }
                    }
                }

                // Tratamento
                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.deskBorder; Layout.topMargin: 6; Layout.bottomMargin: 6 }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 1
                        Text { text: "TRATAMENTO DE VOZ (BÁSICO DE RÁDIO)"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1 }
                        Text { text: "Corte de graves em 80 Hz, portão de ruído, compressor e limitador em -1 dBFS, em todas as entradas."
                               color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    }
                    Switch { checked: dlg.s.micClean !== false; onToggled: dlg.save("micClean", checked) }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 10; enabled: dlg.s.micClean !== false; opacity: enabled ? 1 : 0.45
                    Text { text: "Portão de ruído"; color: Theme.deskText; font.pixelSize: 12; Layout.preferredWidth: 130 }
                    Slider { id: gate; Layout.fillWidth: true; from: -70; to: -25; stepSize: 1; value: dlg.s.micGateDb !== undefined ? dlg.s.micGateDb : -45
                             onPressedChanged: if (!pressed) dlg.save("micGateDb", Math.round(value)) }
                    Text { text: Math.round(gate.value) + " dB"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 48 }
                }
                Text { text: "Mais à esquerda abre com voz baixa; mais à direita corta mais ruído de fundo (ventilador, rua)."
                       color: Theme.deskTextDim; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            }
        }

        RowLayout {
            Layout.fillWidth: true; Layout.margins: 16; spacing: 8
            Rectangle { width: 10; height: 10; radius: 5; color: dlg.speaking ? Theme.onAir : Theme.ledOff }
            Text { text: dlg.speaking ? "Voz detectada: música abaixada" : (dlg.levels.length ? "Microfones abertos, em silêncio" : "Microfones fechados: abra o LOCUTOR para ver os níveis")
                   color: Theme.deskTextDim; font.pixelSize: 11; Layout.fillWidth: true }
            Text { text: "As mudanças valem na hora."; color: Theme.deskTextDim; font.pixelSize: 11 }
            DeskBtn { label: "Concluir"; primary: true; onClicked: dlg.close() }
        }
    }
}
