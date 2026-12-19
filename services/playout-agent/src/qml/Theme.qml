/*
═══════════════════════════════════════════════════════════════════════════════
                         MEDIAPLAYOUT - TEMA CENTRALIZADO
═══════════════════════════════════════════════════════════════════════════════

Este arquivo define todas as cores e estilos da aplicação.
Para usar: import "." e referenciar Theme.xxx

Exemplo:
    Rectangle {
        color: Theme.bg
        Text { color: Theme.text }
    }
*/

pragma Singleton
import QtQuick

QtObject {
    id: theme
    
    // ═══════════════════════════════════════════════════════════
    // CONTROLE DE TEMA
    // ═══════════════════════════════════════════════════════════
    property string currentTheme: "obsidian" // obsidian, cyber, nuclear
    
    readonly property var palettes: {
        "obsidian": {
            "bg": "#000000",
            "surface": "#121212",
            "surfaceLight": "#1e1e1e",
            "surfaceHover": "#2a2a2a",
            "surfaceDark": "#0a0a0a",
            "glass": Qt.rgba(0.07, 0.07, 0.07, 0.7),
            "border": "#222222",
            "borderLight": "#333333",
            "text": "#ffffff",
            "textSecondary": "#aaaaaa",
            "accent": "#cc0000",
            "radius": 8
        },
        "cyber": {
            "bg": "#0a0a00",
            "surface": "#141400",
            "surfaceLight": "#1e1e00",
            "surfaceHover": "#282800",
            "surfaceDark": "#050500",
            "glass": Qt.rgba(0.08, 0.08, 0, 0.6),
            "border": "#333300",
            "borderLight": "#444400",
            "text": "#ffaa00",
            "textSecondary": "#cc8800",
            "accent": "#ff8800",
            "radius": 12
        },
        "nuclear": {
            "bg": "#050a05",
            "surface": "#0a140a",
            "surfaceLight": "#142814",
            "surfaceHover": "#1e3c1e",
            "surfaceDark": "#020502",
            "glass": Qt.rgba(0.04, 0.08, 0.04, 0.7),
            "border": "#1a331a",
            "borderLight": "#2a552a",
            "text": "#ffffff",
            "textSecondary": "#88aa88",
            "accent": "#22cc22",
            "radius": 6
        },
        "arctic": {
            "bg": "#f5f5f5",
            "surface": "#ffffff",
            "surfaceLight": "#fafafa",
            "surfaceHover": "#eeeeee",
            "surfaceDark": "#e8e8e8",
            "glass": Qt.rgba(1, 1, 1, 0.6),
            "border": "#dddddd",
            "borderLight": "#cccccc",
            "text": "#1a1a1a",
            "textSecondary": "#666666",
            "accent": "#aa0000",
            "radius": 10
        }
    }

    readonly property var active: palettes[currentTheme] || palettes["obsidian"]

    // Painéis "desk" (operação, abas, diálogos) por tema. Obsidian = visual aprovado do Pro 2.
    readonly property var deskPalettes: {
        "obsidian": { bg: "#111317", base: "#15181C", panel: "#1E2228", panelDark: "#1A1D22", raised: "#20252C", hover: "#252A31",
                      button: "#22272E", buttonOn: "#2E343D", border: "#2E343D", borderStrong: "#4A515B", text: "#E3E6EA", textDim: "#AEB5BF" },
        "cyber":    { bg: "#0D0C05", base: "#121007", panel: "#1A1808", panelDark: "#16140A", raised: "#1E1B0C", hover: "#2A2610",
                      button: "#201D0B", buttonOn: "#2E2A10", border: "#3A3412", borderStrong: "#5A5020", text: "#FFC966", textDim: "#C9A15A" },
        "nuclear":  { bg: "#070D08", base: "#0A140C", panel: "#102014", panelDark: "#0D1A10", raised: "#162C1A", hover: "#1E3C23",
                      button: "#132617", buttonOn: "#1C3822", border: "#1F3F26", borderStrong: "#2F5F38", text: "#DDF5DF", textDim: "#8FBF95" },
        "arctic":   { bg: "#E9ECEF", base: "#F8F9FA", panel: "#FFFFFF", panelDark: "#F4F6F8", raised: "#EEF1F4", hover: "#E2E7EC",
                      button: "#F1F3F5", buttonOn: "#DDE3EA", border: "#CED4DA", borderStrong: "#ADB5BD", text: "#1C2128", textDim: "#5A6470" }
    }
    readonly property var desk: deskPalettes[currentTheme] || deskPalettes["obsidian"]

    // ═══════════════════════════════════════════════════════════
    // TOKENS DINÂMICOS
    // ═══════════════════════════════════════════════════════════
    readonly property color bg: active.bg
    readonly property color surface: active.surface
    readonly property color surfaceLight: active.surfaceLight
    readonly property color surfaceHover: active.surfaceHover
    readonly property color surfaceDark: active.surfaceDark
    readonly property color glass: active.glass
    
    readonly property color border: active.border
    readonly property color borderLight: active.borderLight
    
    readonly property color text: active.text
    readonly property color textPrimary: active.text
    readonly property color textSecondary: active.textSecondary
    readonly property color textDim: Qt.darker(active.text, 1.4)
    readonly property color textMuted: Qt.darker(active.text, 2.0)
    readonly property color textAccent: active.accent
    
    readonly property color accent: active.accent
    readonly property color primary: active.accent  // Alias for compatibility
    readonly property color accentLight: Qt.lighter(active.accent, 1.2)
    readonly property color accentDark: Qt.darker(active.accent, 1.2)
    readonly property color glow: Qt.rgba(active.accent.r, active.accent.g, active.accent.b, 0.3)
    
    // Semantic Accents (Harmonized)
    readonly property color accentRed: currentTheme === "cyber" ? "#ff0000" : (currentTheme === "nuclear" ? "#ff3333" : "#cc0000")
    readonly property color accentGreen: currentTheme === "cyber" ? "#88aa00" : (currentTheme === "nuclear" ? "#22ff22" : "#22aa22")
    readonly property color accentBlue: currentTheme === "cyber" ? "#00aaaa" : (currentTheme === "nuclear" ? "#00ffff" : "#0066cc")
    readonly property color accentYellow: currentTheme === "cyber" ? "#ffaa00" : (currentTheme === "nuclear" ? "#ffff00" : "#ffcc00")
    
    // Psicologia das Cores (Semantic tokens)
    readonly property color success: "#22aa22"
    readonly property color danger: "#cc0000"
    readonly property color warning: "#ff8800"
    readonly property color info: "#0066cc"
    
    // Status (Elite)
    readonly property color statusPlaying: active.accent
    readonly property color statusNext: "#0066cc"
    readonly property color statusReady: "#666666"    // Cinza neutro premium
    readonly property color statusStopped: "#444444" 
    
    // Playlist Backgrounds (Premium Alpha Blending)
    readonly property color playlistPlaying: currentTheme === "arctic" ? Qt.rgba(active.accent.r, active.accent.g, active.accent.b, 0.08) : Qt.rgba(active.accent.r, active.accent.g, active.accent.b, 0.2)
    readonly property color playlistNext: currentTheme === "arctic" ? "#eef6ff" : Qt.rgba(0, 0.4, 0.8, 0.15)
    readonly property color playlistReady: currentTheme === "arctic" ? "#fafafa" : Qt.rgba(1, 1, 1, 0.03)
    
    // ═══════════════════════════════════════════════════════════
    // ESTADOS DE OPERAÇÃO (fixos, iguais em todos os temas)
    // Vermelho = no ar, azul = próximo, âmbar = aviso, cinza = tocado.
    // ═══════════════════════════════════════════════════════════
    readonly property color onAir: "#C8262D"
    readonly property color onAirRow: "#5A1A20"
    readonly property color nextUp: "#1F4E8C"
    readonly property color nextRow: "#1C3354"
    readonly property color warn: "#F5B85C"
    readonly property color played: "#7D858F"
    readonly property color ledOn: "#2DBE64"
    readonly property color ledOff: "#4A515B"
    readonly property color lcdBg: "#050608"
    readonly property color lcdAmber: "#FFB547"
    readonly property color lcdRed: "#FF7A7E"
    readonly property color lcdBlue: "#7FB2FF"
    readonly property string lcdFont: "Consolas"

    // Painéis da tela de operação: seguem o tema escolhido (deskPalettes)
    readonly property color deskBg: desk.bg
    readonly property color deskBase: desk.base
    readonly property color deskPanel: desk.panel
    readonly property color deskPanelDark: desk.panelDark
    readonly property color deskRaised: desk.raised
    readonly property color deskHover: desk.hover
    readonly property color deskButton: desk.button
    readonly property color deskButtonOn: desk.buttonOn
    readonly property color deskBorder: desk.border
    readonly property color deskBorderStrong: desk.borderStrong
    readonly property color deskText: desk.text
    readonly property color deskTextDim: desk.textDim

    // Cor por tipo de item (cor + texto, nunca só cor)
    function typeColor(kind) {
        var k = String(kind || "").toLowerCase()
        if (k.indexOf("vinheta") >= 0 || k.indexOf("carimbo") >= 0 || k === "jingle") return "#A77BE0"
        if (k.indexOf("comercial") >= 0 || k === "spot") return "#E0964A"
        if (k.indexOf("not") === 0 || k === "news") return "#3FB7C7"
        if (k.indexOf("locu") === 0 || k === "ai_task" || k === "tts" || k === "voice_track") return "#4FB582"
        return "#5B8FD9"
    }

    // ═══════════════════════════════════════════════════════════
    // GEOMETRIA MODERNA
    // ═══════════════════════════════════════════════════════════
    readonly property int radiusSmall: active.radius
    readonly property int radiusMedium: Math.round(active.radius * 1.5)
    readonly property int radiusLarge: active.radius * 2
    readonly property int radiusRound: 50
    
    // ═══════════════════════════════════════════════════════════
    // DIMENSÕES
    // ═══════════════════════════════════════════════════════════
    readonly property int spacingSmall: 6
    readonly property int spacingMedium: 12
    readonly property int spacingLarge: 20
    
    readonly property int fontSmall: 10
    readonly property int fontNormal: 12
    readonly property int fontMedium: 14
    readonly property int fontLarge: 18
    readonly property int fontTitle: 24
    
    readonly property int animFast: 150
    readonly property int animNormal: 250
    readonly property int animSlow: 400
    
    // ═══════════════════════════════════════════════════════════
    // FUNÇÕES
    // ═══════════════════════════════════════════════════════════
    function setTheme(name) {
        if (palettes[name]) {
            currentTheme = name
        }
    }

    function formatImagePath(path) {
        if (!path) return ""
        if (path.startsWith("http") || path.startsWith("file://") || path.startsWith("qrc:/")) {
            return path
        }
        // No Windows, garantir o prefixo file:/// e substituir barras
        var cleanPath = path.toString().replace(/\\/g, "/")
        if (cleanPath.startsWith("/")) return "file://" + cleanPath
        return "file:///" + cleanPath
    }

    // Compatibility for old isDark toggle
    property bool isDarkColor: true
    onIsDarkColorChanged: setTheme(isDarkColor ? "obsidian" : "cyber")
}
