import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import "../../../qml"

Dialog {
    id: root
    property string newsId: ""
    property string newsTitle: ""
    property string newsDescription: ""
    property string newsText: ""
    property real preferredFontSize: 14
    
    title: "Editar Notícia"
    x: (parent.width - width) / 2
    y: (parent.height - height) / 2
    width: Math.min(800, parent.width - 40)
    height: Math.min(650, parent.height - 40)
    modal: true
    
    signal saveRequested(string id, string description, string summary)
    signal fontSizeChanged(real size)

    background: Rectangle { color: Theme.deskPanelDark
            radius: 3; border.color: Theme.deskBorder; border.width: 1 }
    
    header: Rectangle {
        height: 44
            color: Theme.deskHover
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
            Text { text: "✏️"; font.pixelSize: 14 }
            Text { text: root.newsTitle; color: Theme.deskText; font.bold: true; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
        }
    }
    
    contentItem: ColumnLayout {
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Text { text: "A"; color: Theme.deskTextDim; font.pixelSize: 12 }
            Slider {
                id: fontSlider
    Layout.fillWidth: true
            from: 10
            to: 32
            value: root.preferredFontSize
                onValueChanged: root.fontSizeChanged(value)
                background: Rectangle {
                    x: fontSlider.leftPadding; y: fontSlider.topPadding + fontSlider.availableHeight / 2 - height / 2
                    implicitWidth: 200
            implicitHeight: 4
            width: fontSlider.availableWidth
            height: implicitHeight
            radius: 2
            color: Theme.deskBase
                    Rectangle { width: fontSlider.visualPosition * parent.width; height: parent.height; color: Theme.nextUp; radius: 2 }
                }
                handle: Rectangle {
                    x: fontSlider.leftPadding + fontSlider.visualPosition * (fontSlider.availableWidth - width)
                    y: fontSlider.topPadding + fontSlider.availableHeight / 2 - height / 2
                    implicitWidth: 16
            implicitHeight: 16
            radius: 8
            color: fontSlider.pressed ? Qt.lighter(Theme.nextUp, 1.2) : Theme.nextUp; border.color: "white"; border.width: 1
                }
            }
            Text { text: "A"; color: Theme.deskText; font.pixelSize: 18 }
            Text { text: Math.round(root.preferredFontSize) + "px"; color: Theme.deskTextDim; font.pixelSize: 11; Layout.preferredWidth: 30 }
        }
        
        Text { text: "Descrição / Lead (Texto curto):"; color: Theme.deskTextDim; font.pixelSize: 11 }
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 120
            color: Theme.deskBase
            radius: 3; border.color: Theme.deskBorder
            ScrollView {
                anchors.fill: parent; anchors.margins: 10
            // Qt 6.9: the attached ScrollBar.vertical may be null at creation; declare it explicitly.
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                TextArea { id: editDescArea
    text: root.newsDescription; color: Theme.deskText; font.pixelSize: root.preferredFontSize - 1; font.family: "Consolas"; wrapMode: Text.WordWrap; selectByMouse: true; background: Rectangle { color: "transparent" } }
            }
        }

        Text { text: "Conteúdo para leitura (IA):"; color: Theme.deskTextDim; font.pixelSize: 11 }
        Rectangle {
            Layout.fillWidth: true; Layout.fillHeight: true
            color: Theme.deskBase
            radius: 3; border.color: Theme.deskBorder
            ScrollView {
                anchors.fill: parent; anchors.margins: 10
            // Qt 6.9: the attached ScrollBar.vertical may be null at creation; declare it explicitly.
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                TextArea { id: editTextArea
    text: root.newsText; color: Theme.deskText; font.pixelSize: root.preferredFontSize; font.family: "Consolas"; wrapMode: Text.WordWrap; selectByMouse: true; background: Rectangle { color: "transparent" } }
            }
        }
        
        RowLayout {
            spacing: 8
            Text {
                text: "💡"
                font.pixelSize: 12
            }
            Text {
                text: "Alterações são válidas apenas para esta sessão."
                color: Theme.deskTextDim
                font.pixelSize: 11
                font.italic: true
            }
        }
    }
    
    footer: Rectangle {
        height: 50
            color: Theme.deskHover
        RowLayout {
            anchors.fill: parent; anchors.margins: 10
            spacing: 10
            Item { Layout.fillWidth: true }
            Rectangle {
                width: 90
            height: 30
            radius: 3
            color: mouseCancelBtn.containsMouse ? Theme.deskRaised : Theme.deskPanelDark; border.color: Theme.deskBorder
                Text { anchors.centerIn: parent; text: "Cancelar"; color: Theme.deskText; font.pixelSize: 11 }
                MouseArea { id: mouseCancelBtn
    anchors.fill: parent
            hoverEnabled: true
            onClicked: root.close() }
            }
            Rectangle {
                width: 90
            height: 30
            radius: 3
            color: Theme.nextUp
                Text { anchors.centerIn: parent; text: "Salvar"; color: "white"; font.pixelSize: 11; font.bold: true }
                MouseArea { anchors.fill: parent; onClicked: { root.saveRequested(root.newsId, editDescArea.text, editTextArea.text); root.close() } }
            }
        }
    }
}
