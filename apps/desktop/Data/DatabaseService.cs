using System;
using System.IO;
using Dapper;
using Microsoft.Data.Sqlite;
using Eldoradio.Data.Repositories;
using Eldoradio.Services;

namespace Eldoradio.Data
{
    /// <summary>
    /// Fachada principal para acesso ao banco de dados SQLite.
    /// Gerencia a conexão, inicialização do schema e expõe os repositórios.
    /// </summary>
    public class DatabaseService : IDisposable
    {
        private readonly string connectionString;
        private readonly string dbPath;
        private bool isDisposed = false;

        // ===== REPOSITÓRIOS =====
        public MediaItemRepository MediaItems { get; }
        public PlaylistRepository Playlists { get; }
        public MarkerRepository Markers { get; }
        public StreamingRepository StreamingServices { get; }
        public EventRepository Events { get; }
        public SettingsRepository Settings { get; }

        /// <summary>
        /// Cria o DatabaseService apontando para o arquivo SQLite especificado.
        /// Se o diretório não existir, será criado.
        /// </summary>
        public DatabaseService(string dbPath)
        {
            this.dbPath = dbPath;

            // Garante que o diretório existe
            string? dir = Path.GetDirectoryName(dbPath);
            if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
            {
                Directory.CreateDirectory(dir);
            }

            connectionString = $"Data Source={dbPath}";

            // Inicializa os repositórios
            MediaItems = new MediaItemRepository(this);
            Playlists = new PlaylistRepository(this);
            Markers = new MarkerRepository(this);
            StreamingServices = new StreamingRepository(this);
            Events = new EventRepository(this);
            Settings = new SettingsRepository(this);
        }

        /// <summary>
        /// Cria o DatabaseService usando o caminho padrão em %AppData%/EldoRadio/.
        /// </summary>
        public static DatabaseService CreateDefault()
        {
            string appDataPath = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "EldoRadio");
            if (!Directory.Exists(appDataPath))
            {
                Directory.CreateDirectory(appDataPath);
                string oldPath = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Salamandra");
                string oldDb = Path.Combine(oldPath, "salamandra.db");
                if (File.Exists(oldDb))
                {
                    try { File.Copy(oldDb, Path.Combine(appDataPath, "eldoradio.db")); } catch { }
                }
            }
            string dbPath = Path.Combine(appDataPath, "eldoradio.db");
            return new DatabaseService(dbPath);
        }

        /// <summary>
        /// Inicializa o banco de dados: cria o arquivo se não existir e aplica migrações.
        /// Deve ser chamado uma vez na inicialização do aplicativo.
        /// </summary>
        public void Initialize()
        {
            try
            {
                // Habilita mapeamento automático de snake_case → PascalCase no Dapper
                DefaultTypeMap.MatchNamesWithUnderscores = true;

                using var conn = GetConnection();
                conn.Open();

                // Habilita foreign keys no SQLite
                using var pragmaCmd = conn.CreateCommand();
                pragmaCmd.CommandText = "PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL;";
                pragmaCmd.ExecuteNonQuery();

                // Aplica migrações
                DatabaseMigrator.Migrate(conn);

                LogService.Info($"Banco de dados inicializado: {dbPath}");
            }
            catch (Exception ex)
            {
                LogService.Error("Falha ao inicializar banco de dados", ex);
                throw;
            }
        }

        /// <summary>
        /// Cria uma nova conexão SQLite. O chamador é responsável por abri-la e descartá-la.
        /// </summary>
        internal SqliteConnection GetConnection()
        {
            return new SqliteConnection(connectionString);
        }

        /// <summary>
        /// Retorna o caminho completo do arquivo do banco de dados.
        /// </summary>
        public string GetDatabasePath() => dbPath;

        /// <summary>
        /// Cria um backup do banco de dados.
        /// </summary>
        public void Backup(string backupPath)
        {
            try
            {
                File.Copy(dbPath, backupPath, overwrite: true);
                LogService.Info($"Backup criado: {backupPath}");
            }
            catch (Exception ex)
            {
                LogService.Error("Falha ao criar backup", ex);
                throw;
            }
        }

        public void Dispose()
        {
            if (!isDisposed)
            {
                isDisposed = true;
                GC.SuppressFinalize(this);
            }
        }
    }
}
