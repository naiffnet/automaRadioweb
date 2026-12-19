import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Rectangle {
    id: root
    Layout.fillWidth: true
    height: 40
    color: Theme.deskHover
    
    property int newsCount: 0
    signal refreshRequested()
    signal bedsRequested()

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 15
        anchors.rightMargin: 15
        spacing: 12
        
        Text {
            text: "📰"
            font.pixelSize: 16
        }
        
        Text {
            text: "Central de Notícias"
            color: Theme.deskText
            font.pixelSize: 14
            font.bold: true
        }
        
        // Badge com contagem
        Rectangle {
            width: countText.width + 16
            height: 20
            radius: 10
            color: Theme.deskBase
            border.color: Theme.deskBorder
            
            Text {
                id: countText
                anchors.centerIn: parent
                text: root.newsCount + " itens"
                color: Theme.deskTextDim
                font.pixelSize: 12
                font.family: "Consolas"
            }
        }
        
        // Espaço elástico
        Item { Layout.fillWidth: true }
        
        // Botão Atualizar
        Rectangle {
            width: refreshRow.width + 16
            height: 28
            radius: 3
            color: mouseRefresh.containsMouse ? Theme.deskRaised : Theme.deskPanelDark
            border.color: Theme.deskBorder
            border.width: 1
            
            RowLayout {
                id: refreshRow
                anchors.centerIn: parent
                spacing: 6
                Text { text: "🔄"; font.pixelSize: 11 }
                Text { text: "Atualizar"; color: Theme.deskText; font.pixelSize: 12 }
            }
            
            MouseArea {
                id: mouseRefresh
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.refreshRequested()
            }
        }

        // Botão Trilhas
        Rectangle {
            width: bedsBtnRow.width + 16
            height: 28
            radius: 3
            color: mouseBeds.containsMouse ? Theme.nextUp : Theme.deskPanelDark
            border.color: mouseBeds.containsMouse ? Theme.nextUp : Theme.deskBorder
            border.width: 1
            
            RowLayout {
                id: bedsBtnRow
                anchors.centerIn: parent
                spacing: 6
                Text { text: "🎵"; font.pixelSize: 11 }
                Text { text: "Trilhas"; color: mouseBeds.containsMouse ? "white" : Theme.deskText; font.pixelSize: 12; font.bold: true }
            }
            
            MouseArea {
                id: mouseBeds
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.bedsRequested()
            }
            
            ToolTip {
                visible: mouseBeds.containsMouse
                text: "Gerenciar fundos musicais para notícias"
                delay: 500
            }
        }
    }
}
