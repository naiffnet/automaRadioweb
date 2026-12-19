using System.Collections.Generic;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;
using Eldoradio.Services.Security;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para operações CRUD de serviços de streaming com proteção criptográfica DPAPI de senhas.
    /// </summary>
    public class StreamingRepository
    {
        private readonly DatabaseService db;

        public StreamingRepository(DatabaseService db) => this.db = db;

        public async Task<int> InsertAsync(StreamingService service)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();

            string protectedPassword = DataProtectionService.Protect(service.Password);

            return await conn.ExecuteScalarAsync<int>(
                @"INSERT INTO streaming_services 
                    (name, server_type, server_url, port, mount_point, username, password, 
                     stream_name, description, genre, bitrate, format, is_enabled)
                  VALUES 
                    (@Name, @ServerType, @ServerUrl, @Port, @MountPoint, @Username, @Password,
                     @StreamName, @Description, @Genre, @Bitrate, @Format, @IsEnabled);
                  SELECT last_insert_rowid();",
                new
                {
                    service.Name,
                    service.ServerType,
                    service.ServerUrl,
                    service.Port,
                    service.MountPoint,
                    service.Username,
                    Password = protectedPassword,
                    service.StreamName,
                    service.Description,
                    service.Genre,
                    service.Bitrate,
                    service.Format,
                    IsEnabled = service.IsEnabled ? 1 : 0
                });
        }

        public async Task<List<StreamingService>> GetAllAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<StreamingService>(
                "SELECT * FROM streaming_services ORDER BY name");
            var list = results.AsList();

            foreach (var item in list)
            {
                item.Password = DataProtectionService.Unprotect(item.Password);
            }

            return list;
        }

        public async Task<StreamingService?> GetByIdAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var item = await conn.QueryFirstOrDefaultAsync<StreamingService>(
                "SELECT * FROM streaming_services WHERE id = @id", new { id });

            if (item != null)
            {
                item.Password = DataProtectionService.Unprotect(item.Password);
            }

            return item;
        }

        public async Task UpdateAsync(StreamingService service)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();

            string protectedPassword = DataProtectionService.Protect(service.Password);

            await conn.ExecuteAsync(
                @"UPDATE streaming_services SET 
                    name = @Name, server_type = @ServerType, server_url = @ServerUrl,
                    port = @Port, mount_point = @MountPoint, username = @Username,
                    password = @Password, stream_name = @StreamName, description = @Description,
                    genre = @Genre, bitrate = @Bitrate, format = @Format,
                    is_enabled = @IsEnabled, status = @Status, error_message = @ErrorMessage
                  WHERE id = @Id",
                new
                {
                    service.Name, service.ServerType, service.ServerUrl,
                    service.Port, service.MountPoint, service.Username,
                    Password = protectedPassword,
                    service.StreamName, service.Description,
                    service.Genre, service.Bitrate, service.Format,
                    IsEnabled = service.IsEnabled ? 1 : 0,
                    service.Status, service.ErrorMessage, service.Id
                });
        }

        public async Task UpdateStatusAsync(int id, string status, string? errorMessage = null)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE streaming_services SET 
                    status = @status, error_message = @errorMessage,
                    last_connected = CASE WHEN @status = 'Connected' THEN datetime('now','localtime') ELSE last_connected END
                  WHERE id = @id",
                new { id, status, errorMessage });
        }

        public async Task DeleteAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync("DELETE FROM streaming_services WHERE id = @id", new { id });
        }
    }
}
