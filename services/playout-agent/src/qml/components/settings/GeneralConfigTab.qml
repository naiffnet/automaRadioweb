import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

import ".."
import "../.."

Item {
    id: root
    
    property real aiSpeechSpeed: 1.0
    property real aiSpeechPitch: 1.0
    
    property string startupMode: "resume"
    property int startupDelay: 5
    property string defaultPlaylist: ""
    property bool deadAirProtection: true
    
    property var themesList: ["obsidian", "slate", "modern"]
    
    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: generalCol.height + 40
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }

        ColumnLayout {
            id: generalCol
            width: parent.width - 40
            x: 20
            spacing: 20
            
            Text {
                text: "Configurações Gerais"
                color: Theme.deskText
                font.bold: true
                font.pixelSize: 14
            }
            
            // Tema da Interface
            RowLayout {
                Layout.fillWidth: true
                spacing: 20
                
                Text { 
                    text: "Tema da Interface" 
                    color: Theme.deskText 
                    font.pixelSize: 11 
                    Layout.fillWidth: true
                }
                
                RowLayout {
                    spacing: 8
                    Repeater {
                        model: [
                            { key: "obsidian", label: "Obsidian" },
                            { key: "cyber", label: "Cyber" },
                            { key: "nuclear", label: "Nuclear" },
                            { key: "arctic", label: "Arctic ☀️" }
                        ]
                        
                        Rectangle {
                            width: 80; height: 28; radius: 3
                            color: Theme.currentTheme === modelData.key ? Theme.deskHover : Theme.deskPanelDark
                            border.color: Theme.currentTheme === modelData.key ? Theme.nextUp : Theme.deskBorder
                            
                            Text {
                                anchors.centerIn: parent
                                text: modelData.label
                                color: Theme.currentTheme === modelData.key ? Theme.deskText : Theme.deskTextDim
                                font.pixelSize: 12; font.bold: Theme.currentTheme === modelData.key
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                onClicked: {
                                    Theme.setTheme(modelData.key)
                                    if(Backend) Backend.setTheme(modelData.key)
                                }
                            }
                        }
                    }
                }
            }
            
            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }
            

            // STARTUP SETTINGS
            ColumnLayout {
                spacing: 12
                Layout.fillWidth: true
                Text { text: "Inicialização Automática"; color: Theme.deskText; font.pixelSize: 11; font.bold: true }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout { Layout.preferredWidth: 150; spacing: 2; Text { text: "Modo de Início"; color: Theme.deskTextDim; font.bold: true; font.pixelSize: 11 } }
                    ComboBox {
                        id: startupModeCombo
                        Layout.fillWidth: true; Layout.preferredHeight: 36
                        model: ["Retomar Posição", "Reiniciar Playlist", "Playlist Padrão"]
                        property var modeValues: ["resume", "restart", "default"]
                        currentIndex: modeValues.indexOf(root.startupMode)
                        onActivated: root.startupMode = modeValues[currentIndex]
                        
                        delegate: ItemDelegate {
                            width: startupModeCombo.width
                            contentItem: Text { 
                                text: modelData
                                color: Theme.deskText
                                font.pixelSize: 11
                                verticalAlignment: Text.AlignVCenter 
                            }
                            background: Rectangle { color: highlighted ? Theme.deskHover : "transparent" }
                        }
                        background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                        contentItem: Text { 
                            text: startupModeCombo.displayText
                            color: Theme.deskText
                            font.pixelSize: 11
                            verticalAlignment: Text.AlignVCenter
                            leftPadding: 10 
                        }
                        popup: Popup {
                            y: startupModeCombo.height
                            width: startupModeCombo.width
                            implicitHeight: contentItem.implicitHeight
                            padding: 1
                            contentItem: ListView {
                                clip: true
                                implicitHeight: contentHeight
                                model: startupModeCombo.popup.visible ? startupModeCombo.delegateModel : null
                                currentIndex: startupModeCombo.highlightedIndex
                                ScrollIndicator.vertical: ScrollIndicator { }
                            }
                            background: Rectangle { color: Theme.deskBase; border.color: Theme.deskBorder; radius: 4 }
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout { Layout.preferredWidth: 150; spacing: 2; Text { text: "Delay de Início"; color: Theme.deskTextDim; font.bold: true; font.pixelSize: 11 } }
                    Slider {
                        id: startupDelaySlider; Layout.fillWidth: true; from: 0; to: 30; stepSize: 1; value: root.startupDelay
                        onMoved: root.startupDelay = value
                    }
                    Text { text: root.startupDelay + "s"; color: Theme.nextUp; font.bold: true; font.pixelSize: 11 }
                }

                RowLayout {
                    Layout.fillWidth: true; spacing: 8; visible: root.startupMode === "default"
                    ColumnLayout { Layout.preferredWidth: 150; spacing: 2; Text { text: "Playlist Padrão"; color: Theme.deskTextDim; font.bold: true; font.pixelSize: 11 } }
                    Rectangle {
                        Layout.fillWidth: true; height: 36; color: Theme.deskBase; radius: 4; border.color: Theme.deskBorder
                        TextInput {
                            anchors.fill: parent; anchors.margins: 10; text: root.defaultPlaylist; color: Theme.deskText; verticalAlignment: Text.AlignVCenter
                            onTextChanged: root.defaultPlaylist = text
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.deskBorder }

                // DEAD AIR PROTECTION TOGGLE
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15
                    ColumnLayout { 
                        Layout.preferredWidth: 200
                        spacing: 2
                        Text { 
                            text: "Proteção Dead Air (Recuperação)" 
                            color: Theme.deskTextDim
                            font.bold: true; font.pixelSize: 11 
                        }
                        Text { 
                            text: "Pula música se detectar silêncio prolongado."
                            color: Theme.deskTextDim
                            font.pixelSize: 11 
                        }
                    }
                    Item { Layout.fillWidth: true }
                    property bool deadAirProtection: true
                    
                    Switch {
                        id: deadAirSwitch
                        checked: deadAirProtection
                        onToggled: if(Backend) Backend.updateSettings({"deadAirProtection": checked})
                        
                        indicator: Rectangle {
                            implicitWidth: 32; implicitHeight: 18; radius: 9
                            color: deadAirSwitch.checked ? Theme.nextUp : Theme.deskBase
                            Rectangle {
                                x: deadAirSwitch.checked ? 16 : 2; y: 2; width: 14; height: 14; radius: 7; color: Theme.deskText
                            }
                        }
                    }
                }
                
                Text {
                    text: "* Requer 'Stereo Mix' ativo no Windows para monitorar a saída real."
                    color: Theme.deskTextDim; font.pixelSize: 11; font.italic: true
                }
            }


            Item { height: 20 }
        }
    }


}
