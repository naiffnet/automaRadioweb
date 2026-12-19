import QtQuick
import QtQuick.Layouts
import ".."

Row {
    id: ratingBar
    property int rating: 0
    property bool interactive: true
    property bool dynamicFolderMode: false
    property real starSize: 16
    property color activeColor: Theme.nextUp
    property color inactiveColor: Theme.deskTextDim
    
    signal ratingSelected(int value)
    
    spacing: 2
    visible: !dynamicFolderMode
    
    Repeater {
        model: 5
        Text {
            property bool isHighlighted: (interactive && mouseArea.containsMouse) ? (index < mouseArea.currentHoverIndex + 1) : (index < rating)
            
            text: "★"
            font.pixelSize: starSize
            color: isHighlighted ? activeColor : inactiveColor
            opacity: isHighlighted ? 1.0 : 0.3
            
            Behavior on color { ColorAnimation { duration: 150 } }
            Behavior on opacity { NumberAnimation { duration: 150 } }
            
            MouseArea {
                id: mouseArea
                anchors.fill: parent
                hoverEnabled: interactive
                property int currentHoverIndex: -1
                
                onEntered: if(interactive) currentHoverIndex = index
                onExited: if(interactive) currentHoverIndex = -1
                onClicked: {
                    if(interactive) {
                        ratingBar.ratingSelected(index + 1)
                    }
                }
            }
        }
    }
}
