import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Rectangle {
    id: newsDelegate
    width: parent ? parent.width - 10 : 0
    height: 70
    radius: 3
    
    property var modelData: null
    property bool isPlaying: false
    property bool newsIsPlaying: false
    
    signal openDetails(var data)
    signal toggleRead(string id)
    signal playOriginal(string url, string id)
    signal speakNews(string id)
    signal pauseNews()
    signal resumeNews()
    signal stopNews()
    signal deleteNews(string id)
    signal openUrl(string url)
    
    property bool isHovered: mouseNews.containsMouse
    
    color: {
        if (!modelData) return "#1A1D22"
        if (isPlaying && modelData.id) return Qt.rgba(Theme.nextUp.r, Theme.nextUp.g, Theme.nextUp.b, 0.15)
        if (modelData.isRead) return "#1A1D22"
        return newsDelegate.isHovered ? "#252A31" : "#1A1D22"
    }
    border.color: (isPlaying && modelData && modelData.id) ? Theme.nextUp : "transparent"
    border.width: (isPlaying && modelData && modelData.id) ? 1 : 0
    
    MouseArea {
        id: mouseNews
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: newsDelegate.openDetails(modelData)
    }
    
    RowLayout {
        anchors.fill: parent
        anchors.margins: 4
        spacing: 8
    
        // Checkbox de lida
        Rectangle {
            Layout.alignment: Qt.AlignVCenter
            width: 22; height: 22; radius: 3
            color: (modelData && modelData.isRead) ? Theme.success : "#15181C"
            border.color: (modelData && modelData.isRead) ? Theme.success : Theme.deskBorder
            border.width: 1
            
            Text {
                anchors.centerIn: parent
                text: (modelData && modelData.isRead) ? "✓" : ""
                color: "white"; font.pixelSize: 13; font.bold: true
            }
            
            MouseArea {
                id: mouseRead
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: (mouse) => {
                    if (!modelData) return
                    mouse.accepted = true
                    newsDelegate.toggleRead(modelData.id)
                }
            }
            ToolTip { visible: mouseRead.containsMouse; text: (modelData && modelData.isRead) ? "Desmarcar" : "Marcar lida"; delay: 800 }
        }
        
        // Thumbnail — sempre visível
        Rectangle {
            Layout.preferredWidth: 60; Layout.preferredHeight: 44
            Layout.alignment: Qt.AlignVCenter
            radius: 4
            color: "#15181C"; border.color: Theme.deskBorder
            clip: true
            
            Image {
                id: newsThumb
                anchors.fill: parent
                source: (modelData && modelData.image_url) ? modelData.image_url : ""
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                opacity: status === Image.Ready ? 1.0 : 0.0
                Behavior on opacity { NumberAnimation { duration: 250 } }
            }
            // Placeholder quando não tem imagem ou está carregando
            Text {
                anchors.centerIn: parent
                text: newsThumb.status === Image.Loading ? "⏳" : "📰"
                font.pixelSize: 18; opacity: 0.4
                visible: newsThumb.status !== Image.Ready
            }
        }
        
        // Conteúdo central
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 2

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Rectangle {
                    visible: !!(modelData && modelData.isBreaking)
                    width: 56; height: 14; radius: 2
                    color: "#15181C"
                    border.color: Theme.deskBorder; border.width: 1
                    Text { anchors.centerIn: parent; text: "URGENTE"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                }
                Text {
                    text: (modelData && modelData.title) || ""; Layout.fillWidth: true
                    color: (modelData && modelData.isRead) ? Theme.deskTextDim : Theme.deskText
                    font.pixelSize: 11; font.bold: !(modelData && modelData.isRead)
                    elide: Text.ElideRight; maximumLineCount: 1
                }
            }
            Text {
                text: (modelData && modelData.summary) || ""; Layout.fillWidth: true
                color: Theme.deskTextDim; font.pixelSize: 11
                elide: Text.ElideRight; maximumLineCount: 1
                visible: !!(modelData && modelData.summary && modelData.summary.length > 0)
            }
                RowLayout {
                    spacing: 10
                    Rectangle {
                        width: sourceRow.width + 10; height: 14; radius: 2
                        color: "#15181C"
                        RowLayout {
                            id: sourceRow
                            anchors.centerIn: parent
                            spacing: 4
                            Text { 
                                text: (modelData && modelData.source) || ""
                                color: Theme.deskTextDim; font.pixelSize: 11; font.family: "Consolas" 
                            }
                            Text { 
                                text: "🎙️" 
                                visible: !!(modelData && modelData.audio_url && modelData.audio_url.length > 0)
                                color: Theme.nextUp; font.pixelSize: 12 
                            }
                            Text { 
                                text: "🤖" 
                                visible: !!(modelData && modelData.id)
                                color: Theme.deskTextDim; font.pixelSize: 12 
                            }
                        }
                    }
                    Text { text: "⭐ " + (modelData ? modelData.relevanceScore : 0); color: Theme.deskTextDim; font.pixelSize: 11; visible: !!(modelData && modelData.relevanceScore > 70) }
                }
        }
        
        // Ações
        RowLayout {
            spacing: 3; Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            
            // Play Original
            Rectangle {
                visible: !!(modelData && modelData.id) && !isPlaying && !!(modelData && modelData.audio_url && modelData.audio_url.length > 0)
                width: 28; height: 28; radius: 6
                color: "#15181C"
                border.color: mouseOriginal.containsMouse ? Theme.nextUp : Theme.deskBorder; border.width: 1
                Text { anchors.centerIn: parent; text: "🎙️"; color: "white"; font.pixelSize: 13 }
                MouseArea {
                    id: mouseOriginal
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: (mouse) => { mouse.accepted = true; newsDelegate.playOriginal(modelData.audio_url, modelData.id) }
                }
            }

            // Botão Robô (TTS)
            Rectangle {
                visible: !!(modelData && modelData.id) && !isPlaying
                width: 28; height: 28; radius: 6
                color: mouseSpeak.containsMouse ? Theme.nextUp : "#20252C"
                Text { anchors.centerIn: parent; text: "🤖"; font.pixelSize: 13 }
                MouseArea {
                    id: mouseSpeak
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: (mouse) => { mouse.accepted = true; newsDelegate.speakNews(modelData.id) }
                }
            }
            
            // Controles Tocando
            RowLayout {
                visible: isPlaying && !!(modelData && modelData.id)
                spacing: 3
                Rectangle {
                    width: 28; height: 28; radius: 6
                    color: "#15181C"; border.color: Theme.nextUp
                    Text { anchors.centerIn: parent; text: newsDelegate.newsIsPlaying ? "⏸" : "▶"; color: "white"; font.pixelSize: 11 }
                    MouseArea { anchors.fill: parent; onClicked: (mouse) => { mouse.accepted = true; if (newsDelegate.newsIsPlaying) newsDelegate.pauseNews(); else newsDelegate.resumeNews(); }}
                }
                Rectangle {
                    width: 28; height: 28; radius: 6
                    color: "#15181C"; border.color: Theme.deskTextDim
                    Text { anchors.centerIn: parent; text: "⏹"; color: Theme.deskTextDim; font.pixelSize: 11 }
                    MouseArea { anchors.fill: parent; onClicked: (mouse) => { mouse.accepted = true; newsDelegate.stopNews() }}
                }
            }

            // Editar, Excluir, Link
            Rectangle {
                width: 28; height: 28; radius: 6
                color: "#15181C"; border.color: Theme.deskBorder; border.width: 1
                Text { anchors.centerIn: parent; text: "✏️"; font.pixelSize: 13 }
                MouseArea { anchors.fill: parent; onClicked: newsDelegate.openDetails(modelData) }
            }
            Rectangle {
                width: 28; height: 28; radius: 6
                color: "#15181C"; border.color: Theme.deskBorder; border.width: 1
                Text { anchors.centerIn: parent; text: "🗑️"; font.pixelSize: 13 }
                MouseArea { anchors.fill: parent; onClicked: { if (modelData && modelData.id) newsDelegate.deleteNews(modelData.id) } }
            }
            Rectangle {
                width: 28; height: 28; radius: 6
                color: "#15181C"; border.color: Theme.deskBorder; border.width: 1
                visible: !!(modelData && modelData.url && modelData.url.length > 0)
                Text { anchors.centerIn: parent; text: "🔗"; font.pixelSize: 11 }
                MouseArea { anchors.fill: parent; onClicked: (mouse) => { if (modelData) { mouse.accepted = true; newsDelegate.openUrl(modelData.url) } }}
            }
        }
    }
}
