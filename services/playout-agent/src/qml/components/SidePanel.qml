/*
═══════════════════════════════════════════════════════════════════════════════
                SIDE PANEL - Painel Esquerdo (layout Pro 2, UI-4)
═══════════════════════════════════════════════════════════════════════════════
Agrupa as 6 abas do painel esquerdo do layout Pro 2:
Biblioteca · Arquivos · Agenda · Notícias · Histórico · Ranking.
(A Cartucheira saiu para a faixa horizontal fixa inferior na UI-5.)
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "sidepanel"
import ".."

Rectangle {
    id: sidePanelRoot
    objectName: "sidePanel"

    property int currentTab: 0
    property string currentExplorerPath: ""
    property var playlistModel: null
    property var eventsModel: null
    property var historyModel: null
    property var cartridgeModel: null
    property var newsCategories: []
    property var newsList: []
    property bool isDarkTheme: true
    property var dragSession: null

    signal addToPlaylistRequested(string path)
    signal playSlotRequested(int index)
    signal loadSlotRequested(int index)
    signal clearSlotRequested(int index)
    signal addEventRequested()
    signal clearHistoryRequested()
    signal newsCategorySelected(string categoryId)
    signal newsRefreshRequested()

    color: Theme.deskPanel
    radius: 0
    border.color: Theme.deskBorder
    border.width: 1
    clip: true

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 0

        // ── Abas Pro 2: Biblioteca | Arquivos | Agenda | Notícias | Histórico | Ranking ──
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 34
            color: Theme.deskButton
            border.color: Theme.deskBorder

            RowLayout {
                anchors.fill: parent
                spacing: 0

                Repeater {
                    model: ["Biblioteca", "Arquivos", "Agenda", "Notícias", "Histórico", "Ranking"]
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        readonly property bool active: sidePanelRoot.currentTab === index
                        color: active ? Theme.deskPanelDark : (tabMouse.containsMouse ? Theme.deskButtonOn : "transparent")

                        Rectangle {
                            anchors.bottom: parent.bottom
                            width: parent.width
                            height: 2
                            color: active ? Theme.nextUp : "transparent"
                        }

                        Text {
                            anchors.centerIn: parent
                            text: modelData
                            color: active ? "#FFFFFF" : Theme.deskTextDim
                            font.pixelSize: 12
                            font.bold: active
                            elide: Text.ElideRight
                        }

                        MouseArea {
                            id: tabMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                sidePanelRoot.currentTab = index
                                if (index === 3) sidePanelRoot.newsRefreshRequested()
                            }
                        }
                    }
                }
            }
        }

        // ── Conteúdo das 6 Abas ─────────────────────────────────────────
        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: sidePanelRoot.currentTab

            // 0: Biblioteca (UI-4)
            LibraryTab {
                dragSession: sidePanelRoot.dragSession
                onAddToPlaylistRequested: (path) => sidePanelRoot.addToPlaylistRequested(path)
            }

            // 1: Arquivos (Explorador)
            ExplorerTab {
                dragSession: sidePanelRoot.dragSession
                currentPath: sidePanelRoot.currentExplorerPath
                onCurrentPathChanged: sidePanelRoot.currentExplorerPath = currentPath
                onAddToPlaylistRequested: (path) => sidePanelRoot.addToPlaylistRequested(path)
            }

            // 2: Agenda (Eventos)
            EventsTab {
                viewMode: "daily"
                model: sidePanelRoot.eventsModel
            }

            // 3: Notícias
            NewsTab {
                categories: sidePanelRoot.newsCategories
                newsList: sidePanelRoot.newsList
                onCategorySelected: (id) => sidePanelRoot.newsCategorySelected(id)
                onRefreshRequested: { if (Backend) Backend.forceNewsUpdate(); sidePanelRoot.newsRefreshRequested() }
            }

            // 4: Histórico
            HistoryTab {
                model: sidePanelRoot.historyModel
                onClearRequested: sidePanelRoot.clearHistoryRequested()
            }

            // 5: Ranking
            RankingTab {}
        }
    }
}
