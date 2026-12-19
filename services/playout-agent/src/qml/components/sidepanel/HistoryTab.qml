/*
═══════════════════════════════════════════════════════════════════════════════
                         HISTORY TAB - Histórico de Reprodução
═══════════════════════════════════════════════════════════════════════════════

Aba do painel lateral que exibe o histórico de músicas tocadas.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../.."

Rectangle {
    id: historyTabRoot
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES PÚBLICAS
    // ═══════════════════════════════════════════════════════════
    property var model: null
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal clearRequested()
    
    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA
    // ═══════════════════════════════════════════════════════════
    color: "transparent"
    
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        
        // Header
        Rectangle {
            Layout.fillWidth: true; height: 32; color: Theme.deskPanelDark
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10
                Text {
                    text: (historyTabRoot.model ? historyTabRoot.model.count : 0) + " entradas"
                    color: Theme.deskTextDim; font.pixelSize: 12
                }
                Item { Layout.fillWidth: true }

                Button {
                    text: "Limpar"
                    onClicked: historyTabRoot.clearRequested()
                    background: Rectangle {
                        implicitWidth: 60; implicitHeight: 22; radius: 3
                        color: parent.hovered ? Theme.nextUp : Theme.deskRaised
                    }
                    contentItem: Text {
                        text: parent.text; color: Theme.deskText; font.pixelSize: 11
                        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }
        
        // Lista de histórico
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 1
            model: historyTabRoot.model
            
            ScrollBar.vertical: ScrollBar {
                policy: ScrollBar.AlwaysOn
                width: 8
                active: true
            }
            
            delegate: Rectangle {
                width: ListView.view.width; height: 40
                color: mouseArea.containsMouse ? Theme.deskHover : "transparent"
                
                RowLayout {
                    anchors.fill: parent; anchors.margins: 6; spacing: 10
                    Text {
                        text: time || "--:--:--"
                        color: Theme.deskTextDim; font.pixelSize: 12; font.family: "Consolas"; Layout.preferredWidth: 50
                    }
                    ColumnLayout {
                        spacing: 0
                        Text { text: title || "Sem título"; color: Theme.deskText; font.pixelSize: 11; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                        Text { text: artist || ""; color: Theme.deskTextDim; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }
                MouseArea { id: mouseArea; anchors.fill: parent; hoverEnabled: true }
            }
        }
    }
}
