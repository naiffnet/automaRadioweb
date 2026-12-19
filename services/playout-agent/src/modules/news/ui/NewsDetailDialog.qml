import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Dialog {
    id: root
    property var newsData: ({})
    
    x: (parent.width - width) / 2
    y: (parent.height - height) / 2
    width: Math.max(400, Math.min(parent.width * 0.85, 900))
    height: Math.max(350, Math.min(parent.height * 0.85, 650))
    modal: true
    
    signal markAsReadRequested(string category, string id)
    signal playOriginalRequested(string url, string id)
    signal speakNewsRequested(string category, string id)
    signal editRequested(var data)
    signal refreshRequested()

    background: Rectangle {
        color: Theme.deskPanelDark
        radius: 3
        border.color: Theme.deskBorder
        border.width: 1
    }
    
    header: Rectangle {
        height: 54
        color: Theme.deskHover
        border.color: (root.newsData && root.newsData.isBreaking) ? Theme.nextUp : Theme.deskBorder
        border.width: (root.newsData && root.newsData.isBreaking) ? 1 : 0
        radius: 3
        
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16
            anchors.rightMargin: 16
            spacing: 10
            
            Rectangle {
                visible: !!(root.newsData && root.newsData.isBreaking)
                width: 70
                height: 22
                radius: 2
                color: "white"
                Text {
                    anchors.centerIn: parent
                    text: "🔴 URGENTE"
                    color: Theme.nextUp
                    font.pixelSize: 12
                    font.bold: true
                }
            }
            
            Text {
                text: "📰"
                font.pixelSize: 18
                visible: !root.newsData.isBreaking
            }
            
            Text {
                text: "DETALHES DA NOTÍCIA"
                color: Theme.deskTextDim
                font.bold: true
                font.pixelSize: 11
                font.letterSpacing: 1
                Layout.fillWidth: true
            }
            
            Rectangle {
                width: 28
                height: 28
                radius: 3
                color: mouseCloseDetail.containsMouse ? Theme.nextUp : "transparent"
                Text {
                    anchors.centerIn: parent
                    text: "✕"
                    color: "white"
                    font.pixelSize: 14
                }
                MouseArea {
                    id: mouseCloseDetail
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: root.close()
                }
            }
        }
    }
    
    contentItem: ColumnLayout {
        spacing: 15
        
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3
            border.color: Theme.deskBorder
            
            ScrollView {
                id: scrollContent
                anchors.fill: parent
                clip: true
                // Qt 6.9: the attached ScrollBar.vertical may be null at creation; declare it explicitly.
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                contentWidth: availableWidth
                
                ColumnLayout {
                    width: scrollContent.availableWidth
                    spacing: 24
                    anchors.margins: 20
                    anchors.leftMargin: 20
                    anchors.rightMargin: 20
                    
                    RowLayout {
                        spacing: 15
                        Rectangle {
                            width: 120
                            height: 80
                            radius: 4
                            color: Theme.deskPanelDark
                            border.color: Theme.deskBorder
                            clip: true
                            visible: !!(root.newsData && root.newsData.image_url && root.newsData.image_url.length > 0)
                            Image {
                                anchors.fill: parent
                                source: root.newsData.image_url || ""
                                fillMode: Image.PreserveAspectCrop
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            
                            // Título da Notícia (Agora aqui dentro para quebrar linha)
                            Text {
                                text: (root.newsData && root.newsData.title) || ""
                                color: Theme.deskText
                                font.bold: true
                                font.pixelSize: 18
                                wrapMode: Text.WordWrap
                                lineHeight: 1.3
                                Layout.fillWidth: true
                            }
                            
                            RowLayout {
                                spacing: 10
                                Text {
                                    text: (root.newsData.source || "") + (root.newsData.category ? " • " + root.newsData.category.toUpperCase() : "")
                                    color: Theme.nextUp
                                    font.pixelSize: 11
                                    font.family: "Consolas"
                                }
                                Text {
                                    text: root.newsData.published || ""
                                    color: Theme.deskTextDim
                                    font.pixelSize: 12
                                    visible: !!text
                                }
                            }

                            Rectangle {
                                width: readStatusText.width + 16
                                height: 20
                                radius: 4
                                color: (root.newsData && root.newsData.isRead) ? Qt.rgba(Theme.nextUp.r, Theme.nextUp.g, Theme.nextUp.b, 0.1) : Theme.deskRaised
                                border.color: (root.newsData && root.newsData.isRead) ? Theme.nextUp : Theme.deskBorder
                                border.width: 1
                                Text {
                                    id: readStatusText
                                    anchors.centerIn: parent
                                    text: (root.newsData && root.newsData.isRead) ? "✓ LIDA" : "NÃO LIDA"
                                    color: (root.newsData && root.newsData.isRead) ? Theme.nextUp : Theme.deskTextDim
                                    font.pixelSize: 11
                                    font.bold: true
                                }
                            }
                        }
                    }
                    
                    Text {
                        text: root.newsData.description || ""
                        color: Theme.deskTextDim
                        font.pixelSize: 14
                        font.italic: true
                        wrapMode: Text.WordWrap
                        lineHeight: 1.4
                        Layout.fillWidth: true
                        visible: !!text && text !== root.newsData.title
                    }
                    
                    Rectangle {
                        Layout.fillWidth: true
                        height: 1
                        color: Theme.deskBorder
                        opacity: 0.5
                    }
                    
                    Text {
                        text: root.newsData.summary || "Sem conteúdo disponível."
                        color: Theme.deskText
                        font.pixelSize: 14
                        wrapMode: Text.WordWrap
                        lineHeight: 1.6
                        Layout.fillWidth: true
                    }
                    
                    Text {
                        text: "Fonte Original: " + (root.newsData.url || "")
                        color: Theme.nextUp
                        font.pixelSize: 12
                        font.italic: true
                        wrapMode: Text.WrapAnywhere
                        Layout.fillWidth: true
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: Qt.openUrlExternally(root.newsData.url)
                        }
                    }
                }
            }
        }
    }
    
    footer: Rectangle {
        height: 60
        color: Theme.deskHover
        
        RowLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 10
            
            Rectangle {
                width: 140
                height: 36
                radius: 3
                color: mouseMarkRead.containsMouse ? Theme.nextUp : Theme.deskRaised
                border.color: Theme.nextUp
                border.width: 1
                visible: !!(root.newsData && !root.newsData.isRead)
                
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 6
                    Text {
                        text: "✓"
                        color: Theme.nextUp
                        font.pixelSize: 12
                        font.bold: true
                    }
                    Text {
                        text: "Marcar como Lida"
                        color: mouseMarkRead.containsMouse ? "white" : Theme.deskText
                        font.pixelSize: 11
                    }
                }
                
                MouseArea {
                    id: mouseMarkRead
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        root.markAsReadRequested("", root.newsData.id)
                        root.close()
                    }
                }
            }
            
            Item { Layout.fillWidth: true }
            
            Rectangle {
                width: 120
                height: 36
                radius: 3
                color: Theme.deskRaised
                border.color: Theme.nextUp
                border.width: 1
                visible: !!(root.newsData && root.newsData.audio_url && root.newsData.audio_url.length > 0)
                
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 6
                    Text { text: "🎙️"; font.pixelSize: 14 }
                    Text { text: "Ouvir Áudio"; color: Theme.deskText; font.pixelSize: 11; font.bold: true }
                }
                
                MouseArea {
                    anchors.fill: parent
                    onClicked: root.playOriginalRequested(root.newsData.audio_url, root.newsData.id)
                }
            }
            
            Rectangle {
                width: 100
                height: 36
                radius: 3
                color: Theme.deskRaised
                border.color: Theme.deskText
                border.width: 1
                
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 6
                    Text { text: "✏"; font.pixelSize: 12 }
                    Text { text: "Editar"; color: Theme.deskText; font.pixelSize: 11 }
                }
                
                MouseArea {
                    anchors.fill: parent
                    onClicked: root.editRequested(root.newsData)
                }
            }
            
            Rectangle {
                width: 120
                height: 36
                radius: 3
                color: Theme.nextUp
                
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 6
                    Text { text: "🤖"; color: "white"; font.pixelSize: 14 }
                    Text { text: "Ler Notícia"; color: "white"; font.pixelSize: 11; font.bold: true }
                }
                
                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        root.speakNewsRequested("", root.newsData.id)
                        root.close()
                    }
                }
            }
        }
    }
}
