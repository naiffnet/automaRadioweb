using System;

namespace Eldoradio.Helpers
{
    /// <summary>
    /// Utilitários para formatação de tempo em diferentes formatos.
    /// </summary>
    public static class TimeFormatter
    {
        /// <summary>
        /// Formata segundos em "MM:SS" ou "HH:MM:SS" se houver horas.
        /// </summary>
        public static string Format(double seconds)
        {
            if (double.IsNaN(seconds) || double.IsInfinity(seconds) || seconds < 0)
                return "00:00";

            TimeSpan time = TimeSpan.FromSeconds(seconds);
            return time.Hours > 0
                ? $"{time.Hours:00}:{time.Minutes:00}:{time.Seconds:00}"
                : $"{time.Minutes:00}:{time.Seconds:00}";
        }

        /// <summary>
        /// Formata um TimeSpan em "MM:SS" ou "HH:MM:SS" se houver horas.
        /// </summary>
        public static string Format(TimeSpan time)
        {
            return time.Hours > 0
                ? $"{time.Hours:00}:{time.Minutes:00}:{time.Seconds:00}"
                : $"{time.Minutes:00}:{time.Seconds:00}";
        }

        /// <summary>
        /// Formata sempre como "HH:MM:SS" (para exibição de relógio).
        /// </summary>
        public static string FormatFull(double seconds)
        {
            if (double.IsNaN(seconds) || double.IsInfinity(seconds) || seconds < 0)
                return "00:00:00";

            TimeSpan time = TimeSpan.FromSeconds(seconds);
            return $"{(int)time.TotalHours:00}:{time.Minutes:00}:{time.Seconds:00}";
        }

        /// <summary>
        /// Formata posição atual / duração total: "01:23 / 04:56"
        /// </summary>
        public static string FormatProgress(double currentSeconds, double totalSeconds)
        {
            return $"{Format(currentSeconds)} / {Format(totalSeconds)}";
        }

        /// <summary>
        /// Formata uma duração de forma compacta para listas: "3:45" ou "1:02:30"
        /// </summary>
        public static string FormatCompact(double seconds)
        {
            if (double.IsNaN(seconds) || double.IsInfinity(seconds) || seconds < 0)
                return "0:00";

            TimeSpan time = TimeSpan.FromSeconds(seconds);
            return time.Hours > 0
                ? $"{(int)time.TotalHours}:{time.Minutes:00}:{time.Seconds:00}"
                : $"{time.Minutes}:{time.Seconds:00}";
        }

        /// <summary>
        /// Formata duração total de playlist: "2h 15m" ou "45m 30s"
        /// </summary>
        public static string FormatPlaylistDuration(double totalSeconds)
        {
            if (totalSeconds <= 0)
                return "0m";

            TimeSpan time = TimeSpan.FromSeconds(totalSeconds);

            if (time.TotalHours >= 1)
                return $"{(int)time.TotalHours}h {time.Minutes:00}m";
            else if (time.TotalMinutes >= 1)
                return $"{(int)time.TotalMinutes}m {time.Seconds:00}s";
            else
                return $"{time.Seconds}s";
        }
    }
}
