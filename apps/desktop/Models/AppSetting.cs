using System;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa uma configuração persistida no banco de dados (chave-valor).
    /// </summary>
    public class AppSetting
    {
        public string Key { get; set; } = string.Empty;
        public string Value { get; set; } = string.Empty;
        public DateTime UpdatedAt { get; set; } = DateTime.Now;
    }

    /// <summary>
    /// Chaves de configuração padrão do aplicativo.
    /// </summary>
    public static class AppSettingKeys
    {
        // Geral
        public const string DefaultMediaDirectory = "general.default_media_directory";
        public const string StartMaximized = "general.start_maximized";
        public const string LastPlaylistId = "general.last_playlist_id";
        public const string Language = "general.language";

        // Áudio
        public const string AudioDevice = "audio.device";
        public const string CrossfadeDuration = "audio.crossfade_duration";
        public const string EnableNormalization = "audio.enable_normalization";
        public const string MasterVolume = "audio.master_volume";

        // Equalizador
        public const string EqualizerEnabled = "equalizer.enabled";
        public const string EqualizerLastPreset = "equalizer.last_preset";

        // Streaming
        public const string StreamingAutoReconnect = "streaming.auto_reconnect";
        public const string StreamingReconnectTimeout = "streaming.reconnect_timeout";
        public const string StreamingAutoConnect = "streaming.auto_connect";

        // Interface
        public const string ShowPlaylistPanel = "ui.show_playlist_panel";
        public const string ShowEventsPanel = "ui.show_events_panel";
        public const string WindowState = "ui.window_state";
    }
}
