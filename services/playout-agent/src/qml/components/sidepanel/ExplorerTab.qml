/*
═══════════════════════════════════════════════════════════════════════════════
                         EXPLORER TAB - Navegador de Arquivos
═══════════════════════════════════════════════════════════════════════════════

Aba do painel lateral que permite navegar e adicionar arquivos à playlist.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Rectangle {
    id: explorerTabRoot
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES PÚBLICAS
    // ═══════════════════════════════════════════════════════════
    property string currentPath: ""
    property string searchMode: "all" // "all", "artist", "title"
    property var dragSession: null
    property string masterFolder: (Backend && Backend.settings) ? (Backend.settings.masterFolder || "") : ""
    property bool isAtMasterFolder: {
        var p = currentPath || ""
        var pNorm = p.replace(/\/+$/, "").toLowerCase()
        var mNorm = masterFolder.replace(/\/+$/, "").toLowerCase()
        return pNorm === mNorm || !p
    }
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal addToPlaylistRequested(string path)
    
    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA
    // ═══════════════════════════════════════════════════════════
    color: "transparent"
    
    // ═══════════════════════════════════════════════════════════
    // LÓGICA INTERNA
    // ═══════════════════════════════════════════════════════════
    function refresh() {
        explorerModel.clear()
        var items = Backend.listDir(explorerTabRoot.currentPath, searchField.text, explorerTabRoot.searchMode)
        // Local mode: items retorna imediatamente
        // Remote mode: items é [] e dados chegam via explorerDataChanged
        for (var i = 0; i < items.length; i++) {
            explorerModel.append(items[i])
        }
    }
    
    // v7.2: Async explorer data (remote mode)
    Connections {
        target: Backend
        ignoreUnknownSignals: true
        
        function onExplorerDataChanged(items) {
            explorerModel.clear()
            for (var i = 0; i < items.length; i++) {
                explorerModel.append(items[i])
            }
        }
        
        function onSettingsChanged() {
            var newMaster = (Backend && Backend.settings) ? (Backend.settings.masterFolder || "") : ""
            if (explorerTabRoot.masterFolder !== newMaster) {
                explorerTabRoot.masterFolder = newMaster
                explorerTabRoot.currentPath = newMaster
                explorerTabRoot.refresh()
            }
        }
    }
    
    Component.onCompleted: {
        if (!currentPath && masterFolder) {
            currentPath = masterFolder
        } else {
            refresh()
        }
    }
    onCurrentPathChanged: refresh()
    
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 0
        
        // ═══════════════════════════════════════════════════════
        // BARRA DE NAVEGAÇÃO (No topo)
        // ═══════════════════════════════════════════════════════
        Rectangle {
            Layout.fillWidth: true
            height: 42
            color: Theme.deskPanelDark
            
            // Linha inferior decorativa
            Rectangle { width: parent.width; height: 1; color: Theme.deskBorder; anchors.bottom: parent.bottom }
            
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12; anchors.rightMargin: 12
                spacing: 10
                
                // Botão Voltar (Azul como solicitado)
                Rectangle {
                    width: 28; height: 28; radius: 6
                    color: {
                        if (explorerTabRoot.isAtMasterFolder) return Theme.deskBase
                        if (mouseBack.pressed) return Qt.darker(Theme.nextUp, 1.2)
                        return mouseBack.containsMouse ? Qt.lighter(Theme.nextUp, 1.1) : Theme.nextUp
                    }
                    border.color: Theme.deskBorder
                    
                    Text {
                        anchors.centerIn: parent
                        text: "⬅"
                        font.pixelSize: 14; font.bold: true
                        color: explorerTabRoot.isAtMasterFolder ? Theme.deskTextDim : "#ffffff"
                    }
                    MouseArea {
                        id: mouseBack; anchors.fill: parent; hoverEnabled: true
                        enabled: !explorerTabRoot.isAtMasterFolder
                        onClicked: {
                            searchField.text = ""
                            var prev = explorerTabRoot.currentPath
                            explorerTabRoot.currentPath = Backend.getParentDir(explorerTabRoot.currentPath)
                            if (prev === explorerTabRoot.currentPath) explorerTabRoot.refresh()
                        }
                    }
                }
                
                // Breadcrumb / Caminho (Tornado Clicável)
                Rectangle {
                    Layout.fillWidth: true
                    height: 32
                    color: mousePath.containsMouse ? Theme.deskHover : "transparent"
                    radius: 4
                    
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 4; anchors.rightMargin: 4
                        spacing: 6
                        
                        Text { text: "📂"; font.pixelSize: 14 }
                        
                        Text {
                            text: {
                                var p = explorerTabRoot.currentPath || ""
                                var master = (Backend && Backend.settings) ? (Backend.settings.masterFolder || "") : ""
                                var pNorm = p.replace(/\/+$/, "")
                                var mNorm = master.replace(/\/+$/, "")
                                if (!p) return "Meu Computador"
                                if (master && pNorm === mNorm) return "Pasta Mestra"
                                
                                if (master && pNorm.startsWith(mNorm)) {
                                    var rel = pNorm.substring(mNorm.length).replace(/^[\\\/]/, "")
                                    return rel ? rel : "Pasta Mestra"
                                }
                                return p.split(/[\\/]/).pop() || p
                            }
                            color: Theme.deskText
                            font.pixelSize: 12; font.bold: true
                            elide: Text.ElideMiddle
                            Layout.fillWidth: true
                        }
                    }
                    
                    MouseArea {
                        id: mousePath; anchors.fill: parent; hoverEnabled: true
                        onClicked: {
                            var master = (Backend && Backend.settings) ? (Backend.settings.masterFolder || "") : ""
                            if (master) explorerTabRoot.currentPath = master
                            else explorerTabRoot.refresh()
                        }
                    }
                }
                
                // Refresh (Azul como solicitado)
                Rectangle {
                    width: 28; height: 28; radius: 6
                    color: mouseRefresh.pressed ? Qt.darker(Theme.nextUp, 1.2) : (mouseRefresh.containsMouse ? Qt.lighter(Theme.nextUp, 1.1) : Theme.nextUp)
                    border.color: Theme.deskBorder
                    Text { anchors.centerIn: parent; text: "🔄"; font.pixelSize: 13; color: "#ffffff" }
                    MouseArea {
                        id: mouseRefresh; anchors.fill: parent; hoverEnabled: true
                        onClicked: {
                            var master = (Backend && Backend.settings) ? (Backend.settings.masterFolder || "") : ""
                            var prev = explorerTabRoot.currentPath
                            if (master) explorerTabRoot.currentPath = master
                            // Se já era o master, currentPath no muda, entao refresh manual
                            if (prev === explorerTabRoot.currentPath) explorerTabRoot.refresh()
                        }
                    }
                }
            }
        }
        
        // ═══════════════════════════════════════════════════════
        // LISTA DE ARQUIVOS (Agora no meio, expandindo)
        // ═══════════════════════════════════════════════════════
        ListView {
            id: explorerListView
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: 8; Layout.rightMargin: 8; Layout.topMargin: 4 // Devolvemos as margens laterais
            clip: true
            model: ListModel { id: explorerModel }
            boundsBehavior: Flickable.StopAtBounds
            
            delegate: Rectangle {
                id: expItemDelegate
                objectName: isFolder ? "explorerFolderRow" : "explorerFileRow"
                width: explorerListView.width
                height: 32
                color: mouseItem.dragStarted ? "#283B55" : (mouseItem.containsMouse ? Theme.deskHover : "transparent")
                radius: 4
                
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 8; anchors.rightMargin: 8
                    spacing: 12
                    
                    Text { 
                        text: isFolder ? "📁" : "🎵"
                        font.pixelSize: 14
                        opacity: isFolder ? 0.9 : 0.6
                    }
                    
                    Text {
                        text: name
                        color: isFolder ? Theme.deskText : Theme.deskTextDim
                        font.pixelSize: 11
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                    
                    Text {
                        text: duration || ""
                        color: Theme.deskTextDim
                        font.pixelSize: 12
                        visible: !isFolder && duration !== ""
                    }
                }
                
                MouseArea {
                    id: mouseItem
                    anchors.fill: parent
                    hoverEnabled: true
                    preventStealing: true
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    cursorShape: dragStarted ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                    property real pressX: 0
                    property real pressY: 0
                    property bool dragStarted: false
                    onPressed: (mouse) => {
                        if (mouse.button === Qt.LeftButton) {
                            pressX = mouse.x
                            pressY = mouse.y
                            dragStarted = false
                        }
                    }
                    onPositionChanged: (mouse) => {
                        if (!(mouse.buttons & Qt.LeftButton)) return
                        if (!explorerTabRoot.dragSession || !explorerTabRoot.dragSession.rootItem) return
                        if (!dragStarted) {
                            var dx = mouse.x - pressX
                            var dy = mouse.y - pressY
                            if (dx * dx + dy * dy >= 36) {
                                dragStarted = true
                                var ptStart = mouseItem.mapToItem(explorerTabRoot.dragSession.rootItem, mouse.x, mouse.y)
                                explorerTabRoot.dragSession.beginDrag(path || "", !!isFolder, name || "", ptStart.x, ptStart.y)
                            }
                        } else {
                            var ptMove = mouseItem.mapToItem(explorerTabRoot.dragSession.rootItem, mouse.x, mouse.y)
                            explorerTabRoot.dragSession.updateDrag(ptMove.x, ptMove.y)
                        }
                    }
                    onReleased: (mouse) => {
                        if (dragStarted && explorerTabRoot.dragSession && explorerTabRoot.dragSession.rootItem) {
                            var ptEnd = mouseItem.mapToItem(explorerTabRoot.dragSession.rootItem, mouse.x, mouse.y)
                            explorerTabRoot.dragSession.finishDrag(ptEnd.x, ptEnd.y)
                        }
                        dragStarted = false
                    }
                    onCanceled: {
                        if (dragStarted && explorerTabRoot.dragSession) {
                            explorerTabRoot.dragSession.cancelDrag()
                        }
                        dragStarted = false
                    }
                    onClicked: (mouse) => {
                        if (mouse.button === Qt.RightButton) {
                            if (isFolder) { folderMenu.contextPath = path; folderMenu.popup() }
                            else { fileMenu.contextPath = path; fileMenu.contextName = name; fileMenu.popup() }
                        }
                    }
                    onDoubleClicked: {
                        if (isFolder) explorerTabRoot.currentPath = path
                        else explorerTabRoot.addToPlaylistRequested(path)
                    }
                }
            }
            
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
        }
        
        // Barra de Pré-Escuta (Aparece em cima da busca)
        PrelistenBar {
            id: prelistenBar
            Layout.fillWidth: true
            Layout.leftMargin: 4; Layout.rightMargin: 4; Layout.bottomMargin: 0
        }

        // ═══════════════════════════════════════════════════════
        // RODAPÉ DE BUSCA (Estilizado com Container)
        // ═══════════════════════════════════════════════════════
        Rectangle {
            Layout.fillWidth: true
            height: 100
            color: Theme.deskBase 
            Layout.margins: 0
            
            // Container Interno com Borda
            Rectangle {
                anchors.fill: parent
                anchors.margins: 4
                color: Qt.rgba(1, 1, 1, 0.03) // Sutil transparência
                radius: 10
                border.color: Qt.rgba(1, 1, 1, 0.1)
                border.width: 1

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: 8
                    
                    // Filtros
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        
                        Repeater {
                            model: [
                                { key: "all", label: "TUDO" },
                                { key: "artist", label: "ARTISTA" },
                                { key: "title", label: "TÍTULO" }
                            ]
                            
                            Rectangle {
                                Layout.fillWidth: true
                                height: 32
                                radius: 8
                                color: explorerTabRoot.searchMode === modelData.key ? Theme.nextUp : Qt.rgba(1, 1, 1, 0.05)
                                border.color: explorerTabRoot.searchMode === modelData.key ? Theme.nextUp : Qt.rgba(1, 1, 1, 0.1)
                                
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData.label
                                    color: explorerTabRoot.searchMode === modelData.key ? "white" : Theme.nextUp
                                    font.pixelSize: 11; font.bold: true
                                }
                                
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        explorerTabRoot.searchMode = modelData.key
                                        explorerTabRoot.refresh()
                                    }
                                }
                            }
                        }
                    }
                    
                    // Campo de Busca e Botão
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        
                        Rectangle {
                            Layout.fillWidth: true
                            height: 40
                            color: Theme.deskBase
                            radius: 10
                            border.color: {
                                if (searchField.activeFocus) return Theme.nextUp
                                return Qt.rgba(1, 1, 1, 0.15)
                            }
                            border.width: 1
                            
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 12; anchors.rightMargin: 12
                                spacing: 8
                                
                                TextField {
                                    id: searchField
                                    Layout.fillWidth: true
                                    placeholderText: "Buscar músicas na biblioteca..."
                                    font.pixelSize: 12
                                    color: Theme.deskText
                                    placeholderTextColor: Theme.deskTextDim
                                    background: null
                                    onAccepted: explorerTabRoot.refresh()
                                    
                                    Text {
                                        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                        text: "✕"; color: Theme.deskTextDim; visible: searchField.text !== ""
                                        font.pixelSize: 14
                                        MouseArea {
                                            anchors.fill: parent
                                            onClicked: { searchField.text = ""; explorerTabRoot.refresh(); searchField.forceActiveFocus() }
                                        }
                                    }
                                }
                            }
                        }
                        
                        // Botão Procurar (Ícone Arredondado Laranja)
                        Rectangle {
                            width: 50; height: 40; radius: 10
                            color: mouseSearchBtn.pressed ? Qt.darker(Theme.nextUp, 1.2) : (mouseSearchBtn.containsMouse ? Qt.lighter(Theme.nextUp, 1.1) : Theme.nextUp)
                            
                            Text { 
                                anchors.centerIn: parent
                                text: "🔍" 
                                font.pixelSize: 18
                                color: "white" 
                            }
                            
                            MouseArea {
                                id: mouseSearchBtn; anchors.fill: parent; hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: explorerTabRoot.refresh()
                            }
                        }
                    }
                }
            }
        }
    }
    
    // Menu de Contexto para Pastas
    Menu {
        id: folderMenu
        property string contextPath: ""
        background: Rectangle { implicitWidth: 250; color: Theme.deskPanel; border.color: Theme.deskBorderStrong; radius: 5 }
        delegate: MenuItem {
            id: fmItem
            implicitHeight: 32
            contentItem: Text {
                text: fmItem.text; color: "#FFFFFF"; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; leftPadding: 10
            }
            background: Rectangle { color: fmItem.highlighted ? "#2F5C9A" : "transparent"; radius: 3 }
        }
        
        Action { 
            text: "🎰 Modo Aleatório (Pasta Inteligente)"
            onTriggered: Backend.addFolderToPlaylist(folderMenu.contextPath, "random")
        }
    }
    
    // Menu de Contexto para Arquivos de Música
    Menu {
        id: fileMenu
        property string contextPath: ""
        property string contextName: ""
        background: Rectangle { implicitWidth: 220; color: Theme.deskPanel; border.color: Theme.deskBorderStrong; radius: 5 }
        delegate: MenuItem {
            id: flItem
            implicitHeight: 32
            contentItem: Text {
                text: flItem.text; color: "#FFFFFF"; font.pixelSize: 12; verticalAlignment: Text.AlignVCenter; leftPadding: 10
            }
            background: Rectangle { color: flItem.highlighted ? "#2F5C9A" : "transparent"; radius: 3 }
        }
        
        Action { 
            text: "🎧 Pré-Escutar"
            onTriggered: Backend.playPrelisten(fileMenu.contextPath)
        }
        
        MenuSeparator { contentItem: Rectangle { implicitHeight: 1; color: Theme.deskButtonOn } }
        
        Action { 
            text: "➕ Adicionar à Playlist"
            onTriggered: explorerTabRoot.addToPlaylistRequested(fileMenu.contextPath)
        }
        
        Action { 
            text: "▶️ Tocar Agora"
            onTriggered: Backend.playNow(fileMenu.contextPath)
        }
    }
}
