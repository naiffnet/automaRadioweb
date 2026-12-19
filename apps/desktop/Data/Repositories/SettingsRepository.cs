using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Dapper;
using Eldoradio.Models;

namespace Eldoradio.Data.Repositories
{
    /// <summary>
    /// Repositório para configurações do aplicativo (chave-valor).
    /// </summary>
    public class SettingsRepository
    {
        private readonly DatabaseService db;

        public SettingsRepository(DatabaseService db) => this.db = db;

        /// <summary>
        /// Obtém o valor de uma configuração. Retorna null se não existir.
        /// </summary>
        public async Task<string?> GetAsync(string key)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            return await conn.ExecuteScalarAsync<string?>(
                "SELECT value FROM app_settings WHERE key = @key",
                new { key });
        }

        /// <summary>
        /// Obtém o valor de uma configuração com valor padrão.
        /// </summary>
        public async Task<string> GetAsync(string key, string defaultValue)
        {
            var value = await GetAsync(key);
            return value ?? defaultValue;
        }

        /// <summary>
        /// Obtém o valor inteiro de uma configuração.
        /// </summary>
        public async Task<int> GetIntAsync(string key, int defaultValue = 0)
        {
            var value = await GetAsync(key);
            return int.TryParse(value, out int result) ? result : defaultValue;
        }

        /// <summary>
        /// Obtém o valor booleano de uma configuração.
        /// </summary>
        public async Task<bool> GetBoolAsync(string key, bool defaultValue = false)
        {
            var value = await GetAsync(key);
            return bool.TryParse(value, out bool result) ? result : defaultValue;
        }

        /// <summary>
        /// Obtém o valor double de uma configuração.
        /// </summary>
        public async Task<double> GetDoubleAsync(string key, double defaultValue = 0.0)
        {
            var value = await GetAsync(key);
            return double.TryParse(value, System.Globalization.NumberStyles.Any,
                System.Globalization.CultureInfo.InvariantCulture, out double result) 
                ? result : defaultValue;
        }

        /// <summary>
        /// Define o valor de uma configuração (insere ou atualiza - upsert).
        /// </summary>
        public async Task SetAsync(string key, string value)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"INSERT INTO app_settings (key, value, updated_at) 
                  VALUES (@key, @value, datetime('now','localtime'))
                  ON CONFLICT(key) DO UPDATE SET 
                    value = @value, 
                    updated_at = datetime('now','localtime')",
                new { key, value });
        }

        /// <summary>
        /// Define o valor inteiro de uma configuração.
        /// </summary>
        public async Task SetAsync(string key, int value)
        {
            await SetAsync(key, value.ToString());
        }

        /// <summary>
        /// Define o valor booleano de uma configuração.
        /// </summary>
        public async Task SetAsync(string key, bool value)
        {
            await SetAsync(key, value.ToString());
        }

        /// <summary>
        /// Define o valor double de uma configuração.
        /// </summary>
        public async Task SetAsync(string key, double value)
        {
            await SetAsync(key, value.ToString(System.Globalization.CultureInfo.InvariantCulture));
        }

        /// <summary>
        /// Retorna todas as configurações como dicionário.
        /// </summary>
        public async Task<Dictionary<string, string>> GetAllAsync()
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            var results = await conn.QueryAsync<AppSetting>(
                "SELECT key as Key, value as Value, updated_at as UpdatedAt FROM app_settings ORDER BY key");
            
            var dict = new Dictionary<string, string>();
            foreach (var setting in results)
            {
                dict[setting.Key] = setting.Value;
            }
            return dict;
        }

        /// <summary>
        /// Remove uma configuração.
        /// </summary>
        public async Task DeleteAsync(string key)
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync("DELETE FROM app_settings WHERE key = @key", new { key });
        }

        /// <summary>
        /// Registra uma reprodução no histórico.
        /// </summary>
        public async Task LogPlaybackAsync(int mediaItemId, double durationPlayed, string source = "playlist")
        {
            using var conn = db.GetConnection();
            await conn.OpenAsync();
            await conn.ExecuteAsync(
                @"INSERT INTO playback_history (media_item_id, duration_played, source)
                  VALUES (@mediaItemId, @durationPlayed, @source)",
                new { mediaItemId, durationPlayed, source });
        }
    }
}
