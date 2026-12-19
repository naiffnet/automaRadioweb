import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Rectangle {
    id: root
    Layout.fillWidth: true
    height: 48
    color: "#1A1D22"
    
    property var categories: []
    property string currentCategory: ""
    signal categorySelected(string categoryId)

    RowLayout {
        anchors.fill: parent
        spacing: 0
        
        // Seta Esquerda
        Rectangle {
            width: 30
            height: parent.height
            color: "transparent"
            visible: catFlick.contentX > 0
            
            Text {
                anchors.centerIn: parent
                text: "◀"
                color: Theme.deskTextDim
                font.pixelSize: 12
            }
            
            MouseArea {
                anchors.fill: parent
                onClicked: catFlick.contentX = Math.max(0, catFlick.contentX - 150)
            }
        }

        Flickable {
            id: catFlick
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: catChipsContainer.width
            clip: true
            interactive: true
            boundsBehavior: Flickable.StopAtBounds
            
            Row {
                id: catChipsContainer
                anchors.verticalCenter: parent.verticalCenter
                padding: 10
                spacing: 8
                
                Repeater {
                    model: root.categories
                    
                    Rectangle {
                        id: catTab
                        property bool isActive: modelData.id === root.currentCategory
                        property bool isFavoritos: modelData.id === "favoritos"
                        
                        height: 32
                        implicitWidth: catRow.width + 24
                        radius: 3
                        
                        color: isActive ? Theme.nextUp : (mouseCat.containsMouse ? "#252A31" : "#15181C")
                        border.color: isActive ? Theme.nextUp : Theme.deskBorder
                        border.width: 1
                        
                        RowLayout {
                            id: catRow
                            anchors.centerIn: parent
                            spacing: 8
                            
                            Text {
                                visible: catTab.isFavoritos
                                text: "★"
                                color: catTab.isActive ? Theme.nextUp : Theme.nextUp
                                font.pixelSize: 12
                            }

                            Text {
                                text: catTab.isFavoritos ? "FAVORITOS" : modelData.name
                                color: catTab.isActive ? "white" : Theme.deskText
                                font.pixelSize: 11
                                font.bold: catTab.isActive
                            }
                            
                            Rectangle {
                                visible: !!(modelData && !catTab.isFavoritos && modelData.count > 0)
                                width: 20
                                height: 16
                                radius: 8
                                color: catTab.isActive ? Qt.rgba(1,1,1,0.3) : "#252A31"
                                
                                Text {
                                    anchors.centerIn: parent
                                    text: modelData ? modelData.count : "0"
                                    color: catTab.isActive ? "white" : Theme.deskTextDim
                                    font.pixelSize: 11
                                    font.bold: true
                                }
                            }
                        }
                        
                        MouseArea {
                            id: mouseCat
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.categorySelected(modelData.id)
                        }
                    }
                }
            }
        }
        
        // Seta Direita
        Rectangle {
            width: 30
            height: parent.height
            color: "transparent"
            visible: catFlick.contentX < (catFlick.contentWidth - catFlick.width - 5)
            
            Text {
                anchors.centerIn: parent
                text: "▶"
                color: Theme.deskTextDim
                font.pixelSize: 12
            }
            
            MouseArea {
                anchors.fill: parent
                onClicked: catFlick.contentX = Math.min(catFlick.contentWidth - catFlick.width, catFlick.contentX + 150)
            }
        }
    }
}
