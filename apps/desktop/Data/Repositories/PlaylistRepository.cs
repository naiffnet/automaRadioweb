using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para operações CRUD de playlists e seus itens.
    /// </summary>
    public class PlaylistRepository
    {
        private readonly DatabaseService db;

        public PlaylistRepository(DatabaseService db) => this.db = db;

        // ===== PLAYLISTS =====

        public async Task<int> InsertAsync(Playlist playlist)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<int>(
                @"INSERT INTO playlists (name, description, playlist_type, is_favorite, sort_order)
                  VALUES (@Name, @Description, @PlaylistType, @IsFavorite, @SortOrder);
                  SELECT last_insert_rowid();",
                new { playlist.Name, playlist.Description, playlist.PlaylistType, 
                      IsFavorite = playlist.IsFavorite ? 1 : 0, SortOrder = 0 });
        }

        public async Task<List<Playlist>> GetAllAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<Playlist>(
                "SELECT * FROM playlists ORDER BY sort_order, name");
            return results.AsList();
        }

        public async Task<Playlist?> GetByIdAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.QueryFirstOrDefaultAsync<Playlist>(
                "SELECT * FROM playlists WHERE id = @id", new { id });
        }

        /// <summary>
        /// Carrega uma playlist com todos os seus itens de mídia.
        /// </summary>
        public async Task<Playlist?> GetWithItemsAsync(int playlistId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();

            var playlist = await conn.QueryFirstOrDefaultAsync<Playlist>(
                "SELECT * FROM playlists WHERE id = @playlistId", new { playlistId });

            if (playlist == null) return null;

            var items = await conn.QueryAsync<MediaItem>(
                @"SELECT mi.* FROM media_items mi
                  INNER JOIN playlist_items pi ON mi.id = pi.media_item_id
                  WHERE pi.playlist_id = @playlistId
                  ORDER BY pi.sort_order",
                new { playlistId });

            playlist.Items = items.AsList();
            return playlist;
        }

        public async Task UpdateAsync(Playlist playlist)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE playlists SET 
                    name = @Name, description = @Description, playlist_type = @PlaylistType,
                    last_modified = datetime('now','localtime'),
                    is_favorite = @IsFavorite, play_count = @PlayCount
                  WHERE id = @Id",
                new { playlist.Name, playlist.Description, playlist.PlaylistType,
                      IsFavorite = playlist.IsFavorite ? 1 : 0, playlist.PlayCount, playlist.Id });
        }

        public async Task DeleteAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync("DELETE FROM playlists WHERE id = @id", new { id });
        }

        // ===== PLAYLIST ITEMS =====

        public async Task AddItemAsync(int playlistId, int mediaItemId, int sortOrder)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"INSERT INTO playlist_items (playlist_id, media_item_id, sort_order)
                  VALUES (@playlistId, @mediaItemId, @sortOrder)",
                new { playlistId, mediaItemId, sortOrder });

            // Atualiza last_modified da playlist
            await conn.ExecuteAsync(
                "UPDATE playlists SET last_modified = datetime('now','localtime') WHERE id = @playlistId",
                new { playlistId });
        }

        public async Task RemoveItemAsync(int playlistItemId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                "DELETE FROM playlist_items WHERE id = @playlistItemId",
                new { playlistItemId });
        }

        public async Task RemoveMediaFromPlaylistAsync(int playlistId, int mediaItemId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                "DELETE FROM playlist_items WHERE playlist_id = @playlistId AND media_item_id = @mediaItemId",
                new { playlistId, mediaItemId });
        }

        /// <summary>
        /// Reordena os itens de uma playlist com base na nova lista ordenada de IDs de media_items.
        /// </summary>
        public async Task ReorderItemsAsync(int playlistId, List<int> orderedMediaItemIds)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            using var transaction = conn.BeginTransaction();

            for (int i = 0; i < orderedMediaItemIds.Count; i++)
            {
                await conn.ExecuteAsync(
                    @"UPDATE playlist_items SET sort_order = @sortOrder
                      WHERE playlist_id = @playlistId AND media_item_id = @mediaItemId",
                    new { sortOrder = i, playlistId, mediaItemId = orderedMediaItemIds[i] },
                    transaction);
            }

            transaction.Commit();
        }

        /// <summary>
        /// Retorna o próximo sort_order disponível para a playlist.
        /// </summary>
        public async Task<int> GetNextSortOrderAsync(int playlistId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var maxOrder = await conn.ExecuteScalarAsync<int?>(
                "SELECT MAX(sort_order) FROM playlist_items WHERE playlist_id = @playlistId",
                new { playlistId });
            return (maxOrder ?? -1) + 1;
        }

        /// <summary>
        /// Retorna a duração total de todos os itens da playlist.
        /// </summary>
        public async Task<double> GetTotalDurationAsync(int playlistId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<double>(
                @"SELECT COALESCE(SUM(mi.duration), 0) FROM media_items mi
                  INNER JOIN playlist_items pi ON mi.id = pi.media_item_id
                  WHERE pi.playlist_id = @playlistId",
                new { playlistId });
        }
    }
}
