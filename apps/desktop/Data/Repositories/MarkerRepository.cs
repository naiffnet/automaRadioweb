using System.Collections.Generic;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para operações CRUD de marcadores na timeline.
    /// </summary>
    public class MarkerRepository
    {
        private readonly DatabaseService db;

        public MarkerRepository(DatabaseService db) => this.db = db;

        public async Task InsertAsync(MediaMarker marker, int mediaItemId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"INSERT INTO media_markers (id, media_item_id, name, description, position, color, marker_type, is_enabled)
                  VALUES (@Id, @mediaItemId, @Name, @Description, @Position, @Color, @MarkerType, @IsEnabled)",
                new
                {
                    Id = marker.Id.ToString(),
                    mediaItemId,
                    marker.Name,
                    marker.Description,
                    marker.Position,
                    marker.Color,
                    MarkerType = marker.Type.ToString(),
                    IsEnabled = marker.IsEnabled ? 1 : 0
                });
        }

        public async Task<List<MediaMarker>> GetByMediaItemIdAsync(int mediaItemId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<MediaMarker>(
                @"SELECT id as Id, name as Name, description as Description, 
                         position as Position, color as Color, 
                         marker_type as Type, is_enabled as IsEnabled
                  FROM media_markers 
                  WHERE media_item_id = @mediaItemId 
                  ORDER BY position",
                new { mediaItemId });
            return results.AsList();
        }

        public async Task UpdateAsync(MediaMarker marker)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE media_markers SET 
                    name = @Name, description = @Description, position = @Position,
                    color = @Color, marker_type = @MarkerType, is_enabled = @IsEnabled
                  WHERE id = @Id",
                new
                {
                    marker.Name,
                    marker.Description,
                    marker.Position,
                    marker.Color,
                    MarkerType = marker.Type.ToString(),
                    IsEnabled = marker.IsEnabled ? 1 : 0,
                    Id = marker.Id.ToString()
                });
        }

        public async Task DeleteAsync(string markerId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                "DELETE FROM media_markers WHERE id = @markerId",
                new { markerId });
        }

        public async Task DeleteAllForMediaAsync(int mediaItemId)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                "DELETE FROM media_markers WHERE media_item_id = @mediaItemId",
                new { mediaItemId });
        }
    }
}
