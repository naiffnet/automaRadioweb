import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."
import "../.."

ColumnLayout {
    id: root
    spacing: 12
    Layout.fillWidth: true

    property string title: "Configurações de Voz"
    property string voiceValue: "locutor1"
    property real speedValue: 0.0
    property real pitchValue: 1.0
    property real noiseScaleValue: 0.9  // Expressividade (0-1)
    property real noiseWValue: 1.0       // Ritmo (0-1)
    property string accentColor: Theme.info
    property var voicesModel: []

    signal voiceChanged(string voice)
    signal speedChanged(real speed)
    signal pitchChanged(real pitch)
    signal noiseScaleChanged(real noiseScale)
    signal noiseWChanged(real noiseW)
    signal testClicked(string voice, real speed, real pitch)

    RowLayout {
        Layout.fillWidth: true
        spacing: 15
        ColumnLayout {
            Layout.preferredWidth: 150
            spacing: 2
            Text { 
                text: root.title
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.bold: true 
            }
            Text { 
                text: "Persona e tom de leitura."
                color: Theme.deskTextDim
                font.pixelSize: 11 
            }
        }
        ComboBox {
            id: voiceCombo
            Layout.fillWidth: true
            Layout.preferredHeight: 28
            model: root.voicesModel
            textRole: "name"
            currentIndex: {
                for(var i=0; i<model.length; i++) {
                    var item = model[i];
                    // Se for um QObject (do Python), acessamos via propriedades
                    var id = item.id !== undefined ? item.id : item["id"];
                    if(id === voiceValue) return i;
                }
                return 0;
            }
            onActivated: {
                var item = model[currentIndex];
                var id = item.id !== undefined ? item.id : item["id"];
                root.voiceChanged(id);
            }
            
            delegate: ItemDelegate {
                width: voiceCombo.width
                contentItem: Text { 
                    text: modelData.name !== undefined ? modelData.name : modelData["name"]
                    color: Theme.deskText
                    font.pixelSize: 11
                    verticalAlignment: Text.AlignVCenter 
                }
                background: Rectangle { 
                    color: highlighted ? Theme.deskHover : "transparent" 
                }
            }
            background: Rectangle { 
                color: Theme.deskBase
                border.color: Theme.deskBorder
                radius: 4 
            }
            contentItem: Text { 
                text: voiceCombo.displayText
                color: Theme.deskText
                font.pixelSize: 11
                verticalAlignment: Text.AlignVCenter
                leftPadding: 10 
            }
            popup: Popup {
                y: voiceCombo.height
                width: voiceCombo.width
                implicitHeight: contentItem.implicitHeight
                padding: 1
                contentItem: ListView {
                    clip: true
                    implicitHeight: contentHeight
                    model: voiceCombo.popup.visible ? voiceCombo.delegateModel : null
                    currentIndex: voiceCombo.highlightedIndex
                    ScrollIndicator.vertical: ScrollIndicator { }
                }
                background: Rectangle { 
                    color: Theme.deskBase
                    border.color: Theme.deskBorder
                    radius: 4 
                }
            }
        }

        // Botão de Teste
        Rectangle {
            Layout.preferredWidth: 60
            Layout.preferredHeight: 28
            radius: 4
            color: Theme.deskHover
            border.color: Theme.deskBorder
            
            Text {
                anchors.centerIn: parent
                text: "TESTE"
                color: Theme.deskText
                font.pixelSize: 11
                font.bold: true
            }
            
            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                onEntered: parent.color = Qt.lighter(Theme.deskHover, 1.2)
                onExited: parent.color = Theme.deskHover
                onClicked: {
                    var item = voiceCombo.model[voiceCombo.currentIndex];
                    var id = item.id !== undefined ? item.id : item["id"];
                    root.testClicked(id, speedValue, pitchValue);
                }
            }
        }
    }

    // SLIDER DE TOM (PITCH)
    RowLayout {
        Layout.fillWidth: true
        spacing: 15
        ColumnLayout {
            Layout.preferredWidth: 150
            spacing: 2
            Text { 
                text: "Tom (Grave / Agudo)"
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.bold: true 
            }
            Text { 
                text: "Identidade vocal."
                color: Theme.deskTextDim
                font.pixelSize: 11 
            }
        }
        Slider { 
            id: pitchSld
            Layout.fillWidth: true
            from: 0.8
            to: 1.2
            stepSize: 0.05
            value: pitchValue
            onMoved: root.pitchChanged(value)
            background: Rectangle { 
                height: 4
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.deskBase
                radius: 2
                Rectangle { 
                    height: parent.height
                    width: pitchSld.visualPosition * parent.width
                    color: Theme.deskText
                    radius: 2 
                } 
            }
            handle: Rectangle { 
                x: pitchSld.leftPadding + pitchSld.visualPosition * (pitchSld.availableWidth - width)
                y: pitchSld.topPadding + pitchSld.availableHeight / 2 - height / 2
                width: 10
                height: 10
                radius: 5
                color: Theme.deskText 
            }
        }
        Text { 
            text: pitchValue < 1.0 ? "Grave" : (pitchValue > 1.0 ? "Agudo" : "Natural")
            color: Theme.deskText
            font.pixelSize: 11
            font.bold: true
            Layout.preferredWidth: 50
            horizontalAlignment: Text.AlignRight 
        }
    }

    // SLIDER DE VELOCIDADE (SPEED)
    RowLayout {
        Layout.fillWidth: true
        spacing: 15
        ColumnLayout {
            Layout.preferredWidth: 150
            spacing: 2
            Text { 
                text: "Velocidade / Compasso"
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.bold: true 
            }
            Text { 
                text: speedValue === 0 ? "Usando ajuste global" : "Ajuste individual do módulo."
                color: Theme.deskTextDim
                font.pixelSize: 11 
            }
        }
        Slider { 
            id: speedSld
            Layout.fillWidth: true
            from: 0.0
            to: 2.0
            stepSize: 0.1
            value: speedValue
            onMoved: root.speedChanged(value)
            background: Rectangle { 
                height: 4
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.deskBase
                radius: 2
                Rectangle { 
                    height: parent.height
                    width: speedSld.visualPosition * parent.width
                    color: root.accentColor
                    radius: 2 
                } 
            }
            handle: Rectangle { 
                x: speedSld.leftPadding + speedSld.visualPosition * (speedSld.availableWidth - width)
                y: speedSld.topPadding + speedSld.availableHeight / 2 - height / 2
                width: 10
                height: 10
                radius: 5
                color: Theme.deskText 
            }
        }
        Text { 
            text: speedValue === 0 ? "Global" : speedValue.toFixed(1) + "x"
            color: root.accentColor
            font.pixelSize: 11
            font.bold: true
            Layout.preferredWidth: 40
            horizontalAlignment: Text.AlignRight 
        }
    }

    // SLIDER DE EXPRESSIVIDADE (NOISE SCALE)
    RowLayout {
        Layout.fillWidth: true
        spacing: 15
        ColumnLayout {
            Layout.preferredWidth: 150
            spacing: 2
            Text { 
                text: "Expressividade"
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.bold: true 
            }
            Text { 
                text: "Variabilidade tonal da voz."
                color: Theme.deskTextDim
                font.pixelSize: 11 
            }
        }
        Slider { 
            id: noiseScaleSld
            Layout.fillWidth: true
            from: 0.3
            to: 1.0
            stepSize: 0.05
            value: noiseScaleValue
            onMoved: root.noiseScaleChanged(value)
            background: Rectangle { 
                height: 4
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.deskBase
                radius: 2
                Rectangle { 
                    height: parent.height
                    width: noiseScaleSld.visualPosition * parent.width
                    color: Theme.info
                    radius: 2 
                } 
            }
            handle: Rectangle { 
                x: noiseScaleSld.leftPadding + noiseScaleSld.visualPosition * (noiseScaleSld.availableWidth - width)
                y: noiseScaleSld.topPadding + noiseScaleSld.availableHeight / 2 - height / 2
                width: 10
                height: 10
                radius: 5
                color: Theme.deskText 
            }
        }
        Text { 
            text: noiseScaleValue < 0.5 ? "Robótico" : (noiseScaleValue > 0.8 ? "Natural" : "Balanceado")
            color: Theme.info
            font.pixelSize: 11
            font.bold: true
            Layout.preferredWidth: 60
            horizontalAlignment: Text.AlignRight 
        }
    }

    // SLIDER DE RITMO (NOISE W)
    RowLayout {
        Layout.fillWidth: true
        spacing: 15
        ColumnLayout {
            Layout.preferredWidth: 150
            spacing: 2
            Text { 
                text: "Ritmo / Fluência"
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.bold: true 
            }
            Text { 
                text: "Variação de prosódia."
                color: Theme.deskTextDim
                font.pixelSize: 11 
            }
        }
        Slider { 
            id: noiseWSld
            Layout.fillWidth: true
            from: 0.3
            to: 1.0
            stepSize: 0.05
            value: noiseWValue
            onMoved: root.noiseWChanged(value)
            background: Rectangle { 
                height: 4
                width: parent.width
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.deskBase
                radius: 2
                Rectangle { 
                    height: parent.height
                    width: noiseWSld.visualPosition * parent.width
                    color: Theme.accentGreen
                    radius: 2 
                } 
            }
            handle: Rectangle { 
                x: noiseWSld.leftPadding + noiseWSld.visualPosition * (noiseWSld.availableWidth - width)
                y: noiseWSld.topPadding + noiseWSld.availableHeight / 2 - height / 2
                width: 10
                height: 10
                radius: 5
                color: Theme.deskText 
            }
        }
        Text { 
            text: noiseWValue < 0.5 ? "Monótono" : (noiseWValue > 0.8 ? "Fluente" : "Moderado")
            color: Theme.accentGreen
            font.pixelSize: 11
            font.bold: true
            Layout.preferredWidth: 60
            horizontalAlignment: Text.AlignRight 
        }
    }
}
