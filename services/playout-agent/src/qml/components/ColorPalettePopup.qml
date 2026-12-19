import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

Popup {
    id: palettePopup
    padding: 10
    
    background: Rectangle {
        color: "#f3f3f3"
        border.color: "#ccc"
        radius: 4
        layer.enabled: true
    }
    
    signal colorSelected(string color)
    
    readonly property var themeBase: ["#FFFFFF", "#000000", "#E7E6E6", "#44546A", "#5B9BD5", "#ED7D31", "#A5A5A5", "#FFC000", "#4472C4", "#70AD47"]
    readonly property var standardRow: ["#C00000", "#FF0000", "#FFC000", "#FFFF00", "#92D050", "#00B050", "#00B0F0", "#0070C0", "#002060", "#7030A0"]
    
    // Shader/Variation logic would be complex in pure QML without JS helpers, but I'll provide a decent selection
    
    ColumnLayout {
        spacing: 10
        
        Text {
            text: "Cores do Tema"
            font.pixelSize: 11; color: "#666"
        }
        
        // Grid de Cores do Tema (Shades)
        Grid {
            columns: 10
            spacing: 2
            
            Repeater {
                model: themeBase
                Rectangle {
                    width: 18; height: 18
                    color: modelData
                    border.color: "#ccc"
                    MouseArea {
                        anchors.fill: parent; hoverEnabled: true
                        onEntered: parent.border.color = "#ff8800"
                        onExited: parent.border.color = "#ccc"
                        onClicked: { palettePopup.colorSelected(parent.color); palettePopup.close() }
                    }
                }
            }
            
            // Aqui eu poderia adicionar as variações (mais claras/escuras)
            // Para simplificar e manter o visual, vou focar nas cores principais e na linha padrão
        }
        
        Text {
            text: "Cores Padrão"
            font.pixelSize: 11; color: "#666"
        }
        
        // Linha de Cores Padrão
        Row {
            spacing: 2
            Repeater {
                model: standardRow
                Rectangle {
                    width: 18; height: 18
                    color: modelData
                    border.color: "#ccc"
                    MouseArea {
                        anchors.fill: parent; hoverEnabled: true
                        onEntered: parent.border.color = "#ff8800"
                        onExited: parent.border.color = "#ccc"
                        onClicked: { palettePopup.colorSelected(parent.color); palettePopup.close() }
                    }
                }
            }
        }
        
        // Sem preenchimento
        Rectangle {
            Layout.fillWidth: true
            height: 25
            color: mouseNone.containsMouse ? "#e5e5e5" : "transparent"
            border.color: mouseNone.containsMouse ? "#ccc" : "transparent"
            
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 4; spacing: 8
                Rectangle { width: 14; height: 14; color: "white"; border.color: "#ccc" }
                Text { text: "Sem Preenchimento"; font.pixelSize: 11; color: "#333" }
            }
            
            MouseArea {
                id: mouseNone
    anchors.fill: parent; hoverEnabled: true
                onClicked: { palettePopup.colorSelected("#cc0000"); palettePopup.close() }
            }
        }
    }
}
