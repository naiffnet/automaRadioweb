import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Rectangle {
    id: root
    Layout.fillWidth: true
    height: 125
    color: Theme.deskBase
    radius: 3
    border.color: Theme.deskBorder
    border.width: 1
    Layout.margins: 4
    
    property var categories: []
    property var selectedPriorities: []
    property string selectedRegion: "nacional"
    property string searchText: ""
    
    signal searchChanged(string text)
    signal priorityChanged(var priorities)
    signal regionChanged(string region)

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 4
        
        // Linha 1: Input de Busca
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Text { text: "🔍"; font.pixelSize: 14; opacity: searchInput.activeFocus ? 1.0 : 0.6 }
            
            TextField {
                id: searchInput
                Layout.fillWidth: true
            placeholderText: "O que você quer ler hoje?..."
                color: Theme.deskText; font.pixelSize: 12
            verticalAlignment: TextInput.AlignVCenter
            leftPadding: 10
                text: root.searchText
                background: Rectangle {
                    color: searchInput.activeFocus ? Theme.deskPanelDark : Theme.deskHover
                    radius: 6; border.color: searchInput.activeFocus ? Theme.nextUp : Theme.deskBorder; border.width: 1
                }
                onTextChanged: root.searchChanged(text)
                
                Rectangle {
                    anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                    width: 18
            height: 18
            radius: 9
            color: Theme.deskRaised
                    visible: searchInput.text !== ""
                    Text { anchors.centerIn: parent; text: "✕"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
                    MouseArea { anchors.fill: parent; onClicked: searchInput.text = "" }
                }
            }
        }
        
        // Linha 2: Chips de Prioridade
        RowLayout {
            Layout.fillWidth: true
            spacing: 0
            Text { Layout.preferredWidth: 85; Layout.leftMargin: 10; text: "⭐ PRIORIDADES:"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
            
            Rectangle {
                width: 25
            height: 32
            color: "transparent"
            visible: priorityFlick.contentX > 0
                Text { anchors.centerIn: parent; text: "◀"; color: Theme.deskTextDim; font.pixelSize: 11 }
                MouseArea { anchors.fill: parent; onClicked: priorityFlick.contentX = Math.max(0, priorityFlick.contentX - 100) }
            }

            Flickable {
                id: priorityFlick
                Layout.fillWidth: true
                Layout.preferredHeight: 32
                contentWidth: priorityChipRow.width
                clip: true
            interactive: true
            boundsBehavior: Flickable.StopAtBounds
                Row {
                    id: priorityChipRow
    anchors.verticalCenter: parent.verticalCenter
            spacing: 8
            padding: 2
                    Repeater {
                        model: root.categories.filter(c => c.id !== "favoritos")
                        Rectangle {
                            property bool isSelected: root.selectedPriorities.indexOf(modelData.id) !== -1
                            height: 24
            implicitWidth: chipLabel.width + 24
            radius: 12
                            color: isSelected ? Theme.nextUp : Theme.deskPanelDark
                            border.color: isSelected ? Theme.nextUp : Theme.deskBorder; border.width: 1
                            RowLayout {
                                id: chipLabel
    anchors.centerIn: parent
            spacing: 6
                                Text { text: isSelected ? "★" : "☆"; color: isSelected ? "white" : Theme.deskTextDim; font.pixelSize: 12 }
                                Text { text: modelData.name; color: isSelected ? "white" : Theme.deskTextDim; font.pixelSize: 12; font.bold: isSelected }
                            }
                            MouseArea {
                                anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    var current = Array.from(root.selectedPriorities);
                                    var index = current.indexOf(modelData.id);
                                    if (index === -1) current.push(modelData.id);
                                    else current.splice(index, 1);
                                    root.priorityChanged(current);
                                }
                            }
                        }
                    }
                }
            }
            Rectangle {
                width: 25
            height: 32
            color: "transparent"
            visible: priorityFlick.contentX < (priorityFlick.contentWidth - priorityFlick.width - 5)
                Text { anchors.centerIn: parent; text: "▶"; color: Theme.deskTextDim; font.pixelSize: 11 }
                MouseArea { anchors.fill: parent; onClicked: priorityFlick.contentX = Math.min(priorityFlick.contentWidth - priorityFlick.width, priorityFlick.contentX + 100) }
            }
        }

        // Linha 3: Filtro de Região
        RowLayout {
            Layout.fillWidth: true
            spacing: 0
            Text { Layout.preferredWidth: 85; Layout.leftMargin: 10; text: "🗺️ REGIÃO:"; color: Theme.deskTextDim; font.pixelSize: 11; font.bold: true }
            
            Rectangle {
                width: 25
            height: 32
            color: "transparent"
            visible: regionFlick.contentX > 0
                Text { anchors.centerIn: parent; text: "◀"; color: Theme.deskTextDim; font.pixelSize: 11 }
                MouseArea { anchors.fill: parent; onClicked: regionFlick.contentX = Math.max(0, regionFlick.contentX - 100) }
            }

            Flickable {
                id: regionFlick
                Layout.fillWidth: true
                Layout.preferredHeight: 32
                contentWidth: regionChipRow.width
                clip: true
            interactive: true
            boundsBehavior: Flickable.StopAtBounds
                Row {
                    id: regionChipRow
    anchors.verticalCenter: parent.verticalCenter
            spacing: 8
            padding: 2
                    Repeater {
                        model: [
                            {id: "nacional", name: "NACIONAL"},
                            {id: "sul", name: "SUL"},
                            {id: "sudeste", name: "SUDESTE"},
                            {id: "centro-oeste", name: "CENTRO-OESTE"},
                            {id: "nordeste", name: "NORDESTE"},
                            {id: "norte", name: "NORTE"}
                        ]
                        Rectangle {
                            property bool isSelected: root.selectedRegion === modelData.id
                            height: 24
            implicitWidth: regionLabel.width + 24
            radius: 12
                            color: isSelected ? Theme.nextUp : Theme.deskPanelDark
                            border.color: isSelected ? Theme.nextUp : Theme.deskBorder; border.width: 1
                            Text { id: regionLabel
    anchors.centerIn: parent
            text: modelData.name
            color: isSelected ? "white" : Theme.deskTextDim; font.pixelSize: 11; font.bold: isSelected }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.regionChanged(modelData.id) }
                        }
                    }
                }
            }
            Rectangle {
                width: 25
            height: 32
            color: "transparent"
            visible: regionFlick.contentX < (regionFlick.contentWidth - regionFlick.width - 5)
                Text { anchors.centerIn: parent; text: "▶"; color: Theme.deskTextDim; font.pixelSize: 11 }
                MouseArea { anchors.fill: parent; onClicked: regionFlick.contentX = Math.min(regionFlick.contentWidth - regionFlick.width, regionFlick.contentX + 100) }
            }
        }
    }
}
