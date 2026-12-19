import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import ".."

Popup {
    id: ratingPopup
    width: 250
    height: 120
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    property string trackPath: ""
    property int currentRating: 0
    property bool confirmedChange: false
    
    background: Rectangle {
        color: Theme.deskBase
        radius: 4
        border.color: Theme.nextUp
        border.width: 1
        
        // Glow sutil
        layer.enabled: true
        layer.effect: ShaderEffect {
            // Placeholder simplificado para sombra/glow
        }
    }
    
    StackLayout {
        id: contentStack
        anchors.centerIn: parent
        width: parent.width - 30
        currentIndex: ratingPopup.confirmedChange ? 1 : 0
        
        // Passo 1: Confirmação
        Column {
            spacing: 15
            width: parent.width
            
            Text {
                width: parent.width
                text: "Alterar qualificação?"
                color: "white"
                font.bold: true
                font.pixelSize: 16
                horizontalAlignment: Text.AlignHCenter
            }
            
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 20
                
                Button {
                    text: "Sim"
                    onClicked: ratingPopup.confirmedChange = true
                    flat: true
                    height: 32
                    contentItem: Text {
                        text: parent.text
                        color: Theme.nextUp
                        font.bold: true
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                }
                Button {
                    text: "Cancelar"
                    onClicked: ratingPopup.close()
                    flat: true
                    height: 32
                    contentItem: Text {
                        text: parent.text
                        color: Theme.deskTextDim
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }
        
        // Passo 2: Nova Seleção
        Column {
            spacing: 15
            width: parent.width
            
            Text {
                width: parent.width
                text: "Escolha a nova nota:"
                color: Theme.deskTextDim
                font.pixelSize: 13
                horizontalAlignment: Text.AlignHCenter
            }
            
            RatingBar {
                id: popupRatingBar
                anchors.horizontalCenter: parent.horizontalCenter
                starSize: 28
                interactive: true
                rating: ratingPopup.currentRating
                onRatingSelected: (val) => {
                    if(Backend) Backend.setRating(ratingPopup.trackPath, val)
                    ratingPopup.close()
                }
            }
        }
    }
    
    onOpened: {
        confirmedChange = false
    }
    
    function show(path, rating) {
        trackPath = path
        currentRating = rating
        if (rating === 0) {
            // Se não tem nota, pula direto para a seleção
            confirmedChange = true
        } else {
            confirmedChange = false
        }
        open()
    }
}
