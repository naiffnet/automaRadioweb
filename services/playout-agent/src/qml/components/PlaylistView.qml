/*
═══════════════════════════════════════════════════════════════════════════════
                         PLAYLIST VIEW - Lista de Reprodução
═══════════════════════════════════════════════════════════════════════════════

Componente que exibe a fila de reprodução com metadados e controles individuais.

Sinais:
    - addRequested(): O usuário clicou no botão adicionar
    - playRequested(int index): Solicitação para tocar um índice específico
    - pauseRequested(int index): Solicitação para pausar um índice
    - stopRequested(): Solicitação para parar a reprodução
    - removeRequested(int index): Solicitação para remover um item
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Rectangle {
    id: playlistRoot
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES PÚBLICAS
    // ═══════════════════════════════════════════════════════════
    property var model: null
    property int currentIndex: -1
    property bool isPlaying: false
    property bool isPaused: false
    property var dragSession: null

    function hitTestDrop(localX, localY) {
        if (playlistRoot.locked) return -1
        var pt = playlistDropContainer.mapFromItem(playlistRoot, localX, localY)
        if (pt.x < 0 || pt.x > playlistDropContainer.width) return -1
        if (pt.y < -28 || pt.y > playlistDropContainer.height + 24) return -1
        return playlistDropArea.computeDropIndex(Math.max(0, pt.y))
    }
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal imagingRulesRequested(string kind)   // abre a janela Vinhetas e carimbos
    signal requestAdd()
    signal requestPlay(int index)
    signal requestPause(int index)
    signal requestStop()
    signal requestRemove(int index)
    
    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA (mesa escura, cores fixas por estado)
    // ═══════════════════════════════════════════════════════════
    color: Theme.deskPanelDark
    radius: 0
    border.color: Theme.deskBorder
    border.width: 1
    clip: true

    // ═══════════════════════════════════════════════════════════
    // ESTADO E AÇÕES (layout Pro 2, UI-3)
    // ═══════════════════════════════════════════════════════════
    signal cueEditorRequested(string path, string title, int durationMs)

    property int nextIndex: -1
    readonly property bool locked: !!(Backend && Backend.controlsLocked)
    // Inserções da barra entram logo depois do item no ar.
    readonly property int insertPos: currentIndex + 1

    function refreshNext() { nextIndex = Backend ? Backend.getNextIndex() : -1 }

    function rowState(idx, fixed) {
        if (idx === currentIndex && isPlaying) return "air"
        if (idx === nextIndex) return "next"
        if (currentIndex >= 0 && idx < currentIndex) return "done"
        if (fixed) return "fixed"
        return ""
    }
    function typeLabel(cat, ai) {
        if (ai) return "Locução IA"
        var c = String(cat || "musica").toLowerCase()
        var map = { "musica": "Música", "vinheta": "Vinheta", "vinhetas": "Vinheta", "carimbo": "Vinheta",
                    "comercial": "Comercial", "noticias": "Notícia", "locucao": "Locução", "meteorologista": "Locução" }
        return map[c] || (c.charAt(0).toUpperCase() + c.slice(1))
    }
    function insertAi(task, pos) { if (Backend) Backend.addAiTask(task, "manual", pos) }
    function insertFile(category, pos) { if (Backend) Backend.openInsertFileDialog(category, pos) }
    // "Tocar depois": leva o item para logo depois do que está no ar.
    function playAfterCurrent(idx) {
        if (!Backend || idx < 0) return
        var target = idx > currentIndex ? currentIndex + 1 : currentIndex
        if (target !== idx && target >= 0) Backend.moveInPlaylist(idx, target)
    }
    function durationToMs(text) {
        var p = String(text || "").split(":")
        if (p.length !== 2) return 0
        return ((parseInt(p[0]) || 0) * 60 + (parseInt(p[1]) || 0)) * 1000
    }
    function coverToUrl(p) {
        if (!p) return ""
        var s = String(p).replace(/\\/g, "/")
        if (s.indexOf("file://") === 0) return s
        if (s.indexOf("/") === 0) return "file://" + s
        return "file:///" + s
    }

    Connections {
        target: Backend
        ignoreUnknownSignals: true
        function onCurrentTrackChanged() { playlistRoot.refreshNext() }
        function onPlaylistChanged() { playlistRoot.refreshNext() }
    }
    Component.onCompleted: refreshNext()

    component BarButton: Rectangle {
        id: bb
        property string label: ""
        property string tip: ""
        signal clicked()
        implicitWidth: bbText.implicitWidth + 18
        implicitHeight: 30
        radius: 3
        color: bbMouse.pressed ? Theme.deskBorderStrong : (bbMouse.containsMouse ? Theme.deskButtonOn : Theme.deskHover)
        border.color: Theme.deskBorderStrong
        opacity: playlistRoot.locked ? 0.45 : 1
        Text { id: bbText; anchors.centerIn: parent; text: bb.label; color: Theme.deskText; font.pixelSize: 12 }
        MouseArea { id: bbMouse; anchors.fill: parent; hoverEnabled: true; enabled: !playlistRoot.locked; cursorShape: Qt.PointingHandCursor; onClicked: bb.clicked() }
        ToolTip.visible: bbMouse.containsMouse && tip !== ""
        ToolTip.text: tip
        ToolTip.delay: 400
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 0

        // ── Cabeçalho ──────────────────────────────────────────
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 32
            color: Theme.deskButton
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 6; spacing: 10
                Text { text: "PLAYLIST"; color: Theme.deskText; font.pixelSize: 12; font.bold: true; font.letterSpacing: 1 }
                Text { text: playlistListView.count + (playlistListView.count === 1 ? " item" : " itens"); color: Theme.deskTextDim; font.pixelSize: 12 }
                Text {
                    visible: playlistRoot.locked
                    text: "Controles travados durante um evento agendado"
                    color: Theme.warn; font.pixelSize: 12; font.bold: true
                }
                Item { Layout.fillWidth: true }
                BarButton { label: "Regras de vinhetas…"; tip: "Pasta, intervalo e rotação das vinhetas"; onClicked: playlistRoot.imagingRulesRequested("vinhetas") }
                BarButton { label: "Regras de carimbos…"; tip: "Pasta, momento e rotação dos carimbos"; onClicked: playlistRoot.imagingRulesRequested("carimbos") }
            }
        }

        // ── Barra Inserir ──────────────────────────────────────
        Rectangle {
            objectName: "insertBar"
            Layout.fillWidth: true
            implicitHeight: insertFlow.implicitHeight + 10
            color: Theme.deskRaised
            border.color: Theme.deskBorder
            Flow {
                id: insertFlow
                anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: 8; anchors.rightMargin: 8
                spacing: 4
                Text { text: "INSERIR"; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; height: 30; verticalAlignment: Text.AlignVCenter; rightPadding: 4 }
                BarButton { label: "+ Música"; tip: "Arquivos de áudio, logo depois do item no ar"; onClicked: playlistRoot.insertFile("musica", playlistRoot.insertPos) }
                BarButton { label: "+ Pasta"; tip: "Todas as músicas de uma pasta, no fim da lista"; onClicked: if (Backend) Backend.openFolderDialog() }
                BarButton { label: "Comercial"; tip: "Spot comercial, logo depois do item no ar"; onClicked: playlistRoot.insertFile("comercial", playlistRoot.insertPos) }
                BarButton { label: "Notícias IA"; tip: "Giro de notícias com voz gerada"; onClicked: playlistRoot.insertAi("news", playlistRoot.insertPos) }
                BarButton { label: "Previsão"; tip: "Previsão do tempo falada"; onClicked: playlistRoot.insertAi("weather", playlistRoot.insertPos) }
                BarButton { label: "Fato histórico"; tip: "Fato do dia narrado"; onClicked: playlistRoot.insertAi("history", playlistRoot.insertPos) }
                BarButton { label: "Ouvinte"; tip: "Mensagem de ouvinte lida pela voz"; onClicked: playlistRoot.insertAi("whatsapp", playlistRoot.insertPos) }
                BarButton { label: "Falar texto…"; tip: "Digite um texto e ele vira locução"; onClicked: spokenPopup.openAt(playlistRoot.insertPos) }
            }
        }

        // ── Títulos das colunas ────────────────────────────────
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 24
            color: Theme.deskPanel
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 18; spacing: 8
                Text { text: "Hora"; Layout.preferredWidth: 70; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                Text { text: "Tipo"; Layout.preferredWidth: 92; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                Text { text: "Título — artista"; Layout.fillWidth: true; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                Text { text: "Situação"; Layout.preferredWidth: 150; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                Text { text: "LUFS"; Layout.preferredWidth: 48; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignRight }
                Text { text: "Dur."; Layout.preferredWidth: 46; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignRight }
            }
        }

        // ── Lista + Área de Soltar (Arrastar & Soltar de Arquivos/Biblioteca/Explorer) ──
        Item {
            id: playlistDropContainer
            Layout.fillWidth: true
            Layout.fillHeight: true

            ListView {
                id: playlistListView
                anchors.fill: parent
                clip: true
                spacing: 0
                model: playlistRoot.model
                move: Transition { NumberAnimation { properties: "y"; duration: 200; easing.type: Easing.OutCubic } }
                displaced: Transition { NumberAnimation { properties: "y"; duration: 200; easing.type: Easing.OutCubic } }

                // Botão direito em qualquer ponto da lista
                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.RightButton
                    onClicked: (mouse) => {
                        var idx = playlistListView.indexAt(mouse.x, mouse.y + playlistListView.contentY)
                        contextMenu.itemIndex = idx !== -1 ? idx : playlistListView.count - 1
                        contextMenu.popup()
                    }
                }

                ScrollBar.vertical: ScrollBar { id: scrollBar; policy: ScrollBar.AsNeeded; width: 10 }

                delegate: Rectangle {
                    id: delegateRoot
                    width: playlistListView.width - 10
                    height: 32
                    z: rowMouse.pressed ? 100 : 1
                    readonly property bool isDragged: rowMouse.pressed && rowMouse.drag.active
                    readonly property bool hasFixed: (typeof fixedTime !== "undefined") && !!fixedTime
                    readonly property string st: playlistRoot.rowState(index, hasFixed)
                    readonly property color ink: st === "done" ? Theme.played : (st === "air" ? "#FFFFFF" : Theme.deskText)

                    color: {
                        if (isDragged) return Theme.deskButtonOn
                        if (st === "air") return Theme.onAirRow
                        if (st === "next") return Theme.nextRow
                        if (st === "fixed") return "#2A2111"
                        if (rowMouse.containsMouse) return Theme.deskHover
                        return index % 2 ? Theme.deskPanel : Theme.deskPanelDark
                    }
                    opacity: isDragged ? 0.85 : 1

                    Rectangle {   // faixa de estado à esquerda
                        width: 4; height: parent.height
                        visible: delegateRoot.st === "air" || delegateRoot.st === "next"
                        color: delegateRoot.st === "air" ? Theme.onAir : "#2F7BE0"
                    }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.deskHover }

                    MouseArea {
                        id: rowMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton
                        enabled: !playlistRoot.locked
                        drag.target: delegateRoot
                        drag.axis: Drag.YAxis
                        drag.minimumY: -delegateRoot.height * index
                        drag.maximumY: playlistListView.contentHeight - delegateRoot.height * (index + 1)
                        onReleased: {
                            if (drag.active) {
                                var newIndex = Math.floor((delegateRoot.y + delegateRoot.height / 2) / delegateRoot.height)
                                newIndex = Math.max(0, Math.min(newIndex, playlistListView.count - 1))
                                if (newIndex !== index && Backend) Backend.moveInPlaylist(index, newIndex)
                                delegateRoot.y = 0
                            }
                        }
                        onDoubleClicked: playlistRoot.requestPlay(index)
                    }

                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 8; spacing: 8

                        Text {
                            Layout.preferredWidth: 70
                            text: startTime || "--:--:--"
                            color: delegateRoot.ink; font.family: Theme.lcdFont; font.pixelSize: 14
                        }
                        Item {
                            Layout.preferredWidth: 92; implicitHeight: 20
                            Rectangle {
                                id: typeChip
                                height: 20; width: typeText.implicitWidth + 12; radius: 3
                                anchors.verticalCenter: parent.verticalCenter
                                color: Qt.darker(Theme.typeColor(isAiTask ? "ai_task" : category), 2.2)
                                border.color: Theme.typeColor(isAiTask ? "ai_task" : category)
                                Text {
                                    id: typeText; anchors.centerIn: parent
                                    text: playlistRoot.typeLabel(category, isAiTask)
                                    color: Qt.lighter(Theme.typeColor(isAiTask ? "ai_task" : category), 1.35)
                                    font.pixelSize: 12; font.bold: true
                                }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    enabled: !playlistRoot.locked && !isAiTask
                                    onClicked: categorySelectionPopup.showEdit(index, category || "musica", title)
                                }
                            }
                        }
                        Rectangle {
                            readonly property string thumbUrl: (typeof coverPath !== "undefined" && coverPath) ? playlistRoot.coverToUrl(coverPath) : ""
                            visible: thumbUrl !== ""
                            Layout.preferredWidth: 22
                            Layout.preferredHeight: 22
                            radius: 3
                            color: Theme.deskBg
                            border.color: Theme.deskButtonOn
                            clip: true
                            Image {
                                anchors.fill: parent
                                source: parent.thumbUrl
                                fillMode: Image.PreserveAspectCrop
                                smooth: true
                                asynchronous: true
                            }
                        }
                        Text {
                            Layout.fillWidth: true
                            textFormat: Text.StyledText
                            text: "<b>" + playlistRoot.htmlEscape(title || "Sem título") + "</b>"
                                  + (artist ? "  <font color='" + (delegateRoot.st === "done" ? Theme.played : Theme.deskTextDim) + "'>— " + playlistRoot.htmlEscape(artist) + "</font>" : "")
                            color: delegateRoot.ink; font.pixelSize: 13; elide: Text.ElideRight
                        }
                        Item {
                            Layout.preferredWidth: 150; implicitHeight: 20
                            Rectangle {
                                id: stateChip
                                readonly property string label: {
                                    if (delegateRoot.st === "air") return "NO AR"
                                    if (delegateRoot.hasFixed) return "⏰ " + fixedTime.substring(0, 5) + (timingMode === "hard" ? " CORTA" : " ESPERA")
                                    if (delegateRoot.st === "next") return "PRÓXIMO"
                                    if (delegateRoot.st === "done") return "tocada"
                                    if (isAiTask && previewText) return "ver roteiro"
                                    return ""
                                }
                                visible: label !== ""
                                anchors.verticalCenter: parent.verticalCenter
                                height: 20; width: stateText.implicitWidth + 12; radius: 3
                                color: {
                                    if (delegateRoot.st === "air") return Theme.onAir
                                    if (delegateRoot.hasFixed) return timingMode === "hard" ? "#7A1F24" : "#6A5020"
                                    if (delegateRoot.st === "next") return Theme.nextUp
                                    if (isAiTask && previewText && delegateRoot.st !== "done") return "#1E4A3A"
                                    return "transparent"
                                }
                                Text {
                                    id: stateText; anchors.centerIn: parent; text: stateChip.label
                                    color: delegateRoot.st === "done" ? Theme.played : "#FFFFFF"
                                    font.pixelSize: 12; font.bold: delegateRoot.st !== "done"
                                }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    enabled: !playlistRoot.locked && (delegateRoot.hasFixed || (isAiTask && !!previewText))
                                    onClicked: {
                                        if (delegateRoot.hasFixed) fixedTimePopup.openFor(index)
                                        else { previewDialog.title = title; previewDialog.previewText = previewText || ""; previewDialog.open() }
                                    }
                                }
                            }
                        }
                        Text {
                            Layout.preferredWidth: 48; horizontalAlignment: Text.AlignRight
                            text: typeof loudness === "number" && loudness !== 0 ? loudness.toFixed(1) : "—"
                            color: delegateRoot.st === "done" ? Theme.played : Theme.deskTextDim
                            font.family: Theme.lcdFont; font.pixelSize: 13
                        }
                        Text {
                            Layout.preferredWidth: 46; horizontalAlignment: Text.AlignRight
                            text: duration || "—"
                            color: delegateRoot.ink; font.family: Theme.lcdFont; font.pixelSize: 14
                        }
                    }
                }
            }

            // Área de Drop (recebe pasta→aleatória ou música→música de Arquivos, Biblioteca e Explorer)
            DropArea {
                id: playlistDropArea
                objectName: "playlistDropArea"
                anchors.fill: parent
                enabled: !playlistRoot.locked
                property int dropIndex: -1

                function computeDropIndex(yPos) {
                    var idx = playlistListView.indexAt(10, yPos + playlistListView.contentY)
                    return idx >= 0 ? idx : playlistListView.count
                }

                onEntered: (drag) => {
                    if (drag.formats.indexOf("text/x-playout-item") !== -1 || drag.hasUrls) {
                        drag.accept(Qt.CopyAction)
                        dropIndex = computeDropIndex(drag.y)
                    } else {
                        drag.accepted = false
                    }
                }
                onPositionChanged: (drag) => {
                    if (containsDrag) dropIndex = computeDropIndex(drag.y)
                }
                onExited: dropIndex = -1
                onDropped: (drop) => {
                    var target = computeDropIndex(drop.y)
                    dropIndex = -1
                    if (!Backend) return
                    var payloadStr = drop.getDataAsString("text/x-playout-item")
                    if (payloadStr) {
                        try {
                            var obj = JSON.parse(payloadStr)
                            if (obj && obj.path) {
                                Backend.dropItemToPlaylist(obj.path, !!obj.isFolder, target)
                                drop.accept(Qt.CopyAction)
                                return
                            }
                        } catch (e) {}
                    }
                    if (drop.hasUrls && drop.urls.length > 0) {
                        var pos = target
                        for (var i = 0; i < drop.urls.length; i++) {
                            if (Backend.dropItemToPlaylist(String(drop.urls[i]), false, pos)) {
                                pos += 1
                            }
                        }
                        drop.accept(Qt.CopyAction)
                    }
                }

                readonly property bool anyDragActive: playlistDropArea.containsDrag || !!(playlistRoot.dragSession && playlistRoot.dragSession.active && playlistRoot.dragSession.overPlaylist)
                readonly property int activeDropIndex: playlistDropArea.containsDrag
                    ? playlistDropArea.dropIndex
                    : ((playlistRoot.dragSession && playlistRoot.dragSession.overPlaylist) ? playlistRoot.dragSession.targetIndex : -1)

                // Destaque visual enquanto arrasta sobre a playlist
                Rectangle {
                    anchors.fill: parent
                    visible: playlistDropArea.anyDragActive
                    color: Qt.rgba(0.18, 0.48, 0.88, 0.14)
                    border.color: "#3B82F6"
                    border.width: 2

                    Text {
                        visible: playlistListView.count === 0
                        anchors.centerIn: parent
                        text: (playlistRoot.dragSession && playlistRoot.dragSession.isFolder)
                            ? "Solte aqui para adicionar como pasta aleatória"
                            : "Solte aqui para adicionar à playlist"
                        color: "#93C5FD"
                        font.pixelSize: 13
                        font.bold: true
                    }
                }
                Rectangle {
                    visible: playlistDropArea.anyDragActive && playlistDropArea.activeDropIndex >= 0
                    width: parent.width - 12
                    x: 6
                    height: 3
                    radius: 1
                    color: "#60A5FA"
                    y: Math.max(0, Math.min(parent.height - 3, playlistDropArea.activeDropIndex * 32 - playlistListView.contentY))
                }
            }
        }

        // ── Rodapé com dica do botão direito ───────────────────
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 24
            color: Theme.deskRaised
            Text {
                anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 10
                text: "Duplo clique toca · arraste para mudar a ordem · botão direito: tocar depois, horário fixo, cues, nota, remover"
                color: Theme.deskTextDim; font.pixelSize: 12; elide: Text.ElideRight; width: parent.width - 20
            }
        }
    }

    function htmlEscape(s) {
        return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    }

    // ═══════════════════════════════════════════════════════════
    // FALAR TEXTO (vira locução e entra na playlist)
    // ═══════════════════════════════════════════════════════════
    Popup {
        id: spokenPopup
        objectName: "spokenPopup"
        property int position: 0
        property string message: ""
        property bool busy: false
        function openAt(pos) { position = pos; message = ""; busy = false; spokenInput.text = ""; open(); spokenInput.forceActiveFocus() }
        modal: true
        anchors.centerIn: Overlay.overlay
        width: 520; padding: 16
        background: Rectangle { color: Theme.deskPanel; border.color: Theme.deskBorderStrong; radius: 6 }
        Connections {
            target: Backend
            ignoreUnknownSignals: true
            function onSpokenTextFinished(ok, msg) {
                spokenPopup.busy = false
                spokenPopup.message = msg
                if (ok) spokenPopup.close()
            }
        }
        ColumnLayout {
            anchors.fill: parent; spacing: 10
            Text { text: "Falar texto"; color: Theme.deskText; font.pixelSize: 16; font.bold: true }
            Text { text: "O texto vira locução com voz gerada e entra logo depois do item no ar."; color: Theme.deskTextDim; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
            ScrollView {
                Layout.fillWidth: true; Layout.preferredHeight: 120
                TextArea {
                    id: spokenInput
                    wrapMode: TextArea.Wrap; color: Theme.deskText; font.pixelSize: 14
                    placeholderText: "Ex.: Recado da Associação de Moradores: reunião hoje às 19 h no salão."
                    background: Rectangle { color: Theme.deskBg; border.color: Theme.deskBorderStrong; radius: 3 }
                }
            }
            Text { visible: spokenPopup.message !== ""; text: spokenPopup.message; color: Theme.warn; font.pixelSize: 12; wrapMode: Text.Wrap; Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                BarButton { label: "Cancelar"; onClicked: spokenPopup.close() }
                BarButton {
                    label: spokenPopup.busy ? "Gerando voz…" : "Inserir"
                    onClicked: {
                        if (spokenPopup.busy || !Backend) return
                        spokenPopup.busy = Backend.insertSpokenText(spokenInput.text, spokenPopup.position)
                        if (spokenPopup.busy) spokenPopup.message = "Gerando a voz, aguarde…"
                    }
                }
            }
        }
    }

    // ═══════════════════════════════════════════════════════════
    // MENU DE BOTÃO DIREITO
    // ═══════════════════════════════════════════════════════════
    Menu {
        id: contextMenu
        objectName: "playlistContextMenu"
        property int itemIndex: -1
        readonly property var row: (itemIndex >= 0 && playlistRoot.model) ? playlistRoot.model.get(itemIndex) : ({})
        readonly property bool isFile: !!row && row.type === "file"
        enabled: !playlistRoot.locked

        background: Rectangle { implicitWidth: 300; color: Theme.deskPanel; border.color: Theme.deskBorderStrong; radius: 4 }
        delegate: MenuItem {
            id: menuItem
            implicitHeight: 32
            contentItem: Text {
                text: menuItem.text
                color: menuItem.enabled ? (menuItem.highlighted ? "#FFFFFF" : Theme.deskText) : Theme.played
                font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 10
            }
            background: Rectangle { color: menuItem.highlighted ? "#2F5C9A" : "transparent" }
        }

        Action { text: "Tocar agora"; onTriggered: playlistRoot.requestPlay(contextMenu.itemIndex) }
        Action { text: "Tocar depois do que está no ar"; enabled: contextMenu.itemIndex !== playlistRoot.currentIndex; onTriggered: playlistRoot.playAfterCurrent(contextMenu.itemIndex) }
        MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.deskBorder } }
        Action { text: "Horário fixo…"; onTriggered: fixedTimePopup.openFor(contextMenu.itemIndex) }
        Action {
            text: "Editar cues…"; enabled: contextMenu.isFile
            onTriggered: { var r = contextMenu.row; playlistRoot.cueEditorRequested(r.path, r.title || "", playlistRoot.durationToMs(playlistRoot.model.get(contextMenu.itemIndex).duration)) }
        }
        Action { text: "Dar nota…"; enabled: contextMenu.isFile; onTriggered: ratingPopup.show(contextMenu.row.path, contextMenu.row.rating || 0) }
        Action { text: "Mudar tipo…"; enabled: contextMenu.row.type !== "ai_task"; onTriggered: categorySelectionPopup.showEdit(contextMenu.itemIndex, contextMenu.row.category || "musica", contextMenu.row.title || "") }
        MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.deskBorder } }
        // O proxy aceita (tipo, origem, posição): insere logo depois do item clicado.
        Action { text: "Inserir previsão do tempo depois deste"; onTriggered: playlistRoot.insertAi("weather", contextMenu.itemIndex + 1) }
        Action { text: "Inserir notícias depois deste"; onTriggered: playlistRoot.insertAi("news", contextMenu.itemIndex + 1) }
        Action { text: "Inserir fato histórico depois deste"; onTriggered: playlistRoot.insertAi("history", contextMenu.itemIndex + 1) }
        Action { text: "Inserir mensagem de ouvinte depois deste"; onTriggered: playlistRoot.insertAi("whatsapp", contextMenu.itemIndex + 1) }
        Action { text: "Inserir comercial depois deste…"; onTriggered: playlistRoot.insertFile("comercial", contextMenu.itemIndex + 1) }
        MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.deskBorder } }
        Action { text: "Subir"; enabled: contextMenu.itemIndex > 0; onTriggered: if (Backend) Backend.moveInPlaylist(contextMenu.itemIndex, contextMenu.itemIndex - 1) }
        Action { text: "Descer"; enabled: contextMenu.itemIndex < playlistListView.count - 1; onTriggered: if (Backend) Backend.moveInPlaylist(contextMenu.itemIndex, contextMenu.itemIndex + 1) }
        Action { text: "Remover da lista"; onTriggered: playlistRoot.requestRemove(contextMenu.itemIndex) }
    }


    // ═══════════════════════════════════════════════════════════
    // HORÁRIO FIXO DO ITEM (P3-2) ⏰
    // CORTA (hard): entra na hora exata, cortando o que estiver no ar.
    // ESPERA (soft): entra assim que o item no ar terminar.
    // ═══════════════════════════════════════════════════════════
    Popup {
        id: fixedTimePopup
        property int itemIndex: -1
        property string itemTitle: ""
        property string mode: "hard"
        property bool hasFixedTime: false
        width: 360
        height: 250
        modal: true
        focus: true
        anchors.centerIn: Overlay.overlay

        function openFor(idx) {
            if (idx < 0) return
            var row = (playlistRoot.model && playlistRoot.model.get) ? playlistRoot.model.get(idx) : ({})
            itemIndex = idx
            itemTitle = row.title || ""
            hasFixedTime = !!row.fixedTime
            mode = row.timingMode || "hard"
            fixedTimeInput.text = row.fixedTime || ""
            fixedTimeError.text = ""
            open()
            fixedTimeInput.forceActiveFocus()
        }

        function save() {
            if (!Backend) return
            if (Backend.setItemFixedTime(itemIndex, fixedTimeInput.text, mode)) {
                close()
            } else {
                fixedTimeError.text = "Horário inválido. Use HH:MM ou HH:MM:SS."
            }
        }

        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 6 }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 10

            Text {
                text: "⏰ HORÁRIO FIXO"
                color: Theme.deskText; font.bold: true; font.pixelSize: 11
            }
            Text {
                text: fixedTimePopup.itemTitle
                color: Theme.deskTextDim; font.pixelSize: 12
                elide: Text.ElideRight; Layout.fillWidth: true
            }

            RowLayout {
                spacing: 10
                Text { text: "Entrar no ar às:"; color: Theme.deskText; font.pixelSize: 12 }
                TextField {
                    id: fixedTimeInput
                    Layout.preferredWidth: 90
                    Layout.preferredHeight: 30
                    placeholderText: "12:00:00"
                    color: Theme.deskText
                    font.pixelSize: 12; font.family: "Consolas"
                    horizontalAlignment: TextInput.AlignHCenter
                    verticalAlignment: TextInput.AlignVCenter
                    background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 3 }
                    onAccepted: fixedTimePopup.save()
                }
            }

            RowLayout {
                spacing: 8
                Repeater {
                    model: [
                        { key: "hard", label: "CORTA (hard)", hint: "na hora exata" },
                        { key: "soft", label: "ESPERA (soft)", hint: "após o item no ar" }
                    ]
                    delegate: Rectangle {
                        implicitWidth: 150; implicitHeight: 36
                        radius: 3
                        color: fixedTimePopup.mode === modelData.key ? (modelData.key === "hard" ? "#B71C1C" : "#F57F17") : Theme.deskPanelDark
                        border.color: Theme.deskBorder
                        Column {
                            anchors.centerIn: parent
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.label; color: "white"; font.pixelSize: 12; font.bold: true }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.hint; color: "white"; opacity: 0.8; font.pixelSize: 11 }
                        }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: fixedTimePopup.mode = modelData.key }
                    }
                }
            }

            Text { id: fixedTimeError; color: Theme.nextUp; font.pixelSize: 12; text: "" }

            Item { Layout.fillHeight: true }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                Rectangle {
                    visible: fixedTimePopup.hasFixedTime
                    implicitWidth: 110; implicitHeight: 32
                    radius: 3; color: "transparent"; border.color: Theme.deskBorder
                    Text { anchors.centerIn: parent; text: "Remover horário"; color: Theme.deskTextDim; font.pixelSize: 12 }
                    MouseArea {
                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                        onClicked: { if (Backend) Backend.clearItemFixedTime(fixedTimePopup.itemIndex); fixedTimePopup.close() }
                    }
                }

                Item { Layout.fillWidth: true }

                Rectangle {
                    implicitWidth: 80; implicitHeight: 32
                    radius: 3; color: "transparent"; border.color: Theme.deskBorder
                    Text { anchors.centerIn: parent; text: "Cancelar"; color: Theme.deskTextDim; font.pixelSize: 12 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: fixedTimePopup.close() }
                }

                Rectangle {
                    implicitWidth: 80; implicitHeight: 32
                    radius: 3; color: Theme.nextUp
                    Text { anchors.centerIn: parent; text: "Salvar"; color: "#ffffff"; font.bold: true; font.pixelSize: 11 }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: fixedTimePopup.save() }
                }
            }
        }
    }

    // ═══════════════════════════════════════════════════════════
    // POPUP DE PREVISUALIZAÇÃO DE TEXTO 📜
    // ═══════════════════════════════════════════════════════════
    Dialog {
        id: previewDialog
        property string previewText: ""
        title: "Previsão do Tempo"
        x: (parent.width - width) / 2
        y: (parent.height - height) / 2
        width: 500
        height: 450
        modal: true
        
        background: Rectangle {
            color: Theme.deskPanelDark
            radius: 3
            border.color: Theme.deskBorder
        }
        
        header: Rectangle {
            height: 40
            color: Theme.deskHover
            Text {
                anchors.centerIn: parent
                text: previewDialog.title
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 14
            }
        }
        
        contentItem: Flickable {
            id: previewFlick
            clip: true
            contentHeight: previewContentText.height + 40 // Padding superior e inferior
            boundsBehavior: Flickable.StopAtBounds
            
            TextEdit {
                id: previewContentText
                width: previewFlick.width - 30
                x: 15
                y: 15
                text: previewDialog.previewText
                font.family: "Consolas"
                font.pixelSize: 12
                color: Theme.deskText
                wrapMode: Text.WordWrap
                readOnly: true
                selectByMouse: true
            }
            
            ScrollBar.vertical: ScrollBar { 
                policy: ScrollBar.AlwaysOn
                active: true
            }
        }
        
        footer: DialogButtonBox {
            background: Rectangle { color: Theme.deskHover }
            Button {
                text: "FECHAR"
                DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole
                contentItem: Text { text: parent.text; color: Theme.deskText; font.bold: true; horizontalAlignment: Text.AlignHCenter }
                background: Rectangle { color: Theme.deskBase; radius: 4; border.color: Theme.deskText }
            }
        }
    }

    RatingPopup {
        id: ratingPopup
    }

    // Popup para Configuração de Carimbo
    Popup {
        id: carimboPopup
        width: 380
        height: 240
        modal: true
        focus: true
        anchors.centerIn: Overlay.overlay
        
        enter: Transition { 
            ParallelAnimation { 
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200 } 
                NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 200 } 
            } 
        }
        exit: Transition { 
            ParallelAnimation { 
                NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } 
                NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: 150 } 
            } 
        }
        
        background: Rectangle {
            color: Theme.deskBase
            border.color: Theme.deskBorder
            radius: 6
        }
        
        ColumnLayout {
            anchors.fill: parent
            spacing: 0
            
            // Cabeçalho
            Rectangle {
                Layout.fillWidth: true
                height: 45
                color: Theme.deskPanelDark
                radius: 4
                
                Text { 
                    anchors.centerIn: parent
                    text: "⚙️ CONFIGURAR CARIMBO SOBREPOSTO"
                    color: Theme.deskText
                    font.bold: true 
                    font.pixelSize: 11
                }
                Text { 
                    anchors.right: parent.right
                    anchors.rightMargin: 15
                    anchors.verticalCenter: parent.verticalCenter
                    text: "✕"
                    color: Theme.deskTextDim
                    font.pixelSize: 14
                    font.bold: true
                    MouseArea { 
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: carimboPopup.close() 
                    } 
                }
            }
            
            // Conteúdo
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 15
                spacing: 12
                
                ColumnLayout {
                    spacing: 6
                    Layout.fillWidth: true
                    Text { 
                        text: "Origem (Arquivo de áudio ou Pasta com múltiplos arquivos):"
                        color: Theme.deskTextDim
                        font.pixelSize: 12 
                    }
                    
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        
                        Rectangle {
                            Layout.fillWidth: true
                            height: 32
                            color: Theme.deskBase
                            border.color: Theme.deskBorder
                            radius: 3
                            clip: true
                            
                            Text {
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                verticalAlignment: Text.AlignVCenter
                                text: (Backend && Backend.carimbosPath) ? Backend.carimbosPath : "Nenhum arquivo/pasta selecionado"
                                color: (Backend && Backend.carimbosPath) ? Theme.deskText : Theme.deskTextDim
                                font.pixelSize: 12
                                elide: Text.ElideLeft
                            }
                        }
                        
                        // Botão customizado: Arquivo
                        Rectangle {
                            implicitWidth: 50
                            implicitHeight: 32
                            radius: 3
                            color: Theme.deskPanelDark
                            border.color: Theme.deskBorder
                            
                            Text {
                                anchors.centerIn: parent
                                text: "📄 Arq"
                                color: Theme.deskText
                                font.pixelSize: 12
                                font.bold: true
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: if (Backend) Backend.openCarimboFileDialog()
                            }
                        }
                        
                        // Botão customizado: Pasta
                        Rectangle {
                            implicitWidth: 50
                            implicitHeight: 32
                            radius: 3
                            color: Theme.deskPanelDark
                            border.color: Theme.deskBorder
                            
                            Text {
                                anchors.centerIn: parent
                                text: "📁 Dir"
                                color: Theme.deskText
                                font.pixelSize: 12
                                font.bold: true
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: if (Backend) Backend.openCarimboFolderDialog()
                            }
                        }
                    }
                }
                
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    
                    Text {
                        text: "Iniciar após (segundos do início da música):"
                        color: Theme.deskText
                        font.pixelSize: 12
                    }
                    
                    TextField {
                        id: carimboDelayInput
                        Layout.preferredWidth: 60
                        Layout.preferredHeight: 30
                        text: (Backend && Backend.carimbosOffset !== undefined ? Backend.carimbosOffset : 5).toString()
                        color: Theme.deskText
                        font.pixelSize: 11
                        horizontalAlignment: TextInput.AlignHCenter
                        verticalAlignment: TextInput.AlignVCenter
                        
                        background: Rectangle {
                            color: Theme.deskBase
                            border.color: Theme.deskBorder
                            radius: 3
                        }
                        
                        validator: IntValidator { bottom: 1; top: 60 }
                        onEditingFinished: {
                            let val = parseInt(text)
                            if (!isNaN(val) && val >= 1) {
                                if (Backend && Backend.carimbosOffset !== val) {
                                    Backend.updateSettings({"carimbosOffset": val})
                                }
                            }
                        }
                    }
                    
                    Item { Layout.fillWidth: true }
                }
            }
            
            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder 
            }
            
            // Rodapé de Ações
            RowLayout {
                Layout.fillWidth: true
                height: 50
                Layout.leftMargin: 15
                Layout.rightMargin: 15
                spacing: 10
                
                // Botão customizado: Limpar
                Rectangle {
                    implicitWidth: 100
                    implicitHeight: 32
                    radius: 3
                    color: "transparent"
                    border.color: Theme.deskBorder
                    visible: !!(Backend && Backend.carimbosPath)
                    
                    Text {
                        anchors.centerIn: parent
                        text: "Limpar Seleção"
                        color: Theme.deskTextDim
                        font.pixelSize: 12
                    }
                    
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: if (Backend) Backend.updateSettings({"carimbosPath": ""})
                    }
                }
                
                Item { Layout.fillWidth: true }
                
                // Botão customizado: Fechar
                Rectangle {
                    implicitWidth: 90
                    implicitHeight: 32
                    radius: 3
                    color: Theme.nextUp
                    
                    Text {
                        anchors.centerIn: parent
                        text: "Concluir"
                        color: "#ffffff"
                        font.bold: true
                        font.pixelSize: 11
                    }
                    
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: carimboPopup.close()
                    }
                }
            }
        }
    }

    // Popup para Configuração de Vinheta
    Popup {
        id: vinhetaPopup
        width: 380
        height: 200
        modal: true
        focus: true
        anchors.centerIn: Overlay.overlay
        
        enter: Transition { 
            ParallelAnimation { 
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200 } 
                NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: 200 } 
            } 
        }
        exit: Transition { 
            ParallelAnimation { 
                NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 150 } 
                NumberAnimation { property: "scale"; from: 1; to: 0.95; duration: 150 } 
            } 
        }
        
        background: Rectangle {
            color: Theme.deskBase
            border.color: Theme.deskBorder
            radius: 6
        }
        
        ColumnLayout {
            anchors.fill: parent
            spacing: 0
            
            // Cabeçalho
            Rectangle {
                Layout.fillWidth: true
                height: 45
                color: Theme.deskPanelDark
                radius: 4
                
                Text { 
                    anchors.centerIn: parent
                    text: "⚙️ CONFIGURAR VINHETA ENTRE MÚSICAS"
                    color: Theme.deskText
                    font.bold: true 
                    font.pixelSize: 11
                }
                Text { 
                    anchors.right: parent.right
                    anchors.rightMargin: 15
                    anchors.verticalCenter: parent.verticalCenter
                    text: "✕"
                    color: Theme.deskTextDim
                    font.pixelSize: 14
                    font.bold: true
                    MouseArea { 
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: vinhetaPopup.close() 
                    } 
                }
            }
            
            // Conteúdo
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 15
                spacing: 12
                
                ColumnLayout {
                    spacing: 6
                    Layout.fillWidth: true
                    Text { 
                        text: "Origem (Arquivo de áudio ou Pasta com múltiplos arquivos):"
                        color: Theme.deskTextDim
                        font.pixelSize: 12 
                    }
                    
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        
                        Rectangle {
                            Layout.fillWidth: true
                            height: 32
                            color: Theme.deskBase
                            border.color: Theme.deskBorder
                            radius: 3
                            clip: true
                            
                            Text {
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                verticalAlignment: Text.AlignVCenter
                                text: (Backend && Backend.vinhetasPath) ? Backend.vinhetasPath : "Nenhum arquivo/pasta selecionado"
                                color: (Backend && Backend.vinhetasPath) ? Theme.deskText : Theme.deskTextDim
                                font.pixelSize: 12
                                elide: Text.ElideLeft
                            }
                        }
                        
                        // Botão customizado: Arquivo
                        Rectangle {
                            implicitWidth: 50
                            implicitHeight: 32
                            radius: 3
                            color: Theme.deskPanelDark
                            border.color: Theme.deskBorder
                            
                            Text {
                                anchors.centerIn: parent
                                text: "📄 Arq"
                                color: Theme.deskText
                                font.pixelSize: 12
                                font.bold: true
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: if (Backend) Backend.openVinhetaFileDialog()
                            }
                        }
                        
                        // Botão customizado: Pasta
                        Rectangle {
                            implicitWidth: 50
                            implicitHeight: 32
                            radius: 3
                            color: Theme.deskPanelDark
                            border.color: Theme.deskBorder
                            
                            Text {
                                anchors.centerIn: parent
                                text: "📁 Dir"
                                color: Theme.deskText
                                font.pixelSize: 12
                                font.bold: true
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: if (Backend) Backend.openVinhetaFolderDialog()
                            }
                        }
                    }
                }
            }
            
            Rectangle { 
                Layout.fillWidth: true
                height: 1
                color: Theme.deskBorder 
            }
            
            // Rodapé de Ações
            RowLayout {
                Layout.fillWidth: true
                height: 50
                Layout.leftMargin: 15
                Layout.rightMargin: 15
                spacing: 10
                
                // Botão customizado: Limpar
                Rectangle {
                    implicitWidth: 100
                    implicitHeight: 32
                    radius: 3
                    color: "transparent"
                    border.color: Theme.deskBorder
                    visible: !!(Backend && Backend.vinhetasPath)
                    
                    Text {
                        anchors.centerIn: parent
                        text: "Limpar Seleção"
                        color: Theme.deskTextDim
                        font.pixelSize: 12
                    }
                    
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: if (Backend) Backend.updateSettings({"vinhetasPath": ""})
                    }
                }
                
                Item { Layout.fillWidth: true }
                
                // Botão customizado: Fechar
                Rectangle {
                    implicitWidth: 90
                    implicitHeight: 32
                    radius: 3
                    color: Theme.nextUp
                    
                    Text {
                        anchors.centerIn: parent
                        text: "Concluir"
                        color: "#ffffff"
                        font.bold: true
                        font.pixelSize: 11
                    }
                    
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: vinhetaPopup.close()
                    }
                }
            }
        }
    }
}
