import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

import "components"
import "."

ApplicationWindow {
    id: appWindow
    visible: false
    width: 1280
    height: 760
    minimumWidth: 960
    minimumHeight: 620
    title: "MediaPlayout"
    color: Theme.deskBg

    // Controles padrão (Button, TextField, ComboBox, Slider...) sem estilo próprio, inclusive em pop-ups,
    // herdam esta paleta: seguem o tema em vez do branco de fábrica do Qt.
    palette.window: Theme.deskPanel
    palette.windowText: Theme.deskText
    palette.base: Theme.deskBase
    palette.alternateBase: Theme.deskPanelDark
    palette.text: Theme.deskText
    palette.button: Theme.deskButton
    palette.buttonText: Theme.deskText
    palette.brightText: "#FFFFFF"
    palette.highlight: Theme.nextUp
    palette.highlightedText: "#FFFFFF"
    palette.light: Theme.deskHover
    palette.midlight: Theme.deskRaised
    palette.mid: Theme.deskBorder
    palette.dark: Theme.deskBorderStrong
    palette.shadow: Theme.deskBg
    palette.placeholderText: Theme.deskTextDim
    palette.toolTipBase: Theme.deskPanel
    palette.toolTipText: Theme.deskText

    onClosing: function(close) {
        if (Backend) Backend.close()
    }
    
    // Propriedades Globais (Expostas para o Loader)
    property alias globalFileDialogs: globalFileDialogs
    // COMPONENTES DE CARREGAMENTO (INSTANTÂNEOS)
    // ═══════════════════════════════════════════════════════════
    
    // Splash Screen (Sempre no topo)
    SplashScreen {
        id: splashScreen
        logoSource: Backend ? Backend.settings.stationLogo : ""
        stationName: Backend ? Backend.stationName : "MediaPlayout"
        z: 100
    }

    // Loader Síncrono para o Conteúdo Real (Debug)
    Loader {
        id: mainLoader
        anchors.fill: parent
        asynchronous: false
        visible: status === Loader.Ready
        source: "MainContent.qml"
        
        onStatusChanged: {
            console.log("[Main] Loader Status:", status, "(Ready=1, Loading=2, Error=3)")
            if (status === Loader.Ready) {
                console.log("[Main] Conteúdo carregado de forma síncrona.")
                if (item && typeof item.initialize === "function") {
                    item.initialize()
                }
            } else if (status === Loader.Error) {
                // Loader has no errorString(); the QML engine already prints the cause above.
                console.log("[Main] ERRO CRÍTICO: Falha ao carregar", mainLoader.source)
            }
        }
    }

    // Timer final de inicialização (Monitora o progresso real do Backend)
    Timer {
        id: startupTimer
        interval: 100
        repeat: true
        running: true
        onTriggered: {
            if (Backend && Backend.initProgress >= 100) {
                console.log("[Main] Backend pronto. Finalizando splash...")
                running = false
                Backend.handleStartup()
                if (mainLoader.item) mainLoader.item.initialize()
                splashScreen.dismiss()
            }
        }
    }

    Component.onCompleted: {
        console.log("[Main] Componente ROOT completo. Inicializando Backend...")
        // Mostra a janela com a Splash IMEDIATAMENTE
        appWindow.visible = true
        
        // Inicia a inicialização real do Backend (Diferida)
        if (Backend) {
            Backend.initialize()
        }
    }
    
    // Sincronização de Tema Dinâmico (Mantido no Root)
    Binding {
        target: Theme
        property: "currentTheme"
        value: Backend ? Backend.themeName : "obsidian"
    }

    // Atalhos Globais
    Shortcut { 
        sequence: "Space"
        enabled: Backend ? !Backend.controlsLocked : true
        onActivated: Backend.isPlaying ? Backend.pause() : Backend.play() 
    }
    
    // Tela cheia: Alt+Enter. F11 é do cartucho 11 (F1–F12 = cartucheira);
    // com F11 nos dois, o Qt não disparava nenhum dos dois.
    Shortcut {
        sequence: "Alt+Return"
        onActivated: appWindow.visibility = (appWindow.visibility === Window.FullScreen) ? Window.Windowed : Window.FullScreen
    }

    // Atalhos F1-F12 para Cartucheira
    Instantiator {
        model: 12
        delegate: Shortcut {
            sequence: "F" + (model.index + 1)
            enabled: Backend ? !Backend.controlsLocked : true
            onActivated: {
                console.log("[Shortcut] Disparando Slot:", model.index)
                if(Backend) Backend.playSlot(model.index)
            }
        }
    }

    // FileDialogs instanciado no ROOT como ponte para o Backend (v2.0 Fix)
    FileDialogs {
        id: globalFileDialogs
    }
}
