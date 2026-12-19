/*
    RankingTab.qml - Visualização do Top Ranking (v38.3)
    - Clicar no badge (#1, #2...) → Adiciona Posição Dinâmica à Playlist
    - Clicar no botão 🎵 → Adiciona a Música fixa à Playlist
*/
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../.."

Rectangle {
    id: rankingTabRoot
    color: "transparent"

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // Header: Título e Botões de Ação
        Rectangle {
            Layout.fillWidth: true
            height: 40
            color: Theme.deskPanelDark
            
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                
                Text {
                    text: "RANKING"
                    color: Theme.deskText
                    font.bold: true
                    font.pixelSize: 11
                }

                Item { Layout.fillWidth: true }

                Button {
                    text: "TOP 10"
                    onClicked: if (typeof Backend !== 'undefined') Backend.generateTopPlaylist(10)
                    background: Rectangle {
                        implicitWidth: 50; implicitHeight: 22; radius: 4
                        color: parent.hovered ? Theme.nextUp : Theme.deskRaised
                    }
                    contentItem: Text {
                        text: parent.text; color: Theme.deskText; font.pixelSize: 11; font.bold: true
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }
                }

                Button {
                    text: "TOP 20"
                    onClicked: if (typeof Backend !== 'undefined') Backend.generateTopPlaylist(20)
                    background: Rectangle {
                        implicitWidth: 50; implicitHeight: 22; radius: 4
                        color: parent.hovered ? Theme.nextUp : Theme.deskRaised
                    }
                    contentItem: Text {
                        text: parent.text; color: Theme.deskText; font.pixelSize: 11; font.bold: true
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }

        // Lista do Ranking
        ListView {
            id: rankingList
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: (typeof Backend !== 'undefined' && Backend) ? Backend.getTopRanking() : []
            
            Connections {
                target: (typeof Backend !== 'undefined' && Backend) ? Backend : null
                function onRankingChanged() {
                    if (Backend) rankingList.model = Backend.getTopRanking()
                }
            }

            delegate: Rectangle {
                width: rankingList.width
                height: 50
                color: hoverArea.containsMouse ? Theme.deskHover : "transparent"
                border.color: Theme.deskBorder
                border.width: 0.5

                // Hover de fundo (não bloqueia cliques nos filhos)
                MouseArea {
                    id: hoverArea
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.NoButton
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: 8

                    // Badge da Posição — CLICÁVEL → Adiciona Posição Dinâmica
                    Rectangle {
                        width: 30; height: 30; radius: 6
                        color: badgeClick.containsMouse
                            ? Theme.deskText
                            : (modelData.rank <= 3 ? Theme.nextUp : Theme.deskRaised)
                        
                        Text {
                            anchors.centerIn: parent
                            text: "#" + modelData.rank
                            color: badgeClick.containsMouse
                                ? "#000"
                                : (modelData.rank <= 3 ? "white" : Theme.deskTextDim)
                            font.bold: true; font.pixelSize: 11
                        }

                        MouseArea {
                            id: badgeClick
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (typeof Backend !== 'undefined')
                                    Backend.addRankingSlot(modelData.rank)
                            }
                        }

                        ToolTip {
                            visible: badgeClick.containsMouse
                            text: "🏆 Adicionar Posição #" + modelData.rank + " à Playlist"
                            delay: 300
                        }
                    }

                    // Título e Artista
                    ColumnLayout {
                        spacing: 1
                        Layout.fillWidth: true
                        Text {
                            text: modelData.title
                            color: Theme.deskText
                            font.pixelSize: 11; font.bold: true
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                        Text {
                            text: modelData.artist
                            color: Theme.deskTextDim
                            font.pixelSize: 11
                            elide: Text.ElideRight
                            Layout.fillWidth: true
                        }
                    }

                    // Contador de execuções
                    Rectangle {
                        width: 30; height: 18; radius: 9
                        color: modelData.rank <= 3 ? Theme.nextUp : Theme.deskRaised
                        opacity: modelData.rank <= 3 ? 0.3 : 1.0
                        Text {
                            anchors.centerIn: parent
                            text: modelData.count
                            color: modelData.rank <= 3 ? "white" : Theme.deskTextDim
                            font.pixelSize: 12; font.bold: true
                        }
                    }

                    // Botão 🎵 — Adiciona a Música fixa à Playlist
                    Rectangle {
                        width: 28; height: 28; radius: 14
                        color: addSongClick.containsMouse ? Theme.nextUp : Theme.deskRaised

                        Text {
                            anchors.centerIn: parent
                            text: "🎵"
                            font.pixelSize: 12
                        }

                        MouseArea {
                            id: addSongClick
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (typeof Backend !== 'undefined')
                                    Backend.addToPlaylist(modelData.path)
                            }
                        }

                        ToolTip {
                            visible: addSongClick.containsMouse
                            text: "🎵 Adicionar Música à Playlist"
                            delay: 300
                        }
                    }
                }
            }

            // Empty state
            Text {
                anchors.centerIn: parent
                text: "Nenhuma música no ranking hoje."
                color: Theme.deskTextDim
                visible: rankingList.count === 0
                font.pixelSize: 11
            }
        }
    }
}
