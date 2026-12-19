import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "components"
import "."

Item {
    id: contentRoot
    anchors.fill: parent

    // ═══════════════════════════════════════════════════════════
    // ESTADO CENTRALIZADO (Layout Pro 2 completo)
    // ═══════════════════════════════════════════════════════════
    property var newsCategories: []
    property var newsList: []
    property real sidePanelWidth: Math.max(360, width * 0.42)
    property bool isNarrowMode: width < 900

    // Controlador central de Arrastar & Soltar (Arquivos / Biblioteca → Playlist)
    QtObject {
        id: dragSession
        objectName: "dragSession"
        property Item rootItem: contentRoot
        property bool active: false
        property string path: ""
        property bool isFolder: false
        property string label: ""
        property real sceneX: 0
        property real sceneY: 0
        property bool overPlaylist: false
        property int targetIndex: -1

        function beginDrag(itemPath, itemIsFolder, itemLabel, gx, gy) {
            if (!itemPath || (Backend && Backend.controlsLocked)) return
            path = String(itemPath)
            isFolder = !!itemIsFolder
            label = String(itemLabel || "")
            active = true
            updateDrag(gx, gy)
        }

        function updateDrag(gx, gy) {
            if (!active) return
            sceneX = gx
            sceneY = gy
            var localPt = playlistView.mapFromItem(contentRoot, gx, gy)
            var idx = playlistView.hitTestDrop(localPt.x, localPt.y)
            if (idx >= 0) {
                overPlaylist = true
                targetIndex = idx
            } else {
                overPlaylist = false
                targetIndex = -1
            }
        }

        function finishDrag(gx, gy) {
            if (!active) return
            updateDrag(gx, gy)
            var dropPath = path
            var dropFolder = isFolder
            var dropIdx = targetIndex
            var doDrop = overPlaylist && dropPath !== ""
            active = false
            overPlaylist = false
            targetIndex = -1
            path = ""
            label = ""
            if (doDrop && Backend) {
                Backend.dropItemToPlaylist(dropPath, dropFolder, dropIdx)
            }
        }

        function cancelDrag() {
            active = false
            overPlaylist = false
            targetIndex = -1
            path = ""
            label = ""
        }
    }

    ListModel { id: historyModel }
    ListModel { id: eventsModel }
    ListModel { id: cartridgeModel }

    // ═══════════════════════════════════════════════════════════
    // CONEXÃO ÚNICA COM O BACKEND
    // ═══════════════════════════════════════════════════════════
    Connections {
        target: Backend
        ignoreUnknownSignals: true

        function onPlaylistChanged() { console.log("Playlist Sync") }
        function onHistoryChanged() {
            historyModel.clear()
            var hist = Backend.getHistory(); for(var i=0; i<hist.length; i++) historyModel.append(hist[i])
        }
        function onCartridgeChanged() {
            cartridgeModel.clear()
            var cart = Backend.getCartridges(); for(var i=0; i<cart.length; i++) cartridgeModel.append(cart[i])
        }
        function onEventsChanged() {
            eventsModel.clear()
            var evts = Backend.getEvents(); for(var i=0; i<evts.length; i++) eventsModel.append(evts[i])
        }
        function onNewsUpdated() { contentRoot.syncNews() }
        function onSettingsChanged() { contentRoot.syncNews() }
        function onCategoryRequested(path, type, mode) {
            categorySelectionPopup.show(path, type, mode)
        }
    }

    function syncNews(category) {
        if(!Backend) return
        var cat = category || "geral"
        if (!category) {
            newsCategories = Backend.getNewsCategories() || []
        }
        newsList = Backend.getFilteredNews(cat, "", [], "nacional") || []
    }

    Rectangle { anchors.fill: parent; color: Theme.deskBase }

    ColumnLayout {
        anchors.fill: parent; anchors.margins: isNarrowMode ? 0 : 4; spacing: isNarrowMode ? 0 : 4

        // 1. Menu Bar Pro 2
        PlayoutMenuBar {
            Layout.fillWidth: true
            onOpenProfileRequested: profileDialog.open()
            onOpenGeneralSettings: generalSettingsDialog.open()
            onOpenOutputsSettings: outputsSettingsDialog.open()
            onOpenAudioSettings: audioSettingsDialog.open()
            onOpenExplorerSettings: explorerSettingsDialog.open()
            onOpenImagingRules: imagingRulesDialog.openFor("vinhetas")
            onOpenVoiceComposition: voiceCompositionDialog.openFor("weather")
            onOpenAudioRouting: audioRoutingDialog.open()
            onOpenAISettings: aiSettingsDialog.open()
            onOpenNewsSettings: newsSettingsDialog.open()
            onOpenEventsSettings: eventsSettingsDialog.open()
            onOpenPlaylistSettings: playlistSettingsDialog.open()
            onOpenFolder: if (Backend) Backend.openMasterFolderDialog()
            onSavePlaylist: if (Backend) Backend.openSavePlaylistDialog()
            onLoadPlaylist: if (Backend) Backend.openLoadPlaylistDialog()
            onExitRequested: Qt.quit()
        }

        // 2. Barra de Operação (UI-1 — 2 linhas Pro 2: controles + relógio grande)
        OperatorToolbar { Layout.fillWidth: true; Layout.preferredHeight: 78; Layout.minimumHeight: 78 }

        // 3. Área de Decks + VU (UI-2 + UI-6 ondas)
        DeckArea {
            Layout.fillWidth: true; Layout.preferredHeight: 218; Layout.minimumHeight: 218
            onCueEditorRequested: (path, title, durationMs) => cueEditorDialog.openForTrack(path, title, durationMs)
        }

        // 4. Centro Pro 2 (UI-4): Painel Biblioteca/Arquivos/Agenda/Notícias/Histórico/Ranking à ESQUERDA + Playlist à DIREITA
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 4

            SidePanel {
                id: sidePanel
                Layout.preferredWidth: isNarrowMode ? parent.width * 0.45 : contentRoot.sidePanelWidth
                Layout.fillHeight: true
                dragSession: dragSession
                historyModel: historyModel
                eventsModel: eventsModel
                cartridgeModel: cartridgeModel
                newsCategories: contentRoot.newsCategories
                newsList: contentRoot.newsList

                onAddToPlaylistRequested: (path) => { if(Backend) Backend.addToPlaylist(path) }
                onPlaySlotRequested: (idx) => { if(Backend) Backend.playSlot(idx) }
                onLoadSlotRequested: (idx) => { if(Backend) Backend.loadSlot(idx) }
                onClearSlotRequested: (idx) => { if(Backend) Backend.clearSlot(idx) }
                onClearHistoryRequested: { if(Backend) Backend.clearHistory() }
                onNewsCategorySelected: (id) => contentRoot.syncNews(id)
                // Abrir a aba só relê o cache (antes apagava e baixava tudo a cada clique); o botão ↻ da aba força atualização
                onNewsRefreshRequested: contentRoot.syncNews()
            }

            PlaylistView {
                id: playlistView
                Layout.fillWidth: true
                Layout.fillHeight: true
                dragSession: dragSession
                onImagingRulesRequested: (kind) => imagingRulesDialog.openFor(kind)
                model: Backend ? Backend.playlistModel : null
                currentIndex: Backend ? Backend.currentIndex : -1
                isPlaying: Backend ? Backend.isPlaying : false
                isPaused: Backend ? Backend.isPaused : false
                onRequestPlay: (idx) => { if(Backend) Backend.playIndex(idx) }
                onRequestRemove: (idx) => { if(Backend) Backend.removeFromPlaylist(idx) }
                onRequestPause: (idx) => { if(Backend) Backend.pause() }
                onRequestStop: () => { if(Backend) Backend.stop() }
                onCueEditorRequested: (path, title, durationMs) => cueEditorDialog.openForTrack(path, title, durationMs)
            }
        }

        // 5. Cartucheira Horizontal Fixa Inferior (UI-5: F1–F12 + páginas)
        CartridgeBar {
            Layout.fillWidth: true
            Layout.preferredHeight: 74
            model: cartridgeModel
            onPlayRequested: (idx) => { if(Backend) Backend.playSlot(idx) }
            onLoadRequested: (idx) => { if(Backend) Backend.loadSlot(idx) }
            onClearRequested: (idx) => { if(Backend) Backend.clearSlot(idx) }
        }

        // 6. Rodapé Broadcast (UI-6)
        StatusBar {
            Layout.fillWidth: true
            Layout.preferredHeight: 26
            Layout.minimumHeight: 26
            isPlaying: Backend ? Backend.isPlaying : false
            onConfigureEmergencyRequested: generalSettingsDialog.open()
        }
    }

    // Janelas de Diálogo Individuais de Configuração
    GeneralSettingsDialog { id: generalSettingsDialog }
    OutputsSettingsDialog { id: outputsSettingsDialog }
    AudioSettingsDialog { id: audioSettingsDialog }
    ExplorerSettingsDialog { id: explorerSettingsDialog }
    ImagingRulesDialog { id: imagingRulesDialog }
    VoiceCompositionDialog { id: voiceCompositionDialog }
    AudioRoutingDialog { id: audioRoutingDialog }
    AISettingsDialog { id: aiSettingsDialog }
    NewsSettingsDialog { id: newsSettingsDialog }
    EventsSettingsDialog { id: eventsSettingsDialog; eventsModel: eventsModel }
    PlaylistSettingsDialog { id: playlistSettingsDialog }

    ProfileDialog { id: profileDialog }
    CategorySelectionPopup { id: categorySelectionPopup }
    CueEditorDialog { id: cueEditorDialog }

    // Etiqueta flutuante visível enquanto o operador arrasta pasta ou música para a Playlist
    Rectangle {
        id: dragGhost
        objectName: "dragGhost"
        visible: dragSession.active
        z: 9999
        width: Math.min(340, dragGhostRow.implicitWidth + 24)
        height: 34
        radius: 6
        x: Math.max(4, Math.min(contentRoot.width - width - 4, dragSession.sceneX + 14))
        y: Math.max(4, Math.min(contentRoot.height - height - 4, dragSession.sceneY - 17))
        color: dragSession.overPlaylist ? "#1D3557" : "#222730"
        border.color: dragSession.overPlaylist ? "#3B82F6" : "#556070"
        border.width: dragSession.overPlaylist ? 2 : 1
        opacity: 0.95

        RowLayout {
            id: dragGhostRow
            anchors.fill: parent
            anchors.leftMargin: 10
            anchors.rightMargin: 10
            spacing: 8

            Text {
                text: dragSession.isFolder ? "📁" : "🎵"
                font.pixelSize: 14
            }
            Text {
                text: dragSession.label || "Item"
                color: "#FFFFFF"
                font.pixelSize: 12
                font.bold: true
                elide: Text.ElideRight
                Layout.maximumWidth: 190
            }
            Rectangle {
                radius: 3
                implicitWidth: badgeTxt.implicitWidth + 10
                implicitHeight: 18
                color: dragSession.isFolder ? "#7C4A03" : "#1E40AF"
                Text {
                    id: badgeTxt
                    anchors.centerIn: parent
                    text: dragSession.isFolder ? "Aleatória" : "Música"
                    color: "#FFFFFF"
                    font.pixelSize: 12
                    font.bold: true
                }
            }
        }
    }

    function initialize() {
        console.log("[MainContent] Final Stable Load (Pro 2)")
        syncNews()

        if (Backend) {
            historyModel.clear()
            var hist = Backend.getHistory()
            if (hist) { for (var i = 0; i < hist.length; i++) historyModel.append(hist[i]) }

            cartridgeModel.clear()
            var cart = Backend.getCartridges()
            if (cart) { for (var j = 0; j < cart.length; j++) cartridgeModel.append(cart[j]) }

            eventsModel.clear()
            var evts = Backend.getEvents()
            if (evts) { for (var k = 0; k < evts.length; k++) eventsModel.append(evts[k]) }
        }
    }
}
