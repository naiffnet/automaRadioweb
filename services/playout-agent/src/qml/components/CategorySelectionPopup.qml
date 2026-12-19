import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import ".."

Popup {
    id: categoryPopup
    width: 320
    height: isEditMode ? 410 : 350
    modal: true
    focus: true
    anchors.centerIn: Overlay.overlay
    
    property string itemPath: ""
    property string itemType: "" // "file" ou "folder"
    property string addMode: ""  // "expand" ou "random" ou ""
    property string displayName: ""
    
    // Propriedades do Modo Edição
    property bool isEditMode: false
    property int itemIndex: -1
    property string selectedCategory: ""

    background: Rectangle {
        color: Theme.deskBase
        radius: 4
        border.color: Theme.nextUp
        border.width: 1
        
        layer.enabled: true
        layer.effect: ShaderEffect {
            // Glow sutil
        }
    }
    
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12
        
        Text {
            text: isEditMode ? "✏️ Editar Categoria" : "🏷️ Categorizar Áudio"
            color: Theme.nextUp
            font.bold: true
            font.pixelSize: 16
            Layout.alignment: Qt.AlignHCenter
        }
        
        Text {
            text: isEditMode ? "Altere a categoria do arquivo selecionado:" : (itemType === "folder" ? "A pasta selecionada é de qual tipo?" : "O arquivo selecionado é de qual tipo?")
            color: Theme.deskTextDim
            font.pixelSize: 12
            Layout.alignment: Qt.AlignHCenter
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            Layout.fillWidth: true
        }

        Text {
            text: categoryPopup.displayName
            color: Theme.deskText
            font.pixelSize: 11
            font.italic: true
            Layout.alignment: Qt.AlignHCenter
            elide: Text.ElideMiddle
            horizontalAlignment: Text.AlignHCenter
            Layout.fillWidth: true
            opacity: 0.8
        }
        
        Rectangle {
            height: 1
            color: Theme.deskBorder
            Layout.fillWidth: true
        }
        
        // Botões de Categoria
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 8
            
            Button {
                id: btnMusica
                Layout.fillWidth: true
                height: 34
                flat: true
                onClicked: {
                    if (isEditMode) selectedCategory = "musica"
                    else selectCategory("musica")
                }
                background: Rectangle {
                    color: btnMusica.hovered ? "#1B5E20" : "#2E7D32"
                    radius: 3
                    border.color: "white"
                    border.width: (isEditMode && selectedCategory === "musica") ? 2 : 0
                }
                contentItem: Text {
                    text: "🎵 MÚSICA"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
            
            Button {
                id: btnVinheta
                Layout.fillWidth: true
                height: 34
                flat: true
                onClicked: {
                    if (isEditMode) selectedCategory = "vinheta"
                    else selectCategory("vinheta")
                }
                background: Rectangle {
                    color: btnVinheta.hovered ? "#880E4F" : "#C2185B"
                    radius: 3
                    border.color: "white"
                    border.width: (isEditMode && selectedCategory === "vinheta") ? 2 : 0
                }
                contentItem: Text {
                    text: "📣 VINHETA"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
            
            Button {
                id: btnCarimbo
                Layout.fillWidth: true
                height: 34
                flat: true
                onClicked: {
                    if (isEditMode) selectedCategory = "carimbo"
                    else selectCategory("carimbo")
                }
                background: Rectangle {
                    color: btnCarimbo.hovered ? "#E65100" : "#F57C00"
                    radius: 3
                    border.color: "white"
                    border.width: (isEditMode && selectedCategory === "carimbo") ? 2 : 0
                }
                contentItem: Text {
                    text: "🔔 CARIMBO"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
            
            Button {
                id: btnMeteo
                Layout.fillWidth: true
                height: 34
                flat: true
                onClicked: {
                    if (isEditMode) selectedCategory = "meteorologista"
                    else selectCategory("meteorologista")
                }
                background: Rectangle {
                    color: btnMeteo.hovered ? "#01579B" : "#0288D1"
                    radius: 3
                    border.color: "white"
                    border.width: (isEditMode && selectedCategory === "meteorologista") ? 2 : 0
                }
                contentItem: Text {
                    text: "🌤️ METEOROLOGISTA"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
            
            Button {
                id: btnOutro
                Layout.fillWidth: true
                height: 34
                flat: true
                onClicked: {
                    if (isEditMode) selectedCategory = "outro"
                    else selectCategory("outro")
                }
                background: Rectangle {
                    color: btnOutro.hovered ? "#424242" : "#616161"
                    radius: 3
                    border.color: "white"
                    border.width: (isEditMode && selectedCategory === "outro") ? 2 : 0
                }
                contentItem: Text {
                    text: "📁 OUTRO"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }

        // Botões de Confirmação (Somente Modo Edição)
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            visible: isEditMode
            Layout.topMargin: 4
            
            Button {
                id: btnConfirmar
                Layout.fillWidth: true
                height: 36
                flat: true
                onClicked: {
                    if (Backend && itemIndex >= 0) {
                        Backend.updateItemCategory(itemIndex, selectedCategory)
                    }
                    close()
                }
                background: Rectangle {
                    color: btnConfirmar.hovered ? Theme.nextUp : Theme.deskHover
                    radius: 3
                    border.color: Theme.nextUp
                    border.width: 1
                }
                contentItem: Text {
                    text: "Confirmar"
                    color: "white"
                    font.bold: true
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
            
            Button {
                id: btnCancelar
                Layout.fillWidth: true
                height: 36
                flat: true
                onClicked: {
                    close()
                }
                background: Rectangle {
                    color: "transparent"
                    radius: 3
                    border.color: Theme.deskBorder
                    border.width: 1
                }
                contentItem: Text {
                    text: "Cancelar"
                    color: Theme.deskTextDim
                    font.pixelSize: 12
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
    }
    
    function show(path, type, mode) {
        isEditMode = false
        itemIndex = -1
        selectedCategory = ""
        itemPath = path
        itemType = type
        addMode = mode
        
        var parts = path.split("/")
        displayName = parts[parts.length - 1] || path
        
        open()
    }

    function showEdit(index, currentCategory, title) {
        isEditMode = true
        itemIndex = index
        selectedCategory = currentCategory
        displayName = title
        itemPath = ""
        itemType = ""
        addMode = ""
        
        open()
    }
    
    function selectCategory(category) {
        if (Backend) {
            Backend.completeAdd(itemPath, category, itemType, addMode)
        }
        close()
    }
}
