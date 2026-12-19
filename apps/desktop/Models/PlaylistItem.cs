using System;

namespace Eldoradio.Models
{
    /// <summary>
    /// Representa a relação entre uma Playlist e um MediaItem.
    /// Permite ordenação e rastreamento de quando o item foi adicionado.
    /// </summary>
    public class PlaylistItem
    {
        public int Id { get; set; }
        public int PlaylistId { get; set; }
        public int MediaItemId { get; set; }
        public int SortOrder { get; set; }
        public DateTime AddedAt { get; set; } = DateTime.Now;

        /// <summary>Propriedade de navegação para o item de mídia associado.</summary>
        public MediaItem? MediaItem { get; set; }
    }
}
