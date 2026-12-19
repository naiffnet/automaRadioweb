/*
═══════════════════════════════════════════════════════════════════════════════
                    RESIZE HANDLE - Handle de Redimensionamento
═══════════════════════════════════════════════════════════════════════════════

Componente reutilizável para redimensionar painéis.

Uso:
    ResizeHandle {
        orientation: "horizontal"  // ou "vertical"
        onResize: (delta) => { width += delta }
    }
*/

import QtQuick
import QtQuick.Layouts
import ".."

Rectangle {
    id: handle
    
    // ═══════════════════════════════════════════════════════════
    // PROPRIEDADES PÚBLICAS
    // ═══════════════════════════════════════════════════════════
    property string orientation: "horizontal"  // "horizontal" ou "vertical"
    property int minSize: 200
    property int maxSize: 600
    
    // ═══════════════════════════════════════════════════════════
    // SINAIS
    // ═══════════════════════════════════════════════════════════
    signal requestResize(real delta)
    
    // ═══════════════════════════════════════════════════════════
    // APARÊNCIA
    // ═══════════════════════════════════════════════════════════
    color: resizeArea.containsMouse || resizeArea.pressed ? "#cc0000" : "#333333"
    
    Behavior on color { ColorAnimation { duration: 150 } }
    
    // Dimensões baseadas na orientação
    width: orientation === "horizontal" ? 6 : parent.width
    height: orientation === "vertical" ? 6 : parent.height
    
    // ═══════════════════════════════════════════════════════════
    // INTERAÇÃO
    // ═══════════════════════════════════════════════════════════
    MouseArea {
        id: resizeArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: orientation === "horizontal" ? Qt.SplitHCursor : Qt.SplitVCursor
        
        property real startPos: 0
        
        onPressed: function(mouse) {
            startPos = orientation === "horizontal" 
                ? mouse.x + mapToItem(null, 0, 0).x
                : mouse.y + mapToItem(null, 0, 0).y
        }
        
        onPositionChanged: function(mouse) {
            if (pressed) {
                var currentPos = orientation === "horizontal"
                    ? mouse.x + mapToItem(null, 0, 0).x
                    : mouse.y + mapToItem(null, 0, 0).y
                
                var delta = orientation === "horizontal"
                    ? startPos - currentPos
                    : currentPos - startPos
                
                handle.requestResize(delta)
                startPos = currentPos
            }
        }
    }
}
