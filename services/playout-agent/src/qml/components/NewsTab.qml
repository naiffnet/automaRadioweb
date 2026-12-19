import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../modules/news/ui"
import ".." as UI

Rectangle {
    id: newsTabRoot
    color: UI.Theme.deskBase

    property var categories: []
    property var newsList: []
    property string currentCategory: "geral"
    property bool newsIsPlaying: false
    property string playingNewsId: ""

    signal categorySelected(string id)
    signal refreshRequested()

    onCategoriesChanged: {
        if (categories && categories.length > 0) {
            var found = false
            for (var i = 0; i < categories.length; i++) {
                if (categories[i] && categories[i].id === currentCategory) {
                    found = true
                    break
                }
            }
            if (!found) {
                // Seleciona a primeira categoria ativa disponível
                selectCategory(categories[0].id)
            }
        }
    }

    function selectCategory(catId) {
        currentCategory = catId
        newsTabRoot.categorySelected(catId)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ── Barra de Categorias ──────────────────────────────────────────
        NewsCategoryChips {
            Layout.fillWidth: true
            categories: newsTabRoot.categories
            currentCategory: newsTabRoot.currentCategory
            onCategorySelected: (id) => newsTabRoot.selectCategory(id)
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: UI.Theme.deskBorder }

        // ── Status bar ─────────────────────────────────────────────────
        Rectangle {
            Layout.fillWidth: true
            height: 28
            color: UI.Theme.deskPanelDark

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 8
                spacing: 6

                Text {
                    Layout.fillWidth: true
                    text: newsTabRoot.newsList.length > 0
                        ? newsTabRoot.newsList.length + " notícias • " + newsTabRoot.currentCategory.toUpperCase()
                        : "Nenhuma notícia disponível"
                    color: UI.Theme.deskTextDim
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }

                Rectangle {
                    width: 22; height: 22; radius: 11
                    color: refreshMouse.containsMouse ? UI.Theme.deskHover : "transparent"
                    border.color: UI.Theme.deskBorder; border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "↺"; font.pixelSize: 13; font.bold: true
                        color: refreshMouse.containsMouse ? UI.Theme.deskText : UI.Theme.deskTextDim
                    }
                    MouseArea {
                        id: refreshMouse
                        anchors.fill: parent; hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: newsTabRoot.refreshRequested()
                    }
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: UI.Theme.deskBorder }

        // ── Estado vazio ───────────────────────────────────────────────
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: newsTabRoot.newsList.length === 0
            Column {
                anchors.centerIn: parent; spacing: 10
                Text { text: "📰"; font.pixelSize: 40; anchors.horizontalCenter: parent.horizontalCenter; opacity: 0.35 }
                Text { text: "Nenhuma notícia carregada"; color: UI.Theme.deskTextDim; font.pixelSize: 12; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: "Clique em ↺ para atualizar"; color: UI.Theme.deskTextDim; font.pixelSize: 12; anchors.horizontalCenter: parent.horizontalCenter }
            }
        }

        // ── Lista de Notícias ──────────────────────────────────────────
        ListView {
            id: newsListView
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: newsTabRoot.newsList.length > 0
            clip: true; spacing: 3

            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 6 }

            model: newsTabRoot.newsList

            delegate: NewsDelegate {
                width: newsListView.width - 10
                x: 5
                modelData: newsListView.model[index]
                isPlaying: newsTabRoot.newsIsPlaying && (modelData && modelData.id === newsTabRoot.playingNewsId)
                newsIsPlaying: newsTabRoot.newsIsPlaying

                onOpenDetails: function(data) {
                    if (data) {
                        newsDetailDialog.newsData = data
                        newsDetailDialog.open()
                    }
                }
                onToggleRead: function(id) {
                    if (Backend) Backend.toggleNewsRead(newsTabRoot.currentCategory, id)
                }
                onSpeakNews: function(id) {
                    if (Backend) Backend.speakSingleNews(newsTabRoot.currentCategory, id)
                    newsTabRoot.playingNewsId = id
                    newsTabRoot.newsIsPlaying = true
                }
                onPauseNews: {
                    if (Backend) Backend.stopOverlay()
                    newsTabRoot.newsIsPlaying = false
                }
                onResumeNews: {
                    newsTabRoot.newsIsPlaying = true
                }
                onStopNews: {
                    if (Backend) Backend.stopOverlay()
                    newsTabRoot.newsIsPlaying = false
                    newsTabRoot.playingNewsId = ""
                }
                onOpenUrl: function(url) {
                    if (url) Qt.openUrlExternally(url)
                }
                onDeleteNews: function(id) {
                    if (Backend) Backend.deleteNews(newsTabRoot.currentCategory, id)
                }
            }
        }
    }

    // ── Popup de Detalhes ──────────────────────────────────────────────
    NewsDetailDialog {
        id: newsDetailDialog
        parent: Overlay.overlay
    }
}
