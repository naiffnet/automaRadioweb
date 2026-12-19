using System.Collections.Generic;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para operações CRUD de eventos agendados.
    /// </summary>
    public class EventRepository
    {
        private readonly DatabaseService db;

        public EventRepository(DatabaseService db) => this.db = db;

        public async Task<int> InsertAsync(ScheduledEvent evt)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<int>(
                @"INSERT INTO scheduled_events 
                    (name, event_type, trigger_time, trigger_days, media_item_id, 
                     text_content, priority, is_enabled, is_recurring)
                  VALUES 
                    (@Name, @EventType, @TriggerTime, @TriggerDays, @MediaItemId,
                     @TextContent, @Priority, @IsEnabled, @IsRecurring);
                  SELECT last_insert_rowid();",
                new
                {
                    evt.Name,
                    EventType = evt.Type.ToString(),
                    evt.TriggerTime,
                    evt.TriggerDays,
                    evt.MediaItemId,
                    evt.TextContent,
                    evt.Priority,
                    IsEnabled = evt.IsEnabled ? 1 : 0,
                    IsRecurring = evt.IsRecurring ? 1 : 0
                });
        }

        /// <summary>
        /// Retorna todos os eventos ativos (habilitados), ordenados por horário.
        /// </summary>
        public async Task<List<ScheduledEvent>> GetActiveAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<ScheduledEvent>(
                @"SELECT id as Id, name as Name, event_type as Type, trigger_time as TriggerTime,
                         trigger_days as TriggerDays, media_item_id as MediaItemId,
                         text_content as TextContent, priority as Priority,
                         is_enabled as IsEnabled, is_recurring as IsRecurring,
                         last_executed as LastExecuted, created_at as CreatedAt
                  FROM scheduled_events 
                  WHERE is_enabled = 1 
                  ORDER BY trigger_time");
            return results.AsList();
        }

        /// <summary>
        /// Retorna todos os eventos, incluindo desabilitados.
        /// </summary>
        public async Task<List<ScheduledEvent>> GetAllAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<ScheduledEvent>(
                @"SELECT id as Id, name as Name, event_type as Type, trigger_time as TriggerTime,
                         trigger_days as TriggerDays, media_item_id as MediaItemId,
                         text_content as TextContent, priority as Priority,
                         is_enabled as IsEnabled, is_recurring as IsRecurring,
                         last_executed as LastExecuted, created_at as CreatedAt
                  FROM scheduled_events 
                  ORDER BY trigger_time");
            return results.AsList();
        }

        public async Task UpdateAsync(ScheduledEvent evt)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"UPDATE scheduled_events SET 
                    name = @Name, event_type = @EventType, trigger_time = @TriggerTime,
                    trigger_days = @TriggerDays, media_item_id = @MediaItemId,
                    text_content = @TextContent, priority = @Priority,
                    is_enabled = @IsEnabled, is_recurring = @IsRecurring
                  WHERE id = @Id",
                new
                {
                    evt.Name,
                    EventType = evt.Type.ToString(),
                    evt.TriggerTime,
                    evt.TriggerDays,
                    evt.MediaItemId,
                    evt.TextContent,
                    evt.Priority,
                    IsEnabled = evt.IsEnabled ? 1 : 0,
                    IsRecurring = evt.IsRecurring ? 1 : 0,
                    evt.Id
                });
        }

        public async Task MarkExecutedAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                "UPDATE scheduled_events SET last_executed = datetime('now','localtime') WHERE id = @id",
                new { id });
        }

        public async Task DeleteAsync(int id)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync("DELETE FROM scheduled_events WHERE id = @id", new { id });
        }
    }
}
