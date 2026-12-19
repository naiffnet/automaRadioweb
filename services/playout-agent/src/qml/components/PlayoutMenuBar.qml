/*
═══════════════════════════════════════════════════════════════════════════════
                           MENU BAR - Menu Principal
═══════════════════════════════════════════════════════════════════════════════
Padrão visual "mesa de estúdio" (o mesmo da Biblioteca): grafite, azul nextUp
no destaque, fonte 12px, sem emojis. Cada ação aparece em UM único menu:

  Arquivo       Abrir pasta · Sair
  Playlist      Salvar · Carregar · Configurar playlist
  Inserir       Música · Comercial · Notícias IA · Previsão · Mensagem de ouvinte
  Agenda        Configurar eventos
  Ferramentas   Áudio e processamento · Saídas e streaming · Explorador de arquivos
  Perfil        Cadastro da rádio
  Configurações Geral · Rádio IA · Notícias
  Ajuda         Sobre
*/

import QtQuick
import QtQuick.Controls.Basic
import ".."

MenuBar {
    id: mainMenuBar

    // ── Sinais (API usada pelo main.qml; mantida) ──
    signal openFolder()
    signal savePlaylist()
    signal loadPlaylist()
    signal toggleTheme()
    signal openAudioSettings()
    signal showAbout()
    signal openGeneralSettings()
    signal openOutputsSettings()
    signal openExplorerSettings()
    signal openAISettings()
    signal openNewsSettings()
    signal openEventsSettings()
    signal openPlaylistSettings()
    signal exitRequested()
    signal openProfileRequested()
    signal openImagingRules()
    signal openVoiceComposition()
    signal openAudioRouting()

    // ── Tokens do padrão ──
    readonly property color barBg: Theme.deskBase
    readonly property color menuBg: Theme.deskPanelDark
    readonly property color hoverBg: Theme.deskHover
    readonly property int fontPx: 12

    background: Rectangle {
        color: barBg
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.deskBorder }
    }

    delegate: MenuBarItem {
        id: barItem
        horizontalPadding: 12
        contentItem: Text {
            text: barItem.text
            font.pixelSize: mainMenuBar.fontPx
            font.bold: barItem.highlighted
            color: barItem.highlighted ? "#FFFFFF" : Theme.deskText
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            implicitHeight: 32
            color: barItem.highlighted ? mainMenuBar.hoverBg : "transparent"
            Rectangle {   // sublinhado 2px, como as abas do painel
                anchors.bottom: parent.bottom; width: parent.width; height: 2
                color: Theme.nextUp; visible: barItem.highlighted
            }
        }
    }

    // ── Componentes únicos de estilo ──
    component DeskMenu: Menu {
        id: dm
        property int menuWidth: 220
        topPadding: 4; bottomPadding: 4
        background: Rectangle {
            implicitWidth: dm.menuWidth
            color: mainMenuBar.menuBg
            border.color: Theme.deskBorder
            radius: 3
        }
    }

    component DeskItem: MenuItem {
        id: di
        implicitHeight: 28
        contentItem: Text {
            text: di.text
            font.pixelSize: mainMenuBar.fontPx
            color: !di.enabled ? Theme.deskTextDim : (di.highlighted ? "#FFFFFF" : Theme.deskText)
            leftPadding: 12
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            anchors.fill: parent; anchors.leftMargin: 4; anchors.rightMargin: 4
            radius: 3
            color: di.highlighted ? Theme.nextUp : "transparent"
        }
    }

    component DeskSeparator: MenuSeparator {
        topPadding: 3; bottomPadding: 3
        contentItem: Rectangle { implicitWidth: 200; implicitHeight: 1; color: Theme.deskBorder }
    }

    // ── Menus ──
    DeskMenu {
        title: "Arquivo"
        menuWidth: 180
        DeskItem { text: "Abrir pasta…"; onTriggered: mainMenuBar.openFolder() }
        DeskSeparator {}
        DeskItem { text: "Sair"; onTriggered: mainMenuBar.exitRequested() }
    }

    DeskMenu {
        title: "Playlist"
        DeskItem { text: "Salvar playlist"; onTriggered: mainMenuBar.savePlaylist() }
        DeskItem { text: "Carregar playlist"; onTriggered: mainMenuBar.loadPlaylist() }
        DeskSeparator {}
        DeskItem { text: "Configurar playlist…"; onTriggered: mainMenuBar.openPlaylistSettings() }
    }

    DeskMenu {
        title: "Inserir"
        DeskItem { text: "Música…"; onTriggered: if (Backend) Backend.openInsertFileDialog("musica", Backend.currentIndex + 1) }
        DeskItem { text: "Comercial…"; onTriggered: if (Backend) Backend.openInsertFileDialog("comercial", Backend.currentIndex + 1) }
        DeskSeparator {}
        DeskItem { text: "Notícias (voz IA)"; onTriggered: if (Backend) Backend.addAiTask("news", "manual", Backend.currentIndex + 1) }
        DeskItem { text: "Previsão do tempo"; onTriggered: if (Backend) Backend.addAiTask("weather", "manual", Backend.currentIndex + 1) }
        DeskItem { text: "Hora certa"; onTriggered: if (Backend) Backend.addAiTask("timecheck", "manual", Backend.currentIndex + 1) }
        DeskItem { text: "Mensagem de ouvinte"; onTriggered: if (Backend) Backend.addAiTask("whatsapp", "manual", Backend.currentIndex + 1) }
    }

    DeskMenu {
        title: "Agenda"
        DeskItem { text: "Configurar eventos…"; onTriggered: mainMenuBar.openEventsSettings() }
    }

    DeskMenu {
        title: "Ferramentas"
        DeskItem { text: "Áudio e processamento…"; onTriggered: mainMenuBar.openAudioSettings() }
        DeskItem { text: "Saídas e streaming…"; onTriggered: mainMenuBar.openOutputsSettings() }
        DeskItem { text: "Explorador de arquivos…"; onTriggered: mainMenuBar.openExplorerSettings() }
        DeskItem { text: "Vinhetas e carimbos…"; onTriggered: mainMenuBar.openImagingRules() }
        DeskItem { text: "Composição da locução (previsão e hora certa)…"; onTriggered: mainMenuBar.openVoiceComposition() }
    }

    DeskMenu {
        title: "Perfil"
        DeskItem { text: "Cadastro da rádio…"; onTriggered: mainMenuBar.openProfileRequested() }
    }

    DeskMenu {
        title: "Configurações"
        DeskItem { text: "Geral…"; onTriggered: mainMenuBar.openGeneralSettings() }
        DeskItem { text: "Entradas e saídas de áudio…"; onTriggered: mainMenuBar.openAudioRouting() }
        DeskItem { text: "Rádio IA e vozes…"; onTriggered: mainMenuBar.openAISettings() }
        DeskItem { text: "Notícias…"; onTriggered: mainMenuBar.openNewsSettings() }
    }

    DeskMenu {
        title: "Ajuda"
        menuWidth: 160
        DeskItem { text: "Sobre o MediaPlayout"; onTriggered: mainMenuBar.showAbout() }
    }
}
