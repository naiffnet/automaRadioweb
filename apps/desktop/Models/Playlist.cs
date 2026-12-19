using System;
using System.Collections.Generic;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa uma playlist com uma lista ordenada de itens de mídia.
    /// Mapeia para a tabela playlists do SQLite.
    /// </summary>
    public class Playlist
    {
        public int Id { get; set; }
        
        // Metadados da playlist
        public string? Name { get; set; }
        public string? Description { get; set; }
        public string? PlaylistType { get; set; }
        
        // Itens
        public List<MediaItem> Items { get; set; } = new List<MediaItem>();
        
        // Informações de controle
        public DateTime DateCreated { get; set; } = DateTime.Now;
        public DateTime LastModified { get; set; } = DateTime.Now;
        public bool IsFavorite { get; set; } = false;
        public int PlayCount { get; set; } = 0;
        public int SortOrder { get; set; } = 0;
    }
}