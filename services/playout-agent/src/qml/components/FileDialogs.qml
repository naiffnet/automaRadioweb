/*
═══════════════════════════════════════════════════════════════════════════════
                      FILE DIALOGS - Diálogos de Arquivo (Python Edition)
═══════════════════════════════════════════════════════════════════════════════

Este componente atua como uma ponte para os diálogos nativos do Python (PyQt6),
evitando instabilidades do QML no Windows.
*/

import QtQuick
import ".."

Item {
    id: fileDialogs
    
    // Os sinais abaixo agora são emitidos pelo próprio Backend em Python
    // ou processados diretamente por lá, mas mantemos para compatibilidade
    // se algum outro componente QML os ouvir.
    signal filesSelected(var urls)
    signal folderSelected(var url)
    signal slotFileSelected(var url)
    signal playlistSaved(var url)
    signal playlistLoaded(var url)

    property int slotIndex: 0
    
    // ═══════════════════════════════════════════════════════════
    // MÉTODOS PÚBLICOS (Redirecionam para o Backend)
    // ═══════════════════════════════════════════════════════════
    function openAddFiles() { 
        console.log("[QML] FileDialogs: Solicitando abertura de arquivos ao Backend...");
        if (Backend) Backend.openAddFilesDialog();
    }
    
    function openFolder() { 
        console.log("[QML] FileDialogs: Solicitando abertura de pasta ao Backend...");
        if (Backend) Backend.openFolderDialog();
    }
    
    function openSlotFile() { 
        console.log("[QML] FileDialogs: Solicitando arquivo para slot ao Backend...");
        if (Backend) Backend.openSlotFileDialog(slotIndex);
    }
    
    function openSavePlaylist() { 
        console.log("[QML] FileDialogs: Solicitando salvar playlist ao Backend...");
        if (Backend) Backend.openSavePlaylistDialog();
    }
    
    function openLoadPlaylist() { 
        console.log("[QML] FileDialogs: Solicitando carregar playlist ao Backend...");
        if (Backend) Backend.openLoadPlaylistDialog();
    }
}
