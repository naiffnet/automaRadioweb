using System;
using Microsoft.Data.Sqlite;

namespace Eldoradio.Data
{
    /// <summary>
    /// Gerencia a criação e migração do schema do banco de dados SQLite.
    /// Suporta migrações incrementais com versionamento.
    /// </summary>
    public static class DatabaseMigrator
    {
        private const int CURRENT_SCHEMA_VERSION = 1;

        /// <summary>
        /// Executa todas as migrações pendentes no banco de dados.
        /// </summary>
        public static void Migrate(SqliteConnection conn)
        {
            // Cria tabela de controle de versão se não existir
            using var cmd = conn.CreateCommand();
            cmd.CommandText = @"
                CREATE TABLE IF NOT EXISTS schema_version (
                    version INTEGER NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );";
            cmd.ExecuteNonQuery();

            int currentVersion = GetSchemaVersion(conn);

            if (currentVersion < 1)
            {
                MigrateV1(conn);
                SetSchemaVersion(conn, 1);
            }

            // Futuras migrações:
            // if (currentVersion < 2) { MigrateV2(conn); SetSchemaVersion(conn, 2); }
        }

        /// <summary>
        /// Migration V1: Schema inicial completo.
        /// </summary>
        private static void MigrateV1(SqliteConnection conn)
        {
            using var cmd = conn.CreateCommand();
            cmd.CommandText = @"
                -- ===== TABELAS PRINCIPAIS =====

                CREATE TABLE IF NOT EXISTS media_items (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    title           TEXT NOT NULL,
                    file_path       TEXT NOT NULL UNIQUE,
                    media_type      TEXT NOT NULL CHECK(media_type IN ('audio','video')),
                    format          TEXT,
                    artist          TEXT,
                    album           TEXT,
                    genre           TEXT,
                    tags            TEXT,
                    thumbnail_path  TEXT,
                    duration        REAL NOT NULL DEFAULT 0,
                    date_added      TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    play_count      INTEGER NOT NULL DEFAULT 0,
                    last_played     TEXT,
                    is_favorite     INTEGER NOT NULL DEFAULT 0,
                    rating          INTEGER NOT NULL DEFAULT 0 CHECK(rating BETWEEN 0 AND 5)
                );

                CREATE TABLE IF NOT EXISTS playlists (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    name            TEXT NOT NULL,
                    description     TEXT,
                    playlist_type   TEXT DEFAULT 'manual',
                    date_created    TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    last_modified   TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    is_favorite     INTEGER NOT NULL DEFAULT 0,
                    play_count      INTEGER NOT NULL DEFAULT 0,
                    sort_order      INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS playlist_items (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    playlist_id     INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
                    media_item_id   INTEGER NOT NULL REFERENCES media_items(id) ON DELETE CASCADE,
                    sort_order      INTEGER NOT NULL DEFAULT 0,
                    added_at        TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );

                CREATE TABLE IF NOT EXISTS media_markers (
                    id              TEXT PRIMARY KEY,
                    media_item_id   INTEGER NOT NULL REFERENCES media_items(id) ON DELETE CASCADE,
                    name            TEXT NOT NULL,
                    description     TEXT,
                    position        REAL NOT NULL,
                    color           TEXT NOT NULL DEFAULT '#FF0000',
                    marker_type     TEXT NOT NULL DEFAULT 'CuePoint',
                    is_enabled      INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS streaming_services (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    name            TEXT NOT NULL,
                    server_type     TEXT NOT NULL CHECK(server_type IN ('Icecast','Shoutcast','RTMP')),
                    server_url      TEXT NOT NULL,
                    port            INTEGER NOT NULL DEFAULT 8000,
                    mount_point     TEXT,
                    username        TEXT,
                    password        TEXT,
                    stream_name     TEXT,
                    description     TEXT,
                    genre           TEXT,
                    bitrate         INTEGER NOT NULL DEFAULT 128,
                    format          TEXT NOT NULL DEFAULT 'MP3',
                    is_enabled      INTEGER NOT NULL DEFAULT 1,
                    last_connected  TEXT,
                    status          TEXT DEFAULT 'Disconnected',
                    error_message   TEXT
                );

                CREATE TABLE IF NOT EXISTS scheduled_events (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    name            TEXT NOT NULL,
                    event_type      TEXT NOT NULL CHECK(event_type IN ('PlayMedia','ShowText','RunCommand')),
                    trigger_time    TEXT NOT NULL,
                    trigger_days    TEXT,
                    media_item_id   INTEGER REFERENCES media_items(id),
                    text_content    TEXT,
                    priority        INTEGER NOT NULL DEFAULT 0,
                    is_enabled      INTEGER NOT NULL DEFAULT 1,
                    is_recurring    INTEGER NOT NULL DEFAULT 0,
                    last_executed   TEXT,
                    created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key             TEXT PRIMARY KEY,
                    value           TEXT NOT NULL,
                    updated_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );

                CREATE TABLE IF NOT EXISTS equalizer_presets (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    name            TEXT NOT NULL UNIQUE,
                    bands_json      TEXT NOT NULL,
                    is_builtin      INTEGER NOT NULL DEFAULT 0,
                    created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );

                CREATE TABLE IF NOT EXISTS playback_history (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    media_item_id   INTEGER NOT NULL REFERENCES media_items(id),
                    played_at       TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    duration_played REAL NOT NULL DEFAULT 0,
                    source          TEXT DEFAULT 'playlist'
                );

                -- ===== ÍNDICES =====

                CREATE INDEX IF NOT EXISTS idx_media_items_title ON media_items(title);
                CREATE INDEX IF NOT EXISTS idx_media_items_artist ON media_items(artist);
                CREATE INDEX IF NOT EXISTS idx_media_items_file_path ON media_items(file_path);
                CREATE INDEX IF NOT EXISTS idx_playlist_items_playlist ON playlist_items(playlist_id, sort_order);
                CREATE INDEX IF NOT EXISTS idx_markers_media ON media_markers(media_item_id);
                CREATE INDEX IF NOT EXISTS idx_events_time ON scheduled_events(trigger_time);
                CREATE INDEX IF NOT EXISTS idx_history_date ON playback_history(played_at);
            ";
            cmd.ExecuteNonQuery();
        }

        private static int GetSchemaVersion(SqliteConnection conn)
        {
            try
            {
                using var cmd = conn.CreateCommand();
                cmd.CommandText = "SELECT MAX(version) FROM schema_version;";
                var result = cmd.ExecuteScalar();
                return result is DBNull || result == null ? 0 : Convert.ToInt32(result);
            }
            catch
            {
                return 0;
            }
        }

        private static void SetSchemaVersion(SqliteConnection conn, int version)
        {
            using var cmd = conn.CreateCommand();
            cmd.CommandText = "INSERT INTO schema_version (version) VALUES (@version);";
            cmd.Parameters.AddWithValue("@version", version);
            cmd.ExecuteNonQuery();
        }
    }
}
