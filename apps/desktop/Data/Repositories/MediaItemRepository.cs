using System.Collections.Generic;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para operações CRUD de itens de mídia.
    /// </summary>
    public class MediaItemRepository
    {
        private readonly DatabaseService db;

        public MediaItemRepository(DatabaseService db) => this.db = db;

        public async Task<int> InsertAsync(MediaItem item)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<int>(
                @"INSERT INTO media_items (title, file_path, media_type, format, artist, album, genre, tags, thumbnail_path, duration, play_count, is_favorite, rating)
                  VALUES (@Title, @FilePath, @MediaType, @Format, @Artist, @Album, @Genre, @Tags, @ThumbnailPath, @Duration, @PlayCount, @IsFavorite, @Rating);
                  SELECT last_insert_rowid();",
                item);
        }

        public async Task<MediaItem?> GetByIdAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.QueryFirstOrDefaultAsync<MediaItem>(
                "SELECT * FROM media_items WHERE id = @id", new { id });
        }

        public async Task<MediaItem?> GetByPathAsync(string filePath)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.QueryFirstOrDefaultAsync<MediaItem>(
                "SELECT * FROM media_items WHERE file_path = @filePath", new { filePath });
        }

        public async Task<List<MediaItem>> SearchAsync(string query, int limit = 100)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<MediaItem>(
                @"SELECT * FROM media_items 
                  WHERE title LIKE @q OR artist LIKE @q OR album LIKE @q OR tags LIKE @q
                  ORDER BY title LIMIT @limit",
                new { q = $"%{query}%", limit });
            return results.AsList();
        }

        public async Task<List<MediaItem>> GetAllAsync(int limit = 1000, int offset = 0)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<MediaItem>(
                "SELECT * FROM media_items ORDER BY title LIMIT @limit OFFSET @offset",
                new { limit, offset });
            return results.AsList();
        }

        public async Task UpdateAsync(MediaItem item)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE media_items SET 
                    title = @Title, artist = @Artist, album = @Album, genre = @Genre,
                    tags = @Tags, thumbnail_path = @ThumbnailPath, duration = @Duration,
                    play_count = @PlayCount, last_played = @LastPlayed,
                    is_favorite = @IsFavorite, rating = @Rating
                  WHERE id = @Id",
                item);
        }

        public async Task IncrementPlayCountAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE media_items SET 
                    play_count = play_count + 1, 
                    last_played = datetime('now','localtime')
                  WHERE id = @id",
                new { id });
        }

        public async Task DeleteAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync("DELETE FROM media_items WHERE id = @id", new { id });
        }

        public async Task<int> GetCountAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<int>("SELECT COUNT(*) FROM media_items");
        }
    }
}
