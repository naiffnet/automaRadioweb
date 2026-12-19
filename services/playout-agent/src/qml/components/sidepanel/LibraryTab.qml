/*
═══════════════════════════════════════════════════════════════════════════════
                LIBRARY TAB - Biblioteca Musical (layout Pro 2, UI-4)
═══════════════════════════════════════════════════════════════════════════════
Categorias à esquerda, busca (Ctrl+F) + botão Pasta..., tabela de resultados
(Artista | Título | Dur. | Tocou há) com duplo clique para inserir na playlist.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Rectangle {
    id: libraryRoot
    objectName: "libraryTab"

    signal addToPlaylistRequested(string path)

    property string selectedCategory: "Todas"
    property var dragSession: null
    property var categories: ["Todas", "MPB", "Sertanejo", "Forró", "Samba", "Gospel", "Vinhetas", "Comerciais", "Locuções", "Efeitos"]
    property var results: []

    color: Theme.deskPanelDark

    function focusSearch() {
        searchInput.forceActiveFocus()
        searchInput.selectAll()
    }

    function refresh() {
        if (!Backend) { results = []; return }
        try {
            var cats = Backend.getLibraryCategories()
            if (cats && cats.length > 0) categories = cats
        } catch (e) {}
        try {
            results = Backend.searchLibraryByCategory(selectedCategory, searchInput.text) || []
        } catch (e) {
            results = []
        }
    }

    Component.onCompleted: refresh()

    Connections {
        target: Backend
        ignoreUnknownSignals: true
        function onHistoryChanged() { libraryRoot.refresh() }
        function onCurrentTrackChanged() { libraryRoot.refresh() }
    }

    Shortcut {
        sequence: "Ctrl+F"
        onActivated: libraryRoot.focusSearch()
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ── Coluna de Categorias à esquerda ──────────────────────────────
        Rectangle {
            Layout.preferredWidth: 118
            Layout.fillHeight: true
            color: Theme.deskBase
            border.color: Theme.deskBorder

            ListView {
                id: catList
                anchors.fill: parent
                anchors.margins: 4
                clip: true
                spacing: 2
                model: libraryRoot.categories
                delegate: Rectangle {
                    width: catList.width
                    height: 26
                    radius: 3
                    readonly property bool active: libraryRoot.selectedCategory === modelData
                    color: active ? Theme.nextUp : (catMouse.containsMouse ? Theme.deskHover : "transparent")
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: parent.left; anchors.leftMargin: 8
                        anchors.right: parent.right; anchors.rightMargin: 6
                        text: modelData
                        color: active ? "#FFFFFF" : Theme.deskText
                        font.pixelSize: 12
                        font.bold: active
                        elide: Text.ElideRight
                    }
                    MouseArea {
                        id: catMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            libraryRoot.selectedCategory = modelData
                            libraryRoot.refresh()
                        }
                    }
                }
            }
        }

        // ── Busca + Tabela de Faixas ─────────────────────────────────────
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            // Barra de busca + Pasta...
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 38
                color: Theme.deskRaised
                border.color: Theme.deskBorder
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 5
                    spacing: 6
                    TextField {
                        id: searchInput
                        objectName: "librarySearchInput"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        placeholderText: "Buscar artista ou título (Ctrl+F)"
                        placeholderTextColor: Theme.deskTextDim
                        color: Theme.deskText
                        font.pixelSize: 12
                        background: Rectangle {
                            color: Theme.deskBg
                            border.color: searchInput.activeFocus ? Theme.nextUp : Theme.deskBorderStrong
                            radius: 3
                        }
                        onTextChanged: searchDebounce.restart()
                    }
                    Rectangle {
                        Layout.preferredHeight: 28
                        Layout.preferredWidth: 68
                        radius: 3
                        color: folderMouse.containsMouse ? Theme.deskButtonOn : Theme.deskHover
                        border.color: Theme.deskBorderStrong
                        Text { anchors.centerIn: parent; text: "Pasta…"; color: Theme.deskText; font.pixelSize: 12 }
                        MouseArea {
                            id: folderMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: if (Backend) Backend.openMasterFolderDialog()
                        }
                    }
                }
            }

            Timer {
                id: searchDebounce
                interval: 180
                repeat: false
                onTriggered: libraryRoot.refresh()
            }

            // Cabeçalho de colunas
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 24
                color: Theme.deskPanel
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 12; spacing: 8
                    Text { text: "Artista"; Layout.preferredWidth: 130; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                    Text { text: "Título"; Layout.fillWidth: true; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true }
                    Text { text: "Dur."; Layout.preferredWidth: 44; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignRight }
                    Text { text: "Tocou há"; Layout.preferredWidth: 58; color: Theme.deskTextDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignRight }
                }
            }

            // Lista de resultados
            ListView {
                id: trackList
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: libraryRoot.results
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 8 }

                delegate: Rectangle {
                    objectName: "libraryTrackRow"
                    width: trackList.width - 8
                    height: 28
                    color: rowMouse.dragStarted ? "#283B55" : (rowMouse.containsMouse ? "#283548" : (index % 2 ? Theme.deskPanel : Theme.deskPanelDark))
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.deskHover }

                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8; spacing: 8
                        Text { text: modelData.artist || "—"; Layout.preferredWidth: 130; color: Theme.deskText; font.pixelSize: 12; elide: Text.ElideRight }
                        Text { text: modelData.title || ""; Layout.fillWidth: true; color: Theme.deskText; font.pixelSize: 12; elide: Text.ElideRight }
                        Text { text: modelData.duration || "—"; Layout.preferredWidth: 44; color: Theme.deskTextDim; font.family: Theme.lcdFont; font.pixelSize: 12; horizontalAlignment: Text.AlignRight }
                        Text { text: modelData.lastPlayed || "—"; Layout.preferredWidth: 58; color: Theme.deskTextDim; font.pixelSize: 11; horizontalAlignment: Text.AlignRight }
                    }

                    MouseArea {
                        id: rowMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        preventStealing: true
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
                            if (!libraryRoot.dragSession || !libraryRoot.dragSession.rootItem) return
                            if (!dragStarted) {
                                var dx = mouse.x - pressX
                                var dy = mouse.y - pressY
                                if (dx * dx + dy * dy >= 36) {
                                    dragStarted = true
                                    var ptStart = rowMouse.mapToItem(libraryRoot.dragSession.rootItem, mouse.x, mouse.y)
                                    libraryRoot.dragSession.beginDrag(modelData.path || "", false, modelData.title || "", ptStart.x, ptStart.y)
                                }
                            } else {
                                var ptMove = rowMouse.mapToItem(libraryRoot.dragSession.rootItem, mouse.x, mouse.y)
                                libraryRoot.dragSession.updateDrag(ptMove.x, ptMove.y)
                            }
                        }
                        onReleased: (mouse) => {
                            if (dragStarted && libraryRoot.dragSession && libraryRoot.dragSession.rootItem) {
                                var ptEnd = rowMouse.mapToItem(libraryRoot.dragSession.rootItem, mouse.x, mouse.y)
                                libraryRoot.dragSession.finishDrag(ptEnd.x, ptEnd.y)
                            }
                            dragStarted = false
                        }
                        onCanceled: {
                            if (dragStarted && libraryRoot.dragSession) {
                                libraryRoot.dragSession.cancelDrag()
                            }
                            dragStarted = false
                        }
                        onDoubleClicked: {
                            if (modelData.path) libraryRoot.addToPlaylistRequested(modelData.path)
                        }
                    }
                }
            }
        }
    }
}
