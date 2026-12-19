import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Dialog {
    id: root
    title: "Gerenciar Trilhas de Fundo"
    x: (parent.width - width) / 2
    y: (parent.height - height) / 2
    width: 450
    height: 500
    modal: true
    
    property var bedsList: []
    property string playingPreview: ""
    
    signal previewRequested(string path)
    signal stopPreviewRequested()
    signal deleteRequested(string name)
    signal importRequested()

    background: Rectangle { color: Theme.deskPanelDark
            radius: 3; border.color: Theme.deskBorder; border.width: 1 }

    header: Rectangle {
        height: 44
            color: Theme.deskHover
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
            Text { text: "🎵 Gerenciar Trilhas de Notícia"; color: Theme.deskText; font.bold: true; font.pixelSize: 12 }
            Item { Layout.fillWidth: true }
            Text {
                text: "✕"
                color: Theme.deskText
                font.pixelSize: 14
                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        root.stopPreviewRequested()
                        root.close()
                    }
                }
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: 12
        Text {
            text: "Estes arquivos serão usados como fundo musical para a leitura de notícias."
            color: Theme.deskTextDim
            font.pixelSize: 12
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3
            border.color: Theme.deskBorder
            
            ListView {
                id: bedsListView
                anchors.fill: parent
                anchors.margins: 4
                clip: true
                model: root.bedsList
                spacing: 4
                
                delegate: Rectangle {
                    width: bedsListView.width
                    height: 48
                    color: Theme.deskPanelDark
                    radius: 4
                    border.color: Theme.deskBorder
                    
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        spacing: 10
                        
                        Text { text: "🎼"; font.pixelSize: 14 }
                        
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Text {
                                text: modelData.name
                                color: Theme.deskText
                                font.pixelSize: 11
                                font.bold: true
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Text {
                                text: modelData.size
                                color: Theme.deskTextDim
                                font.pixelSize: 11
                            }
                        }
                        
                        RowLayout {
                            spacing: 6
                            Rectangle {
                                width: 30
                                height: 30
                                radius: 15
                                color: Theme.deskRaised
                                Text {
                                    anchors.centerIn: parent
                                    text: root.playingPreview === modelData.path ? "⏹" : "▶"
                                    color: Theme.deskText
                                    font.pixelSize: 12
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: {
                                        if (root.playingPreview === modelData.path) root.stopPreviewRequested()
                                        else root.previewRequested(modelData.path)
                                    }
                                }
                            }
                            Rectangle {
                                width: 30
                                height: 30
                                radius: 15
                                color: Theme.deskRaised
                                Text {
                                    anchors.centerIn: parent
                                    text: "🗑"
                                    color: Theme.danger
                                    font.pixelSize: 12
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: root.deleteRequested(modelData.name)
                                }
                            }
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 40
            radius: 3
            color: Theme.nextUp
            RowLayout { anchors.centerIn: parent
            spacing: 8
            Text { text: "➕"
            color: "white" }
            Text { text: "Importar Nova Trilha"; color: "white"; font.bold: true; font.pixelSize: 12 } }
            MouseArea { anchors.fill: parent; onClicked: root.importRequested() }
        }
    }
}
