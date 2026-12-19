/*
═══════════════════════════════════════════════════════════════════════════════
        CARTRIDGE BAR - Cartucheira Horizontal Fixa (layout Pro 2, UI-5)
═══════════════════════════════════════════════════════════════════════════════
Faixa fixa na parte inferior da tela: abas de página à esquerda + 12 botões
horizontais F1–F12 sempre visíveis com cor própria, barra de progresso ativa
e clique direito para carregar/cor/limpar.
*/

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import ".."

Rectangle {
    id: cartBarRoot
    objectName: "cartridgeBar"

    property var model: null
    property int currentPage: Backend ? Backend.getCartridgePage() : 0
    property bool hookMode: Backend ? Backend.getCartridgeHookMode() : false
    readonly property bool locked: !!(Backend && Backend.controlsLocked)
    readonly property int activeIndex: Backend ? Backend.cartridgeActiveIndex : -1
    readonly property real activeProgress: Backend ? Math.max(0, Math.min(1, Backend.cartridgeProgress || 0)) : 0
    property int activeElapsedMs: 0
    property int activeDurationMs: 0

    function activeSlotInfo() {
        if (activeIndex < 0 || !model) return null
        if (typeof model.get === "function" && activeIndex < model.count) return model.get(activeIndex)
        return null
    }
    function fmtTime(ms) {
        if (!ms || ms < 0) return "0:00"
        var s = Math.floor(ms / 1000)
        return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60)
    }

    Connections {
        target: Backend
        ignoreUnknownSignals: true
        function onOverlayElapsed(ms) { if (cartBarRoot.activeIndex >= 0) cartBarRoot.activeElapsedMs = ms }
        function onOverlayDuration(ms) { if (cartBarRoot.activeIndex >= 0) cartBarRoot.activeDurationMs = ms }
        function onCartridgeActiveIndexChanged(idx) {
            if (idx < 0) {
                cartBarRoot.activeElapsedMs = 0
                cartBarRoot.activeDurationMs = 0
            }
        }
    }

    signal playRequested(int index)
    signal loadRequested(int index)
    signal clearRequested(int index)

    readonly property var defaultPalette: [
        "#6E2B32", "#744A1E", "#695C1F", "#255739", "#1E4C6E", "#4D326B",
        "#6B2E4B", "#5E3C24", "#3E5924", "#24545E", Theme.deskButtonOn, Theme.deskButtonOn
    ]
    readonly property var pageLabels: ["Efeitos", "Vinhetas", "Programa", "Pág. 4", "Pág. 5"]

    implicitHeight: 74
    color: Theme.deskPanel
    border.color: Theme.deskBorder
    border.width: 1
    radius: 4

    RowLayout {
        anchors.fill: parent
        anchors.margins: 4
        spacing: 4

        // ── Abas de Página à esquerda (Efeitos / Vinhetas / Programa) — largura fixa 88 px ──
        ColumnLayout {
            Layout.fillWidth: false
            Layout.preferredWidth: 88
            Layout.minimumWidth: 88
            Layout.maximumWidth: 88
            Layout.fillHeight: true
            spacing: 2

            Repeater {
                model: 3
                delegate: Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 2
                    readonly property bool active: cartBarRoot.currentPage === index
                    color: active ? Theme.nextUp : Theme.deskHover
                    border.color: active ? "#4A80C8" : Theme.deskBorder
                    Text {
                        anchors.centerIn: parent
                        text: cartBarRoot.pageLabels[index]
                        color: active ? "#FFFFFF" : Theme.deskTextDim
                        font.pixelSize: 11
                        font.bold: active
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            cartBarRoot.currentPage = index
                            if (Backend) Backend.setCartridgePage(index)
                        }
                    }
                }
            }
        }

        // ── 12 Botões Horizontais F1–F12 ──────────────────────────────────
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 4

            Repeater {
                model: cartBarRoot.model
                delegate: Rectangle {
                    id: pad
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: 3
                    readonly property bool hasFile: !!(slotName && slotName !== "")
                    readonly property bool isActive: !!(Backend && Backend.cartridgeActiveIndex === slotIndex)
                    readonly property color baseColor: hasFile
                        ? (slotColor && slotColor !== "#cc0000" ? slotColor : cartBarRoot.defaultPalette[slotIndex % 12])
                        : Theme.deskPanel

                    color: isActive ? Qt.lighter(baseColor, 1.25) : (padMouse.containsMouse ? Qt.lighter(baseColor, 1.12) : baseColor)
                    border.color: isActive ? "#FFFFFF" : (hasFile ? Qt.lighter(baseColor, 1.35) : Theme.deskBorder)
                    border.width: isActive ? 2 : 1
                    opacity: cartBarRoot.locked ? 0.5 : 1.0

                    // Barra de progresso durante execução
                    Rectangle {
                        anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                        width: pad.isActive && Backend ? parent.width * Math.max(0, Math.min(1, Backend.cartridgeProgress || 0)) : 0
                        color: "#FFFFFF"
                        opacity: 0.22
                        radius: 2
                    }

                    Column {
                        anchors.centerIn: parent
                        width: parent.width - 8
                        spacing: 2
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: slotKey || ("F" + (slotIndex + 1))
                            color: pad.hasFile ? "#FFFFFF" : Theme.deskTextDim
                            font.pixelSize: 11
                            font.bold: true
                        }
                        Text {
                            width: parent.width
                            horizontalAlignment: Text.AlignHCenter
                            text: pad.hasFile ? slotName : "vazio"
                            color: pad.hasFile ? "#F2F4F8" : "#6B7280"
                            font.pixelSize: 12
                            elide: Text.ElideMiddle
                            maximumLineCount: 2
                            wrapMode: Text.Wrap
                        }
                    }

                    MouseArea {
                        id: padMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        enabled: !cartBarRoot.locked
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        cursorShape: Qt.PointingHandCursor
                        onClicked: (mouse) => {
                            if (mouse.button === Qt.RightButton) {
                                padMenu.slotIdx = slotIndex
                                padMenu.hasFile = pad.hasFile
                                padMenu.popup()
                            } else if (pad.hasFile) {
                                cartBarRoot.playRequested(slotIndex)
                            } else {
                                cartBarRoot.loadRequested(slotIndex)
                            }
                        }
                    }
                }
            }
        }
    }

    Menu {
        id: padMenu
        property int slotIdx: 0
        property bool hasFile: false
        background: Rectangle { implicitWidth: 175; color: Theme.deskPanel; border.color: Theme.deskBorderStrong; radius: 4 }
        delegate: MenuItem {
            id: pmDel
            implicitHeight: 30
            contentItem: Text {
                text: pmDel.text
                color: pmDel.enabled ? "#FFFFFF" : "#7A828C"
                font.pixelSize: 12
                leftPadding: 10
                verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle { color: pmDel.highlighted ? "#2F5C9A" : "transparent"; radius: 2 }
        }
        MenuItem { text: "Carregar áudio…"; onTriggered: cartBarRoot.loadRequested(padMenu.slotIdx) }
        MenuItem { text: "Parar este"; enabled: padMenu.hasFile; onTriggered: if (Backend) Backend.stopSlot(padMenu.slotIdx) }
        MenuItem {
            text: cartBarRoot.hookMode ? "Desativar modo HOOK" : "Ativar modo HOOK"
            onTriggered: {
                cartBarRoot.hookMode = !cartBarRoot.hookMode
                if (Backend) Backend.setCartridgeHookMode(cartBarRoot.hookMode)
            }
        }
        MenuItem { text: "Limpar slot"; enabled: padMenu.hasFile; onTriggered: cartBarRoot.clearRequested(padMenu.slotIdx) }
    }

    // ── Pop-up flutuante de execução ao disparar carimbo/vinheta (não-bloqueante) ──
    Popup {
        id: execPopup
        objectName: "cartridgeExecPopup"
        visible: cartBarRoot.activeIndex >= 0
        modal: false
        focus: false
        closePolicy: Popup.NoAutoClose
        width: 440
        height: 76
        x: Math.round((cartBarRoot.width - width) / 2)
        y: -height - 10
        padding: 10

        readonly property var info: cartBarRoot.activeSlotInfo()

        background: Rectangle {
            color: Theme.deskPanel
            border.color: Theme.onAir
            border.width: 2
            radius: 6
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 6

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    implicitWidth: badgeLbl.implicitWidth + 14
                    implicitHeight: 20
                    radius: 3
                    color: Theme.onAir
                    Text {
                        id: badgeLbl
                        anchors.centerIn: parent
                        text: "NO AR · " + (execPopup.info ? execPopup.info.slotKey : ("F" + (cartBarRoot.activeIndex + 1)))
                        color: "#FFFFFF"
                        font.pixelSize: 11
                        font.bold: true
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: execPopup.info ? (execPopup.info.slotName || "Carimbo") : "Reproduzindo carimbo…"
                    color: "#FFFFFF"
                    font.pixelSize: 13
                    font.bold: true
                    elide: Text.ElideMiddle
                }

                Text {
                    text: cartBarRoot.activeDurationMs > 0
                          ? (cartBarRoot.fmtTime(cartBarRoot.activeElapsedMs) + " / " + cartBarRoot.fmtTime(cartBarRoot.activeDurationMs))
                          : (Math.round(cartBarRoot.activeProgress * 100) + "%")
                    color: Theme.lcdAmber
                    font.family: Theme.lcdFont
                    font.pixelSize: 12
                    font.bold: true
                }

                Rectangle {
                    implicitWidth: 66
                    implicitHeight: 24
                    radius: 3
                    color: stopPadMouse.containsMouse ? "#A82026" : "#7A1F24"
                    border.color: "#E05259"
                    Text { anchors.centerIn: parent; text: "■ PARAR"; color: "#FFFFFF"; font.pixelSize: 11; font.bold: true }
                    MouseArea {
                        id: stopPadMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: if (Backend && cartBarRoot.activeIndex >= 0) Backend.stopSlot(cartBarRoot.activeIndex)
                    }
                }
            }

            // Barra de progresso ao vivo
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 10
                radius: 3
                color: Theme.deskBg
                border.color: Theme.deskBorder
                Rectangle {
                    anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                    anchors.margins: 1
                    width: Math.max(0, (parent.width - 2) * cartBarRoot.activeProgress)
                    radius: 2
                    color: Theme.onAir
                }
            }
        }
    }
}
