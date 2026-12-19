using System;
using Eldoradio.Models.Enums;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa um marcador na timeline de um arquivo de mídia.
    /// Marcadores podem ser cue points, pontos de fade, loops, etc.
    /// </summary>
    public class MediaMarker
    {
        public Guid Id { get; set; } = Guid.NewGuid();
        public string Name { get; set; } = string.Empty;
        public string Description { get; set; } = string.Empty;
        public double Position { get; set; } // Posição em segundos
        public string Color { get; set; } = "#FF0000"; // Cor do marcador em formato hexadecimal
        public MarkerType Type { get; set; } = MarkerType.CuePoint;
        public bool IsEnabled { get; set; } = true;
    }
}