/*
═══════════════════════════════════════════════════════════════════════════════
                         CARTRIDGE TAB - Cartucheira (F1-F12)
═══════════════════════════════════════════════════════════════════════════════

Aba do painel lateral que exibe a cartucheira de efeitos e vinhetas.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

Rectangle {
    id: cartridgeTabRoot
    
    property var model: null
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal playRequested(int index)
    signal loadRequested(int index)
    signal clearRequested(int index)
    
    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA
    // ═══════════════════════════════════════════════════════════
    color: "transparent"

    property int currentPage: Backend ? Backend.getCartridgePage() : 0
    property bool hookMode: Backend ? Backend.getCartridgeHookMode() : false

    ColumnLayout {
        anchors.fill: parent
        spacing: 4

        // Barra de Páginas (P1..P5) + Modo Hook (P2-7)
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 4
            Layout.rightMargin: 4
            spacing: 4

            Repeater {
                model: Backend ? Backend.getCartridgePageCount() : 5
                delegate: Rectangle {
                    Layout.preferredHeight: 22
                    Layout.fillWidth: true
                    radius: 3
                    color: cartridgeTabRoot.currentPage === index ? Theme.nextUp : Theme.deskBase
                    border.color: Theme.deskBorder
                    Text {
                        anchors.centerIn: parent
                        text: "P" + (index + 1)
                        color: cartridgeTabRoot.currentPage === index ? "white" : Theme.deskTextDim
                        font.pixelSize: 12
                        font.bold: true
                    }
                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            cartridgeTabRoot.currentPage = index
                            if (Backend) Backend.setCartridgePage(index)
                        }
                    }
                }
            }

            Rectangle {
                Layout.preferredHeight: 22
                Layout.preferredWidth: 52
                radius: 3
                color: cartridgeTabRoot.hookMode ? "#eab308" : Theme.deskBase
                border.color: Theme.deskBorder
                Text {
                    anchors.centerIn: parent
                    text: "HOOK"
                    color: cartridgeTabRoot.hookMode ? "#000000" : Theme.deskTextDim
                    font.pixelSize: 11
                    font.bold: true
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: {
                        cartridgeTabRoot.hookMode = !cartridgeTabRoot.hookMode
                        if (Backend) Backend.setCartridgeHookMode(cartridgeTabRoot.hookMode)
                    }
                }
            }
        }

        GridView {
            id: cartridgeGridView
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 4
            // Ajuste dinâmico para 2 colunas que preenchem o espaço
            cellWidth: width / 2; cellHeight: Math.max(70, height / 6.2); clip: true
        
        ScrollBar.vertical: ScrollBar {
            policy: ScrollBar.AlwaysOn
            width: 8
            active: true
        }
        
        model: cartridgeTabRoot.model
        
        delegate: Rectangle {
            id: slotRoot
            width: cartridgeGridView.cellWidth - 10
            height: cartridgeGridView.cellHeight - 10
            radius: 3
            
            // Fundo com profundidade (Hardware Style)
            gradient: Gradient {
                GradientStop { position: 0.0; color: slotName ? Theme.deskRaised : Theme.deskBase }
                GradientStop { position: 1.0; color: slotName ? Theme.deskPanelDark : Theme.deskBase }
            }
            
            border.color: {
                if (Backend && Backend.cartridgeActiveIndex === slotIndex) return slotColor || Theme.nextUp
                if (mouseArea.pressed) return slotColor || Theme.nextUp
                if (mouseArea.containsMouse) return Theme.deskBorderStrong
                return Theme.deskBorder
            }
            border.width: (Backend && Backend.cartridgeActiveIndex === slotIndex) ? 2 : 1
            
            // Glow Interno (Aura do Botão)
            Rectangle {
                anchors.fill: parent; radius: 3; opacity: (Backend && Backend.controlsLocked) ? 0.05 : (mouseArea.containsMouse ? 0.2 : 0.1)
                visible: slotName !== ""
                gradient: Gradient {
                    GradientStop { position: 0.0; color: slotColor || Theme.nextUp }
                    GradientStop { position: 1.0; color: "transparent" }
                }
            }

            // Barra de Progresso Interna (Elite)
            Rectangle {
                id: progressBar
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                anchors.top: parent.top
                width: (Backend && Backend.cartridgeActiveIndex === slotIndex) ? parent.width * Backend.cartridgeProgress : 0
                color: slotColor || Theme.nextUp
                opacity: 0.3
                radius: 3
                visible: width > 0
                
                Behavior on width {
                    enabled: Backend && Backend.cartridgeActiveIndex === slotIndex
                    NumberAnimation { duration: 100; easing.type: Easing.Linear }
                }
            }

            // MouseArea Principal
            MouseArea {
                id: mouseArea; anchors.fill: parent; hoverEnabled: true
                enabled: Backend ? !Backend.controlsLocked : true
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: function(mouse) {
                    if (mouse.button === Qt.RightButton) {
                        palette.open()
                    } else if (slotName) {
                        cartridgeTabRoot.playRequested(slotIndex)
                    } else {
                        cartridgeTabRoot.loadRequested(slotIndex)
                    }
                }
            }

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 8; spacing: 0
                
                // Topo: Tecla + Ações secundárias
                RowLayout {
                    Layout.fillWidth: true
                    height: 24
                    z: 10
                    
                    Rectangle {
                        width: 24; height: 16; radius: 3; color: Theme.deskBase; opacity: 0.4
                        Text {
                            anchors.centerIn: parent
                            text: slotKey
                            color: slotName ? (slotColor || Theme.deskText) : Theme.deskTextDim
                            font.pixelSize: 12; font.bold: true; font.family: "Outfit"
                        }
                    }
                    
                    Item { Layout.fillWidth: true }
                    
                    // Botão Paleta de Cores
                    Rectangle {
                        width: 24; height: 24; radius: 12; color: "#000000"; opacity: mouseColor.containsMouse ? 0.8 : 0.3
                        visible: slotName !== ""
                        border.color: mouseColor.containsMouse ? (slotColor || "#cc0000") : "transparent"
                        Text { anchors.centerIn: parent; text: "🎨"; font.pixelSize: 12 }
                        MouseArea {
                            id: mouseColor
                            anchors.fill: parent; hoverEnabled: true
                            enabled: Backend ? !Backend.controlsLocked : true
                            onClicked: palette.open()
                        }
                    }

                    // Botão Limpar (Ejetar)
                    Rectangle {
                        width: 24; height: 24; radius: 3; color: Theme.deskBase; opacity: mouseClear.containsMouse ? 0.8 : 0.3
                        visible: slotName !== ""
                        Text { 
                            anchors.centerIn: parent; text: "×"; 
                            color: mouseClear.containsMouse ? Theme.nextUp : Theme.deskText; 
                            font.pixelSize: 18; font.bold: true 
                        }
                        MouseArea {
                            id: mouseClear
                            anchors.fill: parent; hoverEnabled: true
                            enabled: Backend ? !Backend.controlsLocked : true
                            onClicked: cartridgeTabRoot.clearRequested(slotIndex)
                        }
                    }
                }
                
                // Centro: Play ou Vazio
                Item {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    
                    ColumnLayout {
                        anchors.centerIn: parent; spacing: 2
                        
                        // Ícones removidos para visual limpo
                        
                        Text {
                            text: slotName || "Vazio"
                            color: (Backend && Backend.cartridgeActiveIndex === slotIndex) ? "white" : (slotName ? Theme.deskText : Theme.deskTextDim)
                            font.pixelSize: 11; font.bold: slotName !== ""
                            font.family: "Outfit"
                            elide: Text.ElideMiddle; maximumLineCount: 2
                            Layout.preferredWidth: slotRoot.width - 20
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                        }
                    }
                }
            }
            


            // Paleta de Cores (Estilo Office)
            ColorPalettePopup {
                id: palette
                onColorSelected: (c) => Backend.setSlotColor(slotIndex, c)
            }
        }
        }
    }
    
    // Context Menu
    Menu {
        id: contextMenu
        property int slotIdx: 0
        MenuItem { text: "📂 Carregar..."; onTriggered: cartridgeTabRoot.loadRequested(contextMenu.slotIdx) }
        MenuItem { text: "🗑️ Limpar"; onTriggered: cartridgeTabRoot.clearRequested(contextMenu.slotIdx) }
    }
    
    // Helper to update specific slot
    function updateSlot(index, name) {
        if (index >= 0 && index < localSlotsModel.count) {
            localSlotsModel.setProperty(index, "slotName", name)
        }
    }
}
