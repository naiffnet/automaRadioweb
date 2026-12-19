using System;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa um item de mídia (áudio ou vídeo) no sistema.
    /// Mapeia para a tabela media_items do SQLite.
    /// </summary>
    public class MediaItem
    {
        public int Id { get; set; }
        
        // Metadados principais
        public string? Title { get; set; }
        public string? FilePath { get; set; }
        public string? MediaType { get; set; }
        public string? Format { get; set; }
        public string? Artist { get; set; }
        public string? Album { get; set; }
        public string? Genre { get; set; }
        public string? Tags { get; set; }
        public string? ThumbnailPath { get; set; }
        
        // Informações de reprodução
        public double Duration { get; set; }
        public DateTime DateAdded { get; set; } = DateTime.Now;
        public int PlayCount { get; set; } = 0;
        public DateTime? LastPlayed { get; set; }
        public bool IsFavorite { get; set; } = false;
        public int Rating { get; set; } = 0;
    }
}